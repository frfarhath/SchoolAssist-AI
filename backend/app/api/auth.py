# backend/app/api/auth.py
import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import AuthSession, Invitation, User
from app.db.session import get_db_session
from app.schemas.auth import (
    LoginRequest,
    SessionUser,
    SetupPasswordRequest,
    UserCreate,
    UserResponse,
    UserUpdate,
)
from app.security.session_auth import (
    COOKIE_NAME,
    CurrentUser,
    clear_session_cookie,
    enforce_same_origin,
    hash_password,
    issue_session_token,
    set_session_cookie,
    verify_password,
)
from app.services.email import send_invitation

router = APIRouter(prefix="/auth", tags=["Authentication"])
Session = Annotated[AsyncSession, Depends(get_db_session)]


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _session_user(user: User) -> SessionUser:
    return SessionUser(id=user.id, email=user.email, full_name=user.full_name, role=user.role)


@router.get("/bootstrap-status")
async def bootstrap_status(session: Session) -> dict[str, bool]:
    count = await session.scalar(
        select(func.count())
        .select_from(User)
        .where(User.role == "administrator", User.is_active.is_(True))
    )
    return {"administrator_exists": bool(count)}


@router.post("/login", response_model=SessionUser)
async def login(
    payload: LoginRequest, request: Request, response: Response, session: Session
) -> SessionUser:
    await enforce_same_origin(request)
    user = await session.scalar(select(User).where(func.lower(User.email) == payload.email.lower()))
    if (
        user is None
        or not user.is_active
        or not user.password_hash
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    token = issue_session_token()
    session.add(
        AuthSession(
            user_id=user.id,
            token_hash=_hash(token),
            expires_at=datetime.now(UTC) + timedelta(days=14),
        )
    )
    user.last_login_at = datetime.now(UTC)
    await session.commit()
    set_session_cookie(response, token, get_settings().cookie_secure)
    return _session_user(user)


@router.get("/me", response_model=SessionUser)
async def me(user: CurrentUser) -> SessionUser:
    return _session_user(user)


@router.post("/logout", status_code=204)
async def logout(request: Request, response: Response, user: CurrentUser, session: Session) -> None:
    await enforce_same_origin(request)
    token = request.cookies.get(COOKIE_NAME)
    if token:
        record = await session.scalar(
            select(AuthSession).where(
                AuthSession.token_hash == _hash(token),
                AuthSession.user_id == user.id,
            )
        )
        if record:
            record.revoked_at = datetime.now(UTC)
            await session.commit()
    clear_session_cookie(response, get_settings().cookie_secure)


@router.post("/setup-password", response_model=SessionUser)
async def setup_password(
    payload: SetupPasswordRequest, request: Request, response: Response, session: Session
) -> SessionUser:
    await enforce_same_origin(request)
    invitation = await session.scalar(
        select(Invitation)
        .where(
            Invitation.token_hash == _hash(payload.token),
            Invitation.used_at.is_(None),
            Invitation.expires_at > datetime.now(UTC),
        )
        .with_for_update()
    )
    if invitation is None:
        raise HTTPException(status_code=400, detail="This invitation link is invalid or expired.")
    user = await session.get(User, invitation.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=400, detail="This account is unavailable.")
    try:
        user.password_hash = hash_password(payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    user.invitation_status = "accepted"
    outstanding = (
        await session.scalars(
            select(Invitation).where(
                Invitation.user_id == user.id,
                Invitation.used_at.is_(None),
            )
        )
    ).all()
    for item in outstanding:
        item.used_at = datetime.now(UTC)
    token = issue_session_token()
    session.add(
        AuthSession(
            user_id=user.id,
            token_hash=_hash(token),
            expires_at=datetime.now(UTC) + timedelta(days=14),
        )
    )
    await session.commit()
    set_session_cookie(response, token, get_settings().cookie_secure)
    return _session_user(user)


@router.get("/users", response_model=list[UserResponse])
async def list_users(admin: CurrentUser, session: Session) -> list[UserResponse]:
    if admin.role != "administrator":
        raise HTTPException(status_code=403, detail="Administrator access required.")
    users = (await session.scalars(select(User).order_by(User.created_at.desc()))).all()
    return [UserResponse.model_validate(item) for item in users]


@router.post("/users", response_model=UserResponse, status_code=201)
async def create_user(
    payload: UserCreate, request: Request, admin: CurrentUser, session: Session
) -> UserResponse:
    await enforce_same_origin(request)
    if admin.role != "administrator":
        raise HTTPException(status_code=403, detail="Administrator access required.")
    email = payload.email.strip().lower()
    if await session.scalar(select(User.id).where(func.lower(User.email) == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    full_name = payload.full_name.strip()
    if len(full_name) < 2:
        raise HTTPException(
            status_code=422,
            detail="Full name must contain at least two non-space characters.",
        )
    user = User(
        email=email,
        full_name=full_name,
        role=payload.role,
        is_active=True,
        invitation_status="pending",
    )
    session.add(user)
    try:
        await session.flush()
        raw_token = secrets.token_urlsafe(40)
        session.add(
            Invitation(
                user_id=user.id,
                token_hash=_hash(raw_token),
                expires_at=datetime.now(UTC) + timedelta(hours=24),
            )
        )
        await session.commit()
        await session.refresh(user)
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=409, detail="An account with this email already exists."
        ) from exc

    setup_url = get_settings().frontend_url.rstrip("/") + "/setup?token=" + raw_token
    try:
        await send_invitation(user.email, user.full_name, user.role, setup_url)
        user.invitation_status = "sent"
    except RuntimeError:
        user.invitation_status = "email_failed"
    await session.commit()
    await session.refresh(user)
    return UserResponse.model_validate(user)


@router.post("/users/{user_id}/resend-invitation", response_model=UserResponse)
async def resend_invitation(
    user_id: str, request: Request, admin: CurrentUser, session: Session
) -> UserResponse:
    await enforce_same_origin(request)
    if admin.role != "administrator":
        raise HTTPException(status_code=403, detail="Administrator access required.")
    user = await session.get(User, user_id)
    if user is None or not user.is_active or user.invitation_status == "accepted":
        raise HTTPException(status_code=404, detail="Pending invitation not found.")
    old_invitations = (
        await session.scalars(
            select(Invitation).where(
                Invitation.user_id == user.id,
                Invitation.used_at.is_(None),
            )
        )
    ).all()
    for old_invitation in old_invitations:
        old_invitation.used_at = datetime.now(UTC)
    raw_token = secrets.token_urlsafe(40)
    session.add(
        Invitation(
            user_id=user.id,
            token_hash=_hash(raw_token),
            expires_at=datetime.now(UTC) + timedelta(hours=24),
        )
    )
    user.invitation_status = "pending"
    await session.commit()
    setup_url = get_settings().frontend_url.rstrip("/") + "/setup?token=" + raw_token
    try:
        await send_invitation(user.email, user.full_name, user.role, setup_url)
        user.invitation_status = "sent"
    except RuntimeError:
        user.invitation_status = "email_failed"
    await session.commit()
    await session.refresh(user)
    return UserResponse.model_validate(user)


@router.patch("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    payload: UserUpdate,
    request: Request,
    admin: CurrentUser,
    session: Session,
) -> UserResponse:
    await enforce_same_origin(request)
    if admin.role != "administrator":
        raise HTTPException(status_code=403, detail="Administrator access required.")
    user = await session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if user.id == admin.id and (
        payload.is_active is False or (payload.role is not None and payload.role != "administrator")
    ):
        raise HTTPException(
            status_code=409,
            detail="You cannot deactivate or demote your own administrator account.",
        )
    if payload.is_active is False and user.role == "administrator":
        active_admins = await session.scalar(
            select(func.count())
            .select_from(User)
            .where(User.role == "administrator", User.is_active.is_(True))
        )
        if (active_admins or 0) <= 1:
            raise HTTPException(
                status_code=409,
                detail="The last active administrator cannot be deactivated.",
            )
    if payload.role and user.role == "administrator" and payload.role != "administrator":
        active_admins = await session.scalar(
            select(func.count())
            .select_from(User)
            .where(User.role == "administrator", User.is_active.is_(True))
        )
        if (active_admins or 0) <= 1:
            raise HTTPException(
                status_code=409,
                detail="The last active administrator cannot be demoted.",
            )
    if payload.role is not None:
        user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
        if not user.is_active:
            sessions = (
                await session.scalars(
                    select(AuthSession).where(
                        AuthSession.user_id == user.id,
                        AuthSession.revoked_at.is_(None),
                    )
                )
            ).all()
            for item in sessions:
                item.revoked_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(user)
    return UserResponse.model_validate(user)
