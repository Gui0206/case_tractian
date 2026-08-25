"""Cliente HTTP da API industrial. Preserva o envelope {mode, notes, data} — nunca o esconde."""
from __future__ import annotations

from typing import Any

import httpx


class TractianClient:
    """Cliente fino. Erros HTTP viram conteúdo estruturado (o agente raciocina sobre eles)."""

    def __init__(self, base_url: str, user_id: str | None = None, seed: str | None = None,
                 timeout: float = 10.0):
        self.base_url = base_url.rstrip("/")
        self.user_id = user_id
        self.seed = seed
        self._http = httpx.Client(timeout=timeout)

    def request(self, method: str, path: str, *, params: dict[str, Any] | None = None,
                json: dict[str, Any] | None = None) -> dict[str, Any]:
        params = dict(params or {})
        if method == "GET" and self.seed is not None and "seed" not in params:
            params["seed"] = self.seed
        headers = {"x-user-id": self.user_id} if self.user_id else {}
        try:
            resp = self._http.request(method, f"{self.base_url}{path}", params=params,
                                      json=json, headers=headers)
        except httpx.HTTPError as exc:  # falha transiente: reportada como conteúdo
            return {"http_status": 0, "mode": "unavailable",
                    "notes": f"Erro de rede: {type(exc).__name__}", "data": {}}
        try:
            body = resp.json()
        except ValueError:
            body = {"raw": resp.text[:500]}
        if isinstance(body, dict):
            body.setdefault("http_status", resp.status_code)
        else:
            body = {"http_status": resp.status_code, "data": body}
        return body

    def close(self) -> None:
        self._http.close()
