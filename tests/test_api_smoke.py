"""Contrato mínimo da API fornecida: envelope, overrides fixos, permissões, justificativa."""
import httpx
import pytest

from tests.conftest import API_BASE, requires_api

pytestmark = requires_api


def test_envelope_shape():
    body = httpx.get(f"{API_BASE}/assets/asset_M101", params={"seed": "complete"}).json()
    assert set(body) >= {"mode", "notes", "data"}
    assert body["mode"] == "complete"


def test_g501_fixed_override_beats_seed():
    """Cenário fixo do gabarito: RMS do G501 é unavailable mesmo com seed=complete."""
    body = httpx.get(f"{API_BASE}/assets/asset_G501/rms", params={"seed": "complete"}).json()
    assert body["mode"] == "unavailable"
    assert body["data"] == {}


def test_determinism_same_seed_same_mode():
    a = httpx.get(f"{API_BASE}/assets/asset_B204/spectrum", params={"seed": "exp-1"}).json()
    b = httpx.get(f"{API_BASE}/assets/asset_B204/spectrum", params={"seed": "exp-1"}).json()
    assert a["mode"] == b["mode"]


def test_action_requires_permission():
    r = httpx.post(f"{API_BASE}/models/mdl_vib_v3/request-retraining",
                   headers={"x-user-id": "usr_bruno"},  # operator: só read
                   json={"justification": "x" * 30})
    assert r.status_code == 403


def test_action_requires_justification():
    r = httpx.post(f"{API_BASE}/analyses/an_9906/reprocess",
                   headers={"x-user-id": "usr_lucas"},  # mechanic: action_low
                   json={"justification": "curta"})
    assert r.status_code == 400


@pytest.mark.parametrize("user,expected", [("usr_pedro", 200), ("usr_bruno", 403)])
def test_escalate_permission_matrix(user, expected):
    r = httpx.post(f"{API_BASE}/cases/case_tkt_inv_04/escalate",
                   headers={"x-user-id": user},
                   json={"justification": "Caso exige inspeção de campo pela equipe local."})
    assert r.status_code == expected
