"""Read counts are collected in memory and saved in batches, off the query path."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

from context_graph.adapters.memory.graph import MemoryGraphStore
from context_graph.domain.models import SubgraphQuery
from context_graph.retrieval import RetrievalEngine
from context_graph.retrieval.access import AccessRecorder
from context_graph.settings import DecaySettings, QuerySettings

if TYPE_CHECKING:
    import pytest


class Writes:
    """The one GraphReads method the recorder uses, with its calls."""

    def __init__(self, failures: int = 0) -> None:
        self.calls: list[tuple[list[str], str]] = []
        self.failures = failures

    async def record_access(self, event_ids: list[str], accessed_at: str) -> None:
        if self.failures:
            self.failures -= 1
            raise RuntimeError("unavailable")
        self.calls.append((sorted(event_ids), accessed_at))


async def test_many_reads_are_saved_by_one_write() -> None:
    graph = Writes()
    recorder = AccessRecorder(graph)  # type: ignore[arg-type]
    recorder.note(["a", "b"])
    recorder.note(["a"])
    assert graph.calls == []
    await recorder.flush()
    await recorder.flush()
    assert [ids for ids, _at in graph.calls] == [["a", "a", "b"]]
    assert graph.calls[0][1]


async def test_running_task_saves_and_stop_saves_the_rest() -> None:
    graph = Writes()
    recorder = AccessRecorder(graph, flush_interval_s=0.01)  # type: ignore[arg-type]
    recorder.start()
    recorder.note(["a"])
    for _ in range(100):
        if graph.calls:
            break
        await asyncio.sleep(0.01)
    recorder.note(["b"])
    await recorder.stop()
    assert sorted(i for ids, _at in graph.calls for i in ids) == ["a", "b"]


async def test_stop_waits_for_a_save_in_progress() -> None:
    entered, release, saved = asyncio.Event(), asyncio.Event(), []

    class Slow:
        async def record_access(self, event_ids: list[str], accessed_at: str) -> None:
            entered.set()
            await release.wait()
            saved.extend(event_ids)

    recorder = AccessRecorder(Slow(), flush_interval_s=0.001)  # type: ignore[arg-type]
    recorder.start()
    recorder.note(["a"])
    await entered.wait()
    stopping = asyncio.create_task(recorder.stop())
    await asyncio.sleep(0)
    release.set()
    await stopping
    assert saved == ["a"]


async def test_failed_save_is_dropped_and_later_saves_continue() -> None:
    graph = Writes(failures=1)
    recorder = AccessRecorder(graph)  # type: ignore[arg-type]
    recorder.note(["a"])
    await recorder.flush()
    recorder.note(["b"])
    await recorder.flush()
    assert [ids for ids, _at in graph.calls] == [["b"]]


async def test_pending_events_are_bounded() -> None:
    graph = Writes()
    recorder = AccessRecorder(graph, max_pending_events=2)  # type: ignore[arg-type]
    recorder.note(["a", "b", "c", "a"])
    await recorder.flush()
    assert graph.calls[0][0] == ["a", "a", "b"]


async def _graph() -> MemoryGraphStore:
    graph = MemoryGraphStore()
    event: dict[str, Any] = {
        "event_id": "b3904ad4-50ea-4544-9091-3425362a25ba",
        "event_type": "tool.execute",
        "occurred_at": "2026-12-01T00:00:00+00:00",
        "session_id": "s1",
        "agent_id": "a1",
        "trace_id": "t1",
        "global_position": "1-0",
    }
    await graph._upsert_nodes([(("Event", event["event_id"]), event)])
    return graph


QUERY = SubgraphQuery(query="what happened", session_id="s1", agent_id="a1")


async def test_query_with_a_recorder_does_not_write() -> None:
    graph = await _graph()
    recorder = AccessRecorder(graph.reads)
    engine = RetrievalEngine(graph.reads, decay=DecaySettings(), access_recorder=recorder)
    assert len((await engine.get_subgraph(QUERY)).nodes) == 1
    await engine.get_context("s1")
    (props,) = graph.nodes.values()
    assert not props.get("access_count")
    await recorder.flush()
    (props,) = graph.nodes.values()
    assert props["access_count"] == 2


async def test_recording_off_leaves_the_graph_unchanged() -> None:
    graph = await _graph()
    before = {key: dict(props) for key, props in graph.nodes.items()}
    engine = RetrievalEngine(graph.reads, decay=DecaySettings(), record_access=False)
    first = await engine.get_subgraph(QUERY)
    await engine.get_context("s1")
    assert first.nodes
    assert graph.nodes == before


def test_recording_can_be_switched_off_by_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    assert QuerySettings().record_access is True
    monkeypatch.setenv("CG_QUERY_RECORD_ACCESS", "false")
    assert QuerySettings().record_access is False
