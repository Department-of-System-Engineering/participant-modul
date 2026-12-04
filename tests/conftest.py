import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../src"))

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from src.main import app

@pytest.fixture
def mock_db():
    """
    Mocks the database connection via FastAPI dependency injection.
    Overrides get_db_dependency in the demographics router.
    """
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value.__enter__ = MagicMock(return_value=mock_cursor)
    mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

    def override_get_db():
        yield mock_conn

    from src.main import app
    from src.routers.demographics import get_db_dependency
    app.dependency_overrides[get_db_dependency] = override_get_db

    yield mock_cursor

    app.dependency_overrides.clear()

@pytest.fixture
def client():
    with TestClient(app) as client:
        yield client