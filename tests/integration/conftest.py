import pytest

from app import create_app
from src.repository import SQLiteErgonomicsRepository


@pytest.fixture
def db_path(tmp_path) -> str:
    return str(tmp_path / "test_ergonomics.db")


@pytest.fixture
def repository(db_path) -> SQLiteErgonomicsRepository:
    return SQLiteErgonomicsRepository(db_path=db_path)


@pytest.fixture
def client(db_path):
    app = create_app(db_path=db_path)
    app.config.update(TESTING=True)
    with app.test_client() as test_client:
        yield test_client
