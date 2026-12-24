# backend/app/api/documents.py
import logging
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
)
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.chunking.chunker import chunk_pages
from app.core.config import get_settings
from app.db.models import AuditEvent, Document, IngestionJob
from app.db.session import get_db_session
from app.ingestion.pipeline import DocumentIngestionPipeline
from app.schemas.documents import DocumentResponse, IngestionJobResponse
from app.security.session_auth import require_roles
from app.vectorstore.factory import create_vector_store

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
    dependencies=[Depends(require_roles("administrator"))],
)

Session = Annotated[AsyncSession, Depends(get_db_session)]


@router.post("", response_model=DocumentResponse, status_code=201)
async def upload_document(
    session: Session,
    file: Annotated[UploadFile, File(...)],
) -> DocumentResponse:
    """Upload, extract, chunk and index an official school document."""

    filename = Path(file.filename or "upload").name
    extension = Path(filename).suffix.lower()

    if extension not in {".pdf", ".docx"}:
        raise HTTPException(400, "Only PDF and DOCX files are supported.")

    settings = get_settings()
    content = await file.read(settings.max_upload_size_bytes + 1)

    if not content:
        raise HTTPException(400, "The uploaded file is empty.")

    if len(content) > settings.max_upload_size_bytes:
        raise HTTPException(
            413,
            "The uploaded file exceeds the configured size limit.",
        )

    temp_path: Path | None = None
    document: Document | None = None
    job: IngestionJob | None = None
    vector_store = None
    vectors_written = False

    try:
        upload_directory = Path(settings.upload_temp_directory)
        upload_directory.mkdir(parents=True, exist_ok=True)

        with NamedTemporaryFile(
            mode="wb",
            suffix=extension,
            delete=False,
            dir=upload_directory,
        ) as temporary:
            temporary.write(content)
            temp_path = Path(temporary.name)

        result = await run_in_threadpool(
            DocumentIngestionPipeline().ingest,
            temp_path,
        )

        if result.status != "success" or result.metadata is None:
            detail = "; ".join(result.errors) or "Document extraction failed."
            raise HTTPException(422, detail)

        metadata = result.metadata

        # Include deleted records: restore the existing row instead of
        # violating its unique content_hash constraint.
        existing = await session.scalar(
            select(Document).where(Document.content_hash == metadata.content_hash)
        )

        if existing is not None and existing.status != "deleted":
            raise HTTPException(
                409,
                detail={
                    "message": "Duplicate document content.",
                    "document_id": existing.id,
                },
            )

        if existing is not None:
            document = existing
            document.filename = filename
            document.file_format = metadata.file_format
            document.file_size_bytes = metadata.file_size_bytes
            document.title = metadata.title
            document.author = metadata.author
            document.subject = metadata.subject
            document.page_count = metadata.page_count
            document.document_version = metadata.document_version
            document.status = "processing"
            document.deleted_at = None
            document.error_message = None
            session.add(
                AuditEvent(
                    action="document.restored",
                    resource_type="document",
                    resource_id=document.id,
                )
            )
        else:
            document = Document(
                filename=filename,
                file_format=metadata.file_format,
                content_hash=metadata.content_hash,
                file_size_bytes=metadata.file_size_bytes,
                title=metadata.title,
                author=metadata.author,
                subject=metadata.subject,
                page_count=metadata.page_count,
                document_version=metadata.document_version,
                status="processing",
            )
            session.add(document)

        await session.flush()

        job = IngestionJob(
            status="processing",
            document_id=document.id,
        )
        session.add(job)
        await session.commit()
        await session.refresh(document)
        await session.refresh(job)

        pages = [(page.page_number, page.text) for page in result.pages]

        chunks = chunk_pages(
            pages=pages,
            document_id=document.id,
            document_hash=document.content_hash,
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            title=document.title,
            source_file=filename,
        )

        if not chunks:
            raise ValueError("No indexable text chunks were produced.")

        vector_store = await run_in_threadpool(create_vector_store)

        indexed_count = await run_in_threadpool(
            vector_store.upsert_chunks,
            chunks,
        )
        vectors_written = True

        if indexed_count != len(chunks):
            raise RuntimeError(
                f"Vector indexing was incomplete: expected {len(chunks)}, indexed {indexed_count}."
            )

        document.status = "indexed"
        document.error_message = None
        job.status = "completed"
        job.chunks_indexed = indexed_count
        job.warnings = result.warnings
        job.completed_at = datetime.now(UTC)

        session.add(
            AuditEvent(
                action="document.indexed",
                resource_type="document",
                resource_id=document.id,
                details={"chunks_indexed": indexed_count},
            )
        )

        await session.commit()
        await session.refresh(document)

        return DocumentResponse.model_validate(document)

    except HTTPException:
        raise

    except IntegrityError as exc:
        await session.rollback()
        logger.exception("Document uniqueness conflict.")
        raise HTTPException(
            409,
            "A document with this content already exists. Refresh and retry.",
        ) from exc

    except Exception as exc:
        await session.rollback()

        if document is not None:
            try:
                persisted = await session.get(Document, document.id)

                if persisted is not None:
                    persisted.status = "failed"
                    persisted.error_message = "Document indexing failed. Please retry the upload."

                    if job is not None:
                        persisted_job = await session.get(IngestionJob, job.id)
                        if persisted_job is not None:
                            persisted_job.status = "failed"
                            persisted_job.errors = ["Document indexing failed."]
                            persisted_job.completed_at = datetime.now(UTC)

                    session.add(
                        AuditEvent(
                            action="document.indexing_failed",
                            resource_type="document",
                            resource_id=document.id,
                            details={"error_type": type(exc).__name__},
                            success=False,
                        )
                    )
                    await session.commit()

            except Exception:
                await session.rollback()
                logger.exception("Could not persist document indexing failure.")

        if vectors_written and vector_store is not None and document is not None:
            try:
                await run_in_threadpool(
                    vector_store.delete_document,
                    document.content_hash,
                )
            except Exception:
                logger.exception("Compensating vector deletion failed; reconciliation required.")

        logger.exception("Document ingestion failed.")
        raise HTTPException(
            500,
            "Document ingestion or indexing failed.",
        ) from exc

    finally:
        await file.close()

        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


