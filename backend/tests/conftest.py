from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import main
from backend.repository import ClaimRepository


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ClaimRepository:
    value = ClaimRepository(tmp_path / "test.db")
    monkeypatch.setattr(main, "repository", value)
    return value


@pytest.fixture
def client(repository: ClaimRepository) -> Iterator[TestClient]:
    with TestClient(main.app) as value:
        yield value
