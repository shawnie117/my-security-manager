import os
import tempfile

# Must be set before the app package is imported so settings pick these up.
_TMP_DIR = tempfile.mkdtemp(prefix="vault-tests-")
os.environ["VAULT_DATABASE_URL"] = "sqlite:///" + os.path.join(_TMP_DIR, "test.db").replace("\\", "/")
os.environ["VAULT_COOKIE_SECURE"] = "0"  # TestClient talks plain http

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, engine  # noqa: E402
from app.deps import session_store  # noqa: E402
from app.main import app  # noqa: E402
from app.routers.auth import login_limiter  # noqa: E402

PASSWORD = "correct-horse-battery-staple-42"


@pytest.fixture(autouse=True)
def fresh_state():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session_store.clear()
    login_limiter.clear()
    yield


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def register_and_login(client: TestClient, username: str, password: str = PASSWORD) -> None:
    resp = client.post("/api/auth/register", json={"username": username, "password": password})
    assert resp.status_code == 201, resp.text
    resp = client.post("/api/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text


def new_client() -> TestClient:
    return TestClient(app)
