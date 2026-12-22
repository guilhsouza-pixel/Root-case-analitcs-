import json
import os
import sqlite3
import sys

import pytest

from core.checkpoint_store import Checkpoints, read_source
from core.database import Database
from core.dmaic_coordinator import DMAICCoordinator
from core.dmaic_state import ProjectState
from core.evidence_registry import EvidenceItem, EvidenceRegistry


@pytest.fixture(params=["sqlite", "postgresql"])
def reopen(request, tmp_path):
    if request.param == "sqlite":
        yield lambda: Checkpoints.sqlite(tmp_path / "dest.db")
        return
    if not (os.getenv("GITHUB_ACTIONS") == "true" or os.getenv("TEST_LOCAL_PG") == "1"):
        pytest.skip("Execute com TEST_LOCAL_PG=1 para iniciar PostgreSQL descartável")
    if sys.platform != "linux":
        pytest.skip("Servidor local de teste configurado para Linux")
    import pgserver
    with pgserver.get_server(tmp_path / "pg") as server:
        yield lambda: Checkpoints.postgresql(server.get_uri())


def seed(path):
    db = Database(path)
    for name in ("A", "B"):
        state = ProjectState(name, phase="CONTROL", completed_phases=["DEFINE", "MEASURE", "ANALYZE", "IMPROVE"])
        state.update_payload(dict(control_indicator="Y", owner="Equipe", frequency="diária",
                                  reaction_plan="Investigar", sustainment_evidence="Janela fictícia"))
        registry = EvidenceRegistry([EvidenceItem("E", name, "FATO", source="v1",
                                    metadata={"n": 9}, available_on="2026-01-01")])
        DMAICCoordinator(state, registry, db).evaluate()
        registry.upsert(EvidenceItem("E", name, "FATO", source="v2", period_start="2026-01-01"))
        db.save_coordinator_checkpoint(state, registry, "edited", {"source": "v2"})
    return db


def test_migrate_resume_close_and_replay(reopen, tmp_path):
    src = tmp_path / "source.db"
    db = seed(src)
    store = reopen()
    for name in ("A", "B"):
        assert store.migrate(src, name) == (1, 2)
        assert store.migrate(src, name) == (1, 2)
        state, registry, events = store.restore(name)
        assert events == read_source(src, name)[1]
        assert state == db.load_project_state(name)
        assert registry.all() == db.load_evidence_registry(name).all()
        assert json.loads(events[0]["details"])["visible_evidence"][0]["source"] == "v1"
    for _ in range(2):
        store = reopen()
        state, registry, _ = store.restore("A")
        assert not DMAICCoordinator(state, registry, store).advance().blocked
    store.migrate(src, "A")
    state, registry, history = reopen().restore("A")
    assert sum(e["event"] == "dmaic_completed" for e in history) == 1
    assert len(store.restore("B")[2]) == 2
    assert registry.all()[0].source == "v2"
    with pytest.raises(KeyError):
        store.restore("C")
    db.append_coordinator_history("A", "CONTROL", "new", {})
    with pytest.raises(ValueError, match="origem"):
        store.migrate(src, "A")
    assert reopen().restore("A")[2] == history


def test_rollback_and_stale_write(reopen, tmp_path):
    src = tmp_path / "source.db"
    seed(src)
    first, second = reopen(), reopen()
    first.migrate(src, "A")
    state, registry, history = first.restore("A")
    stale, old, _ = second.restore("A")
    state.update_payload({"new": True})
    first.save_coordinator_checkpoint(state, registry, "dmaic_completed", {})
    with pytest.raises(ValueError, match="conflito"):
        second.save_coordinator_checkpoint(stale, old, "edit", {})
    registry.remove("E")
    state.update_payload({"lost": True})
    # Unique index fails after the revision was inserted, forcing a rollback.
    errors = (sqlite3.IntegrityError,)
    if first.postgres:
        import psycopg
        errors = (psycopg.errors.UniqueViolation,)
    with pytest.raises(errors):
        first.save_coordinator_checkpoint(state, registry, "dmaic_completed", {})
    loaded, items, events = reopen().restore("A")
    assert loaded.payload()["new"] and "lost" not in loaded.payload()
    assert items.all()[0].id == "E"
    assert events[:-1] == history


def test_tc008_complete_history_survives_migration(reopen, tmp_path):
    from pathlib import Path
    from docs.homologation.tc008.executar import PROJECT, run

    folder = Path(__file__).parents[1] / "docs/homologation/tc008"
    src = tmp_path / "tc008.db"
    output = run(folder / "observacoes.csv", src)
    assert output == json.loads((folder / "primeiro_resultado.json").read_text(encoding="utf-8"))
    source = Database(src)
    snapshot, history = read_source(src, PROJECT)
    assert reopen().migrate(src, PROJECT) == (len(snapshot["evidence"]), len(history))
    loaded, registry, restored = reopen().restore(PROJECT)
    assert restored == history
    assert loaded == source.load_project_state(PROJECT)
    assert registry.all() == source.load_evidence_registry(PROJECT).all()
    assert sum(event["event"] == "dmaic_completed" for event in restored) == 1