@router.get("", response_model=list[DocumentResponse])
async def list_documents(
    session: Session,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    document_status: str | None = Query(default=None, alias="status"),
) -> list[DocumentResponse]:
    statement = select(Document).where(Document.status != "deleted")

    if document_status:
        statement = statement.where(Document.status == document_status)

    statement = statement.order_by(Document.created_at.desc()).limit(limit).offset(offset)

    documents = (await session.scalars(statement)).all()
    return [DocumentResponse.model_validate(item) for item in documents]


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    session: Session,
) -> DocumentResponse:
    document = await session.get(Document, document_id)

    if document is None or document.status == "deleted":
        raise HTTPException(404, "Document not found.")

    return DocumentResponse.model_validate(document)


@router.get(
    "/{document_id}/jobs",
    response_model=list[IngestionJobResponse],
)
async def get_document_jobs(
    document_id: str,
    session: Session,
) -> list[IngestionJobResponse]:
    document = await session.get(Document, document_id)

    if document is None or document.status == "deleted":
        raise HTTPException(404, "Document not found.")

    jobs = (
        await session.scalars(
            select(IngestionJob)
            .where(IngestionJob.document_id == document_id)
            .order_by(IngestionJob.created_at.desc())
        )
    ).all()

    return [IngestionJobResponse.model_validate(job) for job in jobs]


@router.delete("/{document_id}", status_code=204)
async def delete_document(
    document_id: str,
    session: Session,
) -> None:
    document = await session.get(Document, document_id)

    if document is None or document.status == "deleted":
        raise HTTPException(404, "Document not found.")

    original_status = document.status

    try:
        # Persist the intent first. If vector deletion fails, the record
        # remains visible as deletion_failed and can be reconciled.
        document.status = "deleting"
        session.add(
            AuditEvent(
                action="document.deletion_started",
                resource_type="document",
                resource_id=document.id,
            )
        )
        await session.commit()

        vector_store = await run_in_threadpool(create_vector_store)
        await run_in_threadpool(
            vector_store.delete_document,
            document.content_hash,
        )

        document.status = "deleted"
        document.deleted_at = datetime.now(UTC)
        document.error_message = None

        session.add(
            AuditEvent(
                action="document.deleted",
                resource_type="document",
                resource_id=document.id,
            )
        )
        await session.commit()

    except Exception as exc:
        await session.rollback()

        try:
            persisted = await session.get(Document, document_id)
            if persisted is not None:
                persisted.status = "deletion_failed"
                persisted.error_message = (
                    "Vector deletion requires reconciliation before re-upload."
                )
                session.add(
                    AuditEvent(
                        action="document.deletion_failed",
                        resource_type="document",
                        resource_id=document_id,
                        details={
                            "error_type": type(exc).__name__,
                            "previous_status": original_status,
                        },
                        success=False,
                    )
                )
                await session.commit()
        except Exception:
            await session.rollback()
            logger.exception("Could not persist document deletion failure.")

        logger.exception("Document deletion failed.")
        raise HTTPException(
            500,
            "Document deletion failed; reconciliation may be required.",
        ) from exc
