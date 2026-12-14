from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd


SCHEMA = """
CREATE TABLE IF NOT EXISTS mappings (
  name TEXT PRIMARY KEY, payload TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS ishikawa (
  id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT, problem TEXT, category TEXT,
  cause TEXT, subcause TEXT, status TEXT, evidence TEXT, owner TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS why5 (
  id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT, problem TEXT, chain TEXT,
  root_cause TEXT, evidence TEXT, validation TEXT, action TEXT, owner TEXT, due_date TEXT, status TEXT,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS fmea (
  id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT, process TEXT, step TEXT, failure_mode TEXT,
  effect TEXT, potential_cause TEXT, current_control TEXT, severity INTEGER, occurrence INTEGER,
  detection INTEGER, recommended_action TEXT, owner TEXT, due_date TEXT,
  final_severity INTEGER, final_occurrence INTEGER, final_detection INTEGER, status TEXT,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS actions (
  id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT, what_action TEXT, why_action TEXT, where_action TEXT,
  when_date TEXT, who TEXT, how_action TEXT, expected_cost REAL, actual_cost REAL, status TEXT,
  progress REAL, evidence TEXT, expected_result TEXT, actual_result TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS dmaic (
  id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT, phase TEXT, item TEXT, content TEXT,
  completed INTEGER DEFAULT 0, updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS dmaic_projects (
  project TEXT PRIMARY KEY, phase TEXT NOT NULL, phase_payloads TEXT NOT NULL,
  completed_phases TEXT NOT NULL, updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS dmaic_evidence (
  project TEXT NOT NULL, evidence_id TEXT NOT NULL, text TEXT NOT NULL,
  classification TEXT NOT NULL, available_from_phase TEXT NOT NULL,
  source TEXT, metadata TEXT NOT NULL DEFAULT '{}',
  period_start TEXT, period_end TEXT, available_on TEXT,
  PRIMARY KEY(project, evidence_id)
);
CREATE TABLE IF NOT EXISTS dmaic_history (
  id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL, phase TEXT,
  event TEXT NOT NULL, details TEXT NOT NULL DEFAULT '{}',
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


class Database:
    def __init__(self, path: str | Path = "root_cause_analytics.db") -> None:
        self.path = str(path)
        with self.connect() as conn:
            conn.executescript(SCHEMA)
            self._ensure_evidence_dates(conn)

    @staticmethod
    def _ensure_evidence_dates(conn: sqlite3.Connection) -> None:
        required = ("period_start", "period_end", "available_on")
        present = {row["name"] for row in conn.execute("PRAGMA table_info(dmaic_evidence)")}
        if set(required) <= present:
            return
        conn.execute("BEGIN IMMEDIATE")
        present = {row["name"] for row in conn.execute("PRAGMA table_info(dmaic_evidence)")}
        for column in required:
            if column not in present:
                conn.execute(f"ALTER TABLE dmaic_evidence ADD COLUMN {column} TEXT")

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def execute(self, sql: str, params: tuple = ()) -> None:
        with self.connect() as conn:
            conn.execute(sql, params)
            conn.commit()

    def dataframe(self, table: str, project: str | None = None) -> pd.DataFrame:
        allowed = {"ishikawa", "why5", "fmea", "actions", "dmaic", "mappings", "dmaic_projects", "dmaic_evidence", "dmaic_history"}
        if table not in allowed:
            raise ValueError("Tabela inválida")

        if table == "dmaic_projects":
            order_by = "updated_at DESC"
        elif table == "dmaic_evidence":
            order_by = "rowid ASC"
        elif table == "mappings":
            order_by = "rowid DESC"
        else:
            order_by = "id DESC"

        with self.connect() as conn:
            if project is not None and table != "mappings":
                return pd.read_sql_query(
                    f"SELECT * FROM {table} WHERE project = ? ORDER BY {order_by}",
                    conn,
                    params=(project,),
                )
            return pd.read_sql_query(f"SELECT * FROM {table} ORDER BY {order_by}", conn)

    def save_mapping(self, name: str, mapping: dict[str, str | None]) -> None:
        self.execute(
            "INSERT INTO mappings(name, payload) VALUES(?, ?) ON CONFLICT(name) DO UPDATE SET payload=excluded.payload, created_at=CURRENT_TIMESTAMP",
            (name, json.dumps(mapping, ensure_ascii=False)),
        )

    def load_mappings(self) -> dict[str, dict[str, str | None]]:
        frame = self.dataframe("mappings")
        return {row["name"]: json.loads(row["payload"]) for _, row in frame.iterrows()}



    def save_project_state(self, state) -> None:
        with self.connect() as conn:
            self._write_project_state(conn, state)

    def _write_project_state(self, conn: sqlite3.Connection, state) -> None:
        conn.execute(
            """
            INSERT INTO dmaic_projects(project, phase, phase_payloads, completed_phases, updated_at)
            VALUES(?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(project) DO UPDATE SET
              phase=excluded.phase,
              phase_payloads=excluded.phase_payloads,
              completed_phases=excluded.completed_phases,
              updated_at=CURRENT_TIMESTAMP
            """,
            (
                state.project,
                state.phase,
                json.dumps(state.phase_payloads, ensure_ascii=False),
                json.dumps(state.completed_phases, ensure_ascii=False),
            ),
        )

    def load_project_state(self, project: str):
        from core.dmaic_state import ProjectState

        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT p.project, p.phase, p.phase_payloads, p.completed_phases,
                  EXISTS (
                    SELECT 1 FROM dmaic_history h
                    WHERE h.project=p.project AND h.phase=p.phase
                      AND h.event='dmaic_completed' AND p.phase='CONTROL'
                  ) AS completion_recorded
                FROM dmaic_projects p WHERE p.project=?
                """,
                (project,),
            ).fetchone()
        if row is None:
            return None

        completed_phases = json.loads(row["completed_phases"])
        if row["completion_recorded"] and row["phase"] not in completed_phases:
            completed_phases.append(row["phase"])

        return ProjectState(
            project=row["project"],
            phase=row["phase"],
            phase_payloads=json.loads(row["phase_payloads"]),
            completed_phases=completed_phases,
        )

    def save_evidence_registry(self, project: str, registry) -> None:
        with self.connect() as conn:
            self._write_evidence_registry(conn, project, registry)

    def _write_evidence_registry(self, conn: sqlite3.Connection, project: str, registry) -> None:
        from core.evidence_registry import EvidenceItem

        rows = []
        for item in registry.all():
            if not isinstance(item, EvidenceItem):
                raise TypeError("Registro de evidência inválido.")
            rows.append((
                project, item.id, item.text, item.classification,
                item.available_from_phase, item.source,
                json.dumps(item.metadata, ensure_ascii=False),
                item.period_start, item.period_end, item.available_on,
            ))

        conn.execute("DELETE FROM dmaic_evidence WHERE project=?", (project,))
        conn.executemany(
            """
            INSERT INTO dmaic_evidence(
              project, evidence_id, text, classification, available_from_phase, source, metadata,
              period_start, period_end, available_on
            ) VALUES(?,?,?,?,?,?,?,?,?,?)
            """,
            rows,
        )

    def load_evidence_registry(self, project: str):
        from core.evidence_registry import EvidenceItem, EvidenceRegistry

        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT evidence_id, text, classification, available_from_phase, source, metadata,
                       period_start, period_end, available_on
                FROM dmaic_evidence
                WHERE project=?
                ORDER BY rowid
                """,
                (project,),
            ).fetchall()
        return EvidenceRegistry([
            EvidenceItem(
                id=row["evidence_id"],
                text=row["text"],
                classification=row["classification"],
                available_from_phase=row["available_from_phase"],
                source=row["source"],
                metadata=json.loads(row["metadata"] or "{}"),
                period_start=row["period_start"],
                period_end=row["period_end"],
                available_on=row["available_on"],
            )
            for row in rows
        ])

    def save_coordinator_checkpoint(self, state, registry, event: str, details: dict) -> None:
        with self.connect() as conn:
            self._write_project_state(conn, state)
            self._write_evidence_registry(conn, state.project, registry)
            self._write_coordinator_history(conn, state.project, state.phase, event, details)

    def append_coordinator_history(self, project: str, phase: str, event: str, details: dict) -> None:
        with self.connect() as conn:
            self._write_coordinator_history(conn, project, phase, event, details)

    def _write_coordinator_history(
        self, conn: sqlite3.Connection, project: str, phase: str, event: str, details: dict
    ) -> None:
        conn.execute(
            """
            INSERT INTO dmaic_history(project, phase, event, details)
            SELECT ?, ?, ?, ?
            WHERE ? != 'dmaic_completed' OR NOT EXISTS (
              SELECT 1 FROM dmaic_history
              WHERE project=? AND phase=? AND event='dmaic_completed'
            )
            """,
            (project, phase, event, json.dumps(details, ensure_ascii=False), event, project, phase),
        )
