from __future__ import annotations

import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import pymupdf


ROOT = Path(__file__).resolve().parents[2]
SOURCE_DIR = ROOT / "evaluation" / "documents" / "source_documents"
OUTPUT_DIR = ROOT / "evaluation" / "documents" / "extracted_text"
MANIFEST_PATH = ROOT / "evaluation" / "documents" / "manifest.json"

DOCUMENTS = [
    ("RIS-SH-2026", "Student Handbook", "01_Student_Handbook.pdf"),
    ("RIS-ATT-2026", "Student Attendance Policy", "02_Student_Attendance_Policy.pdf"),
    ("RIS-LV-2026", "Student Leave Policy", "03_Student_Leave_Policy.pdf"),
    (
        "RIS-EX-2026",
        "Examination and Assessment Policy",
        "04_Examination_and_Assessment_Policy.pdf",
    ),
    (
        "RIS-AR-2026",
        "Academic Rules and Regulations",
        "05_Academic_Rules_and_Regulations.pdf",
    ),
    ("RIS-CC-2026", "Student Code of Conduct", "06_Student_Code_of_Conduct.pdf"),
    (
        "RIS-DP-2026",
        "Disciplinary Procedures Policy",
        "07_Disciplinary_Procedures_Policy.pdf",
    ),
    (
        "RIS-WS-2026",
        "Student Welfare and Safeguarding Policy",
        "08_Student_Welfare_and_Safeguarding_Policy.pdf",
    ),
    (
        "RIS-TSH-2026",
        "Teacher and Staff Handbook",
        "09_Teacher_and_Staff_Handbook.pdf",
    ),
    (
        "RIS-ADM-2026",
        "Admissions and Enrollment Policy",
        "10_Admissions_and_Enrollment_Policy.pdf",
    ),
    (
        "RIS-FP-2026",
        "School Fees and Payment Policy",
        "11_School_Fees_and_Payment_Policy.pdf",
    ),
    ("RIS-IT-2026", "IT and Acceptable Use Policy", "12_IT_and_Acceptable_Use_Policy.pdf"),
    (
        "RIS-TR-2026",
        "School Transport and Bus Safety Policy",
        "13_School_Transport_and_Bus_Safety_Policy.pdf",
    ),
    (
        "RIS-HS-2026",
        "Health Safety and Emergency Policy",
        "14_Health_Safety_and_Emergency_Policy.pdf",
    ),
    (
        "RIS-PCE-2026",
        "Parent and Community Engagement Policy",
        "15_Parent_and_Community_Engagement_Policy.pdf",
    ),
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def extract_document(document_id: str, title: str, filename: str) -> dict[str, object]:
    source_path = SOURCE_DIR / filename
    output_path = OUTPUT_DIR / f"{source_path.stem}.txt"

    print(f"\nProcessing: {filename}")

    if not source_path.is_file():
        raise FileNotFoundError(f"Missing source PDF: {source_path}")

    page_sections: list[str] = []
    empty_pages: list[int] = []
    total_characters = 0

    with pymupdf.open(source_path) as document:
        if document.is_encrypted:
            raise ValueError(f"Encrypted PDF cannot be processed: {filename}")

        page_count = len(document)
        if page_count == 0:
            raise ValueError(f"PDF contains no pages: {filename}")

        header = [
            f"DOCUMENT ID: {document_id}",
            f"DOCUMENT TITLE: {title}",
            f"SOURCE PDF: {filename}",
            f"TOTAL PAGES: {page_count}",
            "",
            "NOTE: Page numbers below refer to the original PDF pages.",
            "",
        ]

        for page_index, page in enumerate(document):
            page_number = page_index + 1
            page_text = page.get_text("text", sort=True)
            page_text = page_text.replace("\r\n", "\n").replace("\r", "\n").strip()

            if not page_text:
                empty_pages.append(page_number)

            total_characters += len(page_text)
            page_sections.append(
                f"{'=' * 24} PAGE {page_number} {'=' * 24}\n\n"
                f"{page_text if page_text else '[NO EXTRACTABLE TEXT ON THIS PAGE]'}\n"
            )

    output_path.write_text("\n".join(header + page_sections), encoding="utf-8")

    result: dict[str, object] = {
        "document_id": document_id,
        "title": title,
        "source_pdf": filename,
        "extracted_text_file": output_path.relative_to(ROOT).as_posix(),
        "page_count": page_count,
        "extracted_characters": total_characters,
        "empty_text_pages": empty_pages,
        "sha256": sha256_file(source_path),
        "extraction_status": "success" if total_characters > 0 else "needs_ocr_review",
    }

    print(f"  Pages: {page_count}")
    print(f"  Extracted characters: {total_characters:,}")
    print(f"  Empty-text pages: {empty_pages if empty_pages else 'None'}")
    print(f"  TXT: {output_path.name}")

    return result


def main() -> int:
    print("=" * 65)
    print("SCHOOLASSIST AI - POLICY DOCUMENT EXTRACTION")
    print("=" * 65)

    if not SOURCE_DIR.is_dir():
        print(f"ERROR: Source directory not found: {SOURCE_DIR}")
        return 1

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    missing = [
        filename
        for _, _, filename in DOCUMENTS
        if not (SOURCE_DIR / filename).is_file()
    ]
    if missing:
        print("\nERROR: Required PDF files are missing:")
        for filename in missing:
            print(f"  - {filename}")
        return 1

    results: list[dict[str, object]] = []
    failures: list[dict[str, str]] = []

    for document_id, title, filename in DOCUMENTS:
        try:
            results.append(extract_document(document_id, title, filename))
        except Exception as exc:
            failures.append({"source_pdf": filename, "error": str(exc)})
            print(f"  ERROR: {exc}")

    manifest = {
        "project": "SchoolAssist AI",
        "collection": "Royal International School Policy Documents",
        "manifest_version": "1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "extraction_library": "PyMuPDF",
        "extraction_method": "page.get_text(text, sort=True)",
        "page_numbering": "Original PDF page numbers, starting at 1",
        "source_directory": SOURCE_DIR.relative_to(ROOT).as_posix(),
        "output_directory": OUTPUT_DIR.relative_to(ROOT).as_posix(),
        "expected_document_count": len(DOCUMENTS),
        "successfully_extracted_count": len(results),
        "failed_document_count": len(failures),
        "documents": results,
        "failures": failures,
    }

    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print("\n" + "=" * 65)
    print("EXTRACTION SUMMARY")
    print("=" * 65)
    print(f"Expected documents: {len(DOCUMENTS)}")
    print(f"Successfully extracted: {len(results)}")
    print(f"Failed documents: {len(failures)}")
    total_pages = sum(int(item["page_count"]) for item in results)
    total_characters = sum(int(item["extracted_characters"]) for item in results)
    print(f"Total pages: {total_pages}")
    print(f"Total extracted characters: {total_characters:,}")
    print(f"Manifest: {MANIFEST_PATH.relative_to(ROOT)}")

    review_documents = [
        item
        for item in results
        if item["extraction_status"] != "success" or item["empty_text_pages"]
    ]
    if review_documents:
        print("\nDOCUMENTS REQUIRING TEXT/OCR REVIEW:")
        for item in review_documents:
            print(f"  {item['source_pdf']}: empty pages={item['empty_text_pages']}")

    if failures:
        print("\nFAILED DOCUMENTS:")
        for item in failures:
            print(f"  {item['source_pdf']}: {item['error']}")

    print("\nExtraction finished.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
