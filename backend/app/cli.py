import argparse
import asyncio
from sqlalchemy import func, select
from app.db.models import User
from app.db.session import get_engine
from app.security.session_auth import hash_password
from app.core.config import get_settings
from sqlalchemy.ext.asyncio import async_sessionmaker


async def create_admin(email: str, full_name: str, password: str) -> None:
    from sqlalchemy.ext.asyncio import create_async_engine
    settings = get_settings()
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is required.")
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    try:
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as session:
            count = await session.scalar(select(func.count()).select_from(User).where(User.role == "administrator"))
            if count:
                raise RuntimeError("An administrator already exists. Use the admin user-management screen.")
            user = User(email=email.lower(), full_name=full_name, role="administrator", is_active=True,
                        invitation_status="accepted", password_hash=hash_password(password))
            session.add(user)
            await session.commit()
            print(f"Administrator account created: {email}")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SchoolAssist account administration")
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create-admin")
    create.add_argument("--email", required=True)
    create.add_argument("--name", required=True)
    create.add_argument("--password", required=True)
    args = parser.parse_args()
    if args.command == "create-admin":
        asyncio.run(create_admin(args.email, args.name, args.password))
