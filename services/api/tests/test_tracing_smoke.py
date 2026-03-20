from __future__ import annotations

from app.infrastructure.observability import (
    TRACE_CORRELATION_ID_HEADER,
    TRACE_ID_HEADER,
    TRACE_REQUEST_ID_HEADER,
)


async def test_healthz_assigns_trace_headers(api_client) -> None:
    response = await api_client.get("/healthz")

    assert response.status_code == 200
    assert response.headers[TRACE_REQUEST_ID_HEADER]
    assert response.headers[TRACE_CORRELATION_ID_HEADER] == response.headers[TRACE_REQUEST_ID_HEADER]
    assert response.headers[TRACE_ID_HEADER]


async def test_healthz_preserves_incoming_trace_headers(api_client) -> None:
    response = await api_client.get(
        "/healthz",
        headers={
            TRACE_REQUEST_ID_HEADER: "req-123",
            TRACE_CORRELATION_ID_HEADER: "corr-456",
            TRACE_ID_HEADER: "trace-789",
        },
    )

    assert response.status_code == 200
    assert response.headers[TRACE_REQUEST_ID_HEADER] == "req-123"
    assert response.headers[TRACE_CORRELATION_ID_HEADER] == "corr-456"
    assert response.headers[TRACE_ID_HEADER] == "trace-789"
