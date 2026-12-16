"""Journal for version-bound Workbench evaluations. No active store handles."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from context_graph.workbench.prompt_comparison import fingerprint
from context_graph.workbench.store import ConflictError

if TYPE_CHECKING:
    from context_graph.workbench.store import Store


class PromptRuns:
    def __init__(self, store: Store):
        self.store = store
        with store.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS prompt_runs (
                id TEXT PRIMARY KEY, scope TEXT NOT NULL, status TEXT NOT NULL, record TEXT NOT NULL
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS prompt_run_scope ON prompt_runs(scope)")

    def interrupt_orphans(self) -> None:
        with self.store.connect() as db:
            db.execute("UPDATE prompt_runs SET status='interrupted' WHERE status='running'")

    def latest(
        self,
        scope: str,
        base: str,
        revision: int,
        dataset: str | None,
        candidate: str | None,
        backend: str = "isolated-memory",
    ) -> dict[str, Any] | None:
        with self.store.connect() as db:
            row = db.execute(
                "SELECT status,record FROM prompt_runs WHERE scope=? ORDER BY rowid DESC LIMIT 1",
                (scope,),
            ).fetchone()
        if not row:
            return None
        status, raw = row
        record: dict[str, Any] = json.loads(raw)
        if status == "complete":
            expected = record.pop("seal")
            if expected != fingerprint(record):
                raise ConflictError("Comparison evidence is inconsistent.")
            record["seal"] = expected
            if backend != record.get("backend", "isolated-memory") or (
                base,
                revision,
                dataset,
                candidate,
            ) != (
                record["base"],
                record["revision"],
                record["dataset"],
                record["candidate"],
            ):
                status = "stale"
                record.pop("report", None)
        return dict(record, status=status)

    def start(
        self,
        scope: str,
        author: str,
        base: str,
        revision: int,
        dataset: str,
        candidate: str,
        reviewed: str | None,
        openai_calls: int = 0,
        previous_run: str | None = None,
        backend: str = "isolated-memory",
    ) -> dict[str, Any]:
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            current = db.execute(
                "SELECT revision,base,candidate FROM prompt_history "
                "WHERE scope=? ORDER BY revision DESC LIMIT 1",
                (scope,),
            ).fetchone()
            if current != (revision, base, candidate):
                raise ConflictError("Save a current draft first.")
            prior = db.execute(
                "SELECT id,status FROM prompt_runs WHERE scope=? ORDER BY rowid DESC LIMIT 1",
                (scope,),
            ).fetchone()
            if openai_calls and previous_run != (prior[0] if prior else None):
                raise ConflictError("A newer comparison exists. Refresh before spending again.")
            if prior and prior[1] == "running":
                raise ConflictError("Comparison already in progress.")
            if prior and prior[1] == "interrupted" and prior[0] != reviewed:
                raise ConflictError(
                    "Review the interrupted comparison before starting a fresh run."
                )
            record = dict(
                id=str(uuid4()),
                scope=scope,
                author=author,
                base=base,
                revision=revision,
                dataset=dataset,
                candidate=candidate,
                started=datetime.now(UTC).isoformat(),
                reviewed=reviewed,
                openai_calls=openai_calls,
                previous_run=previous_run,
                backend=backend,
                progress={},
            )
            db.execute(
                "INSERT INTO prompt_runs VALUES (?,?,'running',?)",
                (record["id"], scope, json.dumps(record)),
            )
            return record

    def update(self, record: dict[str, Any], status: str = "running") -> None:
        if status == "complete":
            record["finished"] = datetime.now(UTC).isoformat()
            record["seal"] = fingerprint(record)
        with self.store.connect() as db:
            if (
                db.execute(
                    "UPDATE prompt_runs SET status=?,record=? "
                    "WHERE id=? AND scope=? AND status='running'",
                    (status, json.dumps(record), record["id"], record["scope"]),
                ).rowcount
                != 1
            ):
                raise ConflictError("Comparison ownership changed.")
