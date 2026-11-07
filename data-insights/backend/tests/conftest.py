import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.db.session import get_db


class MockAsyncSession:
    """Mock DB session for fast unit tests without requiring a live PostgreSQL instance."""
    async def execute(self, *args, **kwargs):
        class MockResult:
            def scalars(self):
                class MockScalars:
                    def all(self):
                        return []
                return MockScalars()
            def scalar_one_or_none(self):
                return None
            def fetchone(self):
                return (1,)
        return MockResult()

    def add(self, *args, **kwargs):
        pass

    async def commit(self):
        pass

    async def rollback(self):
        pass

    async def refresh(self, *args, **kwargs):
        pass

    async def close(self):
        pass


async def override_get_db():
    session = MockAsyncSession()
    try:
        yield session
    finally:
        await session.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture
async def async_client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
