from __future__ import annotations

import json
import os
from pathlib import Path

import httpx
import pytest

API_BASE = os.getenv("TRACTIAN_API", "http://localhost:8000")
MATERIAL = Path(os.getenv("TRACTIAN_MATERIAL",
                          str(Path.home() / "projeto" / "tractian-material")))


def _api_up() -> bool:
    try:
        return httpx.get(f"{API_BASE}/companies/comp_forja_br", timeout=3).status_code == 200
    except httpx.HTTPError:
        return False


requires_api = pytest.mark.skipif(not _api_up(), reason="API industrial não está no ar")


@pytest.fixture(scope="session")
def api_base() -> str:
    return API_BASE


@pytest.fixture(scope="session")
def cases() -> list[dict]:
    return json.loads((MATERIAL / "agent-input" / "cases.json").read_text())
