"""Generic API preserves useful results and explains channel outcomes."""

from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import FastAPI

from context_graph.api.routes.query import router
from context_graph.ports.errors import RuntimeFencedError
from context_graph.retrieval.engine import RetrievalEngine
from context_graph.settings import DecaySettings
from tests.unit.test_retrieval_engine import FakeGraphReads, _event


async def post(graph, keyword):
    app = FastAPI()
    app.include_router(router)
    app.state.retrieval = RetrievalEngine(graph, decay=DecaySettings(), keyword_index=keyword)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as api:
        return await api.post(
            "/query/subgraph", json=dict(query="find invoice", session_id="s1", agent_id="agent-1")
        )


@pytest.mark.parametrize("state", ["empty", "disabled", "failed", "partial"])
async def test_channel_outcomes_at_response(state):
    graph = FakeGraphReads([_event("invoice")] if state == "partial" else [])
    keyword = None if state == "disabled" else AsyncMock()
    if keyword is not None:
        keyword.search.return_value = []
        if state in {"failed", "partial"}:
            keyword.search.side_effect = TimeoutError("sensitive driver details")
    response = await post(graph, keyword)
    assert response.status_code == 200
    body = response.json()
    meta = body["meta"]
    assert meta["channel_outcomes"]["bm25"]["status"] == ("failed" if state == "partial" else state)
    assert meta["channel_outcomes"]["vector"]["status"] == "disabled"
    assert meta["channel_outcomes"]["graph"]["status"] == (
        "success" if state == "partial" else "empty"
    )
    assert meta["retrieval_channels"]["bm25"] == 0
    assert meta["partial"] is (state == "partial")
    assert ("invoice" in body["nodes"]) is (state == "partial")
    assert "sensitive driver details" not in response.text


@pytest.mark.parametrize("exc", [RuntimeFencedError("stale"), PermissionError("forbidden")])
async def test_fences_escape_partial_response(exc):
    graph = FakeGraphReads([_event("invoice")])
    keyword = AsyncMock()
    keyword.search.side_effect = exc
    with pytest.raises(type(exc)):
        await post(graph, keyword)
