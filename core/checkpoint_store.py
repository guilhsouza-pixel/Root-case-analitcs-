"""Isolated coordinator store. Only the caller supplies a database, never the app."""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path

from core.dmaic_state import ProjectState
from core.evidence_registry import EvidenceItem, EvidenceRegistry

_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS poc_revision (
       project TEXT NOT NULL, version INTEGER NOT NULL, snapshot TEXT NOT NULL,
       PRIMARY KEY(project, version))""",
    """CREATE TABLE IF NOT EXISTS poc_event (
       project TEXT NOT NULL, version INTEGER NOT NULL, ordinal INTEGER NOT NULL,
       event TEXT NOT NULL, payload TEXT NOT NULL,
       PRIMARY KEY(project, version, ordinal),
       FOREIGN KEY(project, version) REFERENCES poc_revision(project, version))""",
    """CREATE UNIQUE INDEX IF NOT EXISTS poc_closed ON poc_event(project)
       WHERE event='dmaic_completed'""",
)


def _encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True)


def read_source(path, project):
    """Read one consistent snapshot of a SQLite database at the integrated schema."""
    uri = Path(path).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        row = db.execute("SELECT * FROM dmaic_projects WHERE project=?", (project,)).fetchone()
        if row is None:
            raise KeyError(project)
        items = []
        for item in db.execute("SELECT * FROM dmaic_evidence WHERE project=? ORDER BY rowid", (project,)):
            values = dict(item)
            values.pop("project")
            values["id"] = values.pop("evidence_id")
            values["metadata"] = json.loads(values["metadata"])
            items.append(EvidenceItem(**values).snapshot())
        events = [dict(e) for e in db.execute(
            "SELECT * FROM dmaic_history WHERE project=? ORDER BY id", (project,)
        )]
        return dict(phase=row["phase"], phase_payloads=json.loads(row["phase_payloads"]),
                    completed_phases=json.loads(row["completed_phases"]), evidence=items,
                    updated_at=row["updated_at"]), events


class Checkpoints:
    """One session per coordinator. A conflicting writer must reload the project."""

    def __init__(self, connect, postgres=False):
        self.connect = connect
        self.postgres = postgres
        self.versions = {}
        with self.transaction() as cur:
            for statement in _SCHEMA:
                cur.execute(statement)

    @classmethod
    def sqlite(cls, path):
        return cls(lambda: sqlite3.connect(path))

    @classmethod
    def postgresql(cls, dsn):
        import psycopg
        return cls(lambda: psycopg.connect(dsn), postgres=True)

    @contextmanager
    def transaction(self):
        with closing(self.connect()) as conn, conn:
            if not self.postgres:
                conn.execute("PRAGMA foreign_keys=ON")
                conn.execute("BEGIN")
            with closing(conn.cursor()) as cur:
                yield cur

    def _query(self, cur, sql, *args):
        cur.execute(sql.replace("?", "%s") if self.postgres else sql, args)
        return cur

    def _events(self, cur, project, version):
        rows = self._query(cur, """SELECT payload FROM poc_event
            WHERE project=? AND version<=? ORDER BY version,ordinal""", project, version)
        return [json.loads(row[0]) for row in rows]

    def _write(self, cur, project, version, snapshot, events):
        inserted = self._query(cur, """INSERT INTO poc_revision VALUES (?,?,?)
            ON CONFLICT(project,version) DO NOTHING""", project, version, _encode(snapshot))
        if inserted.rowcount != 1:
            raise ValueError("Versão em conflito. Reabra o projeto.")
        for ordinal, event in enumerate(events):
            self._query(cur, "INSERT INTO poc_event VALUES (?,?,?,?,?)",
                        project, version, ordinal, event["event"], _encode(event))

    def migrate(self, path, project):
        snapshot, events = read_source(path, project)
        with self.transaction() as cur:
            row = self._query(cur, """SELECT snapshot FROM poc_revision
                WHERE project=? AND version=1""", project).fetchone()
            if row is None:
                self._write(cur, project, 1, snapshot, events)
            if self._snapshot(cur, project, 1) != snapshot or self._events(cur, project, 1) != events:
                raise ValueError("Cópia diferente da origem. Migração cancelada.")
        return len(snapshot["evidence"]), len(events)

    def _snapshot(self, cur, project, version):
        row = self._query(cur, "SELECT snapshot FROM poc_revision WHERE project=? AND version=?",
                          project, version).fetchone()
        if not row:
            raise KeyError(project)
        return json.loads(row[0])

    def restore(self, project):
        with self.transaction() as cur:
            version = self._query(cur, "SELECT MAX(version) FROM poc_revision WHERE project=?",
                                  project).fetchone()[0]
            data = self._snapshot(cur, project, version)
            history = self._events(cur, project, version)
        self.versions[project] = version
        items = EvidenceRegistry([EvidenceItem(**item) for item in data.pop("evidence")])
        data.pop("updated_at")
        state = ProjectState(project, **data)
        if "CONTROL" not in state.completed_phases and any(
                e["event"] == "dmaic_completed" for e in history):
            state.completed_phases.append("CONTROL")
        return state, items, history

    def save_coordinator_checkpoint(self, state, registry, event, details):
        project = state.project
        version = self.versions.get(project, 0) + 1
        now = datetime.now(timezone.utc).isoformat()
        snapshot = dict(phase=state.phase, phase_payloads=state.phase_payloads,
                        completed_phases=state.completed_phases, updated_at=now,
                        evidence=[item.snapshot() for item in registry.all()])
        entry = dict(project=project, phase=state.phase, event=event, created_at=now,
                     details=_encode(details))
        with self.transaction() as cur:
            self._write(cur, project, version, snapshot, [entry])
        self.versions[project] = version
