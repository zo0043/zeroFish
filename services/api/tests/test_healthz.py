from __future__ import annotations


async def test_healthz(api_client):
    response = await api_client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

