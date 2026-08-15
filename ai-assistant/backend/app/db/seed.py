from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.config import settings
from app.models.user import User
from app.core.security import hash_password


async def seed_admin_user(session: AsyncSession):
    """Seed default Admin users (ADMIN_EMAIL and admin@gmail.com) if not present"""
    admin_emails = list(set([settings.ADMIN_EMAIL.lower(), "admin@gmail.com"]))
    admin_password = settings.ADMIN_PASSWORD

    for email in admin_emails:
        stmt = select(User).where(User.email == email)
        result = await session.execute(stmt)
        existing_admin = result.scalar_one_or_none()

        if not existing_admin:
            admin_user = User(
                email=email,
                hashed_password=hash_password(admin_password),
                first_name="System",
                last_name="Admin",
                role="admin"
            )
            session.add(admin_user)
            await session.commit()
            print(f"✅ Seeded admin user: {email}")
        elif existing_admin.role != "admin":
            existing_admin.role = "admin"
            await session.commit()
