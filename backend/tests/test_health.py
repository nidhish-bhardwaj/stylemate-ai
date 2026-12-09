"""Tests for Phase 1 health, configuration, and CORS wiring."""

import asyncio
import httpx

from app.main import app


async def _request(method: str, path: str, headers: dict[str, str] | None = None) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.request(method, path, headers=headers)


def test_root_endpoint() -> None:
    response = asyncio.run(_request("GET", "/"))
    assert response.status_code == 200
    payload = response.json()
    assert payload["name"] == "StyleMate AI"
    assert payload["health_url"] == "/api/v1/health"


def test_health_endpoint() -> None:
    response = asyncio.run(_request("GET", "/api/v1/health"))
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["app_name"] == "StyleMate AI"
    assert payload["services"]["weather_provider"] == "open-meteo"
    assert payload["phase_status"]["phase_1_setup"] == "implemented"


def test_cors_allows_frontend_origin() -> None:
    response = asyncio.run(
        _request(
            "OPTIONS",
            "/api/v1/health",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET",
            },
        )
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"
