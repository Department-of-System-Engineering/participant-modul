import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../src"))

import pytest
from unittest.mock import MagicMock
from fastapi.testclient import TestClient
from src.main import app
from src.database import get_db


@pytest.fixture
def mock_db():
    """
    Mocks the database session via FastAPI dependency injection.
    Overrides get_db in the database module.
    """
    mock_session = MagicMock()

    def override_get_db():
        yield mock_session

    app.dependency_overrides[get_db] = override_get_db

    yield mock_session

    app.dependency_overrides.clear()


@pytest.fixture
def client():
    with TestClient(app) as client:
        yield client