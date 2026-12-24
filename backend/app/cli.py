# backend/app/cli.py
import argparse
import asyncio
import sys
from getpass import getpass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.db.models import User
from app.security.session_auth import hash_password


async def create_admin(email: str, full_name: str, password: str) -> None:
    settings = get_settings()
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is required.")
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    try:
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as session:
            count = await session.scalar(
                select(func.count()).select_from(User).where(User.role == "administrator")
            )
            if count:
                raise RuntimeError(
                    "An administrator already exists. Use the staff account management screen."
                )
            user = User(
                email=email.strip().lower(),
                full_name=full_name.strip(),
                role="administrator",
                is_active=True,
                invitation_status="accepted",
                password_hash=hash_password(password),
            )
            session.add(user)
            await session.commit()
            print(f"Administrator account created: {email}")
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="SchoolAssist account administration")
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create-admin")
    create.add_argument("--email", required=True)
    create.add_argument("--name", required=True)
    create.add_argument(
        "--password",
        help="Avoid this option where possible; it may be stored in shell history.",
    )
    args = parser.parse_args()
    if args.command == "create-admin":
        password = args.password or getpass("New administrator password (12+ characters): ")
        if not args.password:
            confirmation = getpass("Confirm password: ")
            if password != confirmation:
                raise SystemExit("Passwords do not match.")
        asyncio.run(create_admin(args.email, args.name, password))


if __name__ == "__main__":
    main()
