import json
import sqlite3
from datetime import date

import pytest

from core.database import Database
from core.dmaic_coordinator import DMAICCoordinator
from core.dmaic_state import ProjectState
from core.evidence_registry import EvidenceItem, EvidenceRegistry


def test_original_sqlite_schema_recovers_and_migrates_without_rewriting_history(tmp_path):
    file = tmp_path / "anterior.sqlite"
    with sqlite3.connect(file) as conn:
        conn.executescript("""
            CREATE TABLE dmaic_evidence (
              project TEXT NOT NULL, evidence_id TEXT NOT NULL, text TEXT NOT NULL,
              classification TEXT NOT NULL, available_from_phase TEXT NOT NULL,
              source TEXT, metadata TEXT NOT NULL DEFAULT '{}',
              PRIMARY KEY(project, evidence_id)
            );
            INSERT INTO dmaic_evidence VALUES
              ('Legado', 'D1', 'Registro legado', 'FATO', 'DEFINE', 'Ficha', '{"recorte":"A"}');
            CREATE TABLE dmaic_history (
              id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL, phase TEXT,
              event TEXT NOT NULL, details TEXT NOT NULL DEFAULT '{}',
              created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            INSERT INTO dmaic_history(project, phase, event, details)
            VALUES ('Legado', 'DEFINE', 'gate_evaluated', '{"status":"READY"}');
        """)
    store = Database(file)
    registry = store.load_evidence_registry("Legado")
    original, = registry.all()
    assert original.metadata == {"recorte": "A"}
    assert original.available_on is None
    registry.upsert(EvidenceItem(
        "D1", "Registro atualizado", "FATO", source="Ficha V2", metadata=original.metadata,
        period_start="2026-01-01", period_end="2026-01-10", available_on="2026-01-12",
    ))
    store.save_evidence_registry("Legado", registry)

    recovered = Database(file)
    assert recovered.load_evidence_registry("Legado").all() == registry.all()
    assert recovered.dataframe("dmaic_history", "Legado").details.tolist() == ['{"status":"READY"}']


@pytest.mark.parametrize("target", ["decision_evidence_ids", "causes", "benefits"])
def test_same_phase_future_dated_reference_is_hidden_from_decision_audit(target, tmp_path):
    state = ProjectState("Fase e data", phase="ANALYZE")
    state.update_payload({"analysis_question": "Pergunta", "evidence": "Relato disponível"})
    if target == "decision_evidence_ids":
        state.update_payload({target: ["A12"]})
    else:
        state.update_payload({target: [{
            "status": "VALIDADA" if target == "causes" else "REALIZADO",
            "description": "Causa de ensaio", "evidence_id": "A12",
        }]})
    evidence = EvidenceRegistry([
        EvidenceItem("A12", "Resultado liberado no dia 15", "FATO", "ANALYZE",
                     source="Teste", available_on="2026-01-15"),
        EvidenceItem("I01", "Resultado de fase posterior", "FATO", "IMPROVE", available_on="2026-01-01"),
    ])
    store = Database(tmp_path / "datas.sqlite")
    result = DMAICCoordinator(state, evidence, store=store, as_of=date(2026, 1, 14)).evaluate()
    assert result.blocked
    assert "FUTURE_INFORMATION_LEAK" in {item.code for item in result.findings}
    assert result.hidden_evidence_count == 2
    assert "A12" not in store.dataframe("dmaic_history", state.project).iloc[0].details

    result = DMAICCoordinator(state, evidence, store=store, as_of=date(2026, 1, 15)).evaluate()
    assert not result.blocked
    assert result.visible_evidence_ids == ["A12"]
    latest = json.loads(store.dataframe("dmaic_history", state.project).iloc[0].details)
    assert latest["evaluated_on"] == "2026-01-15"
    assert latest["evidence_links"][0]["evidence_id"] == "A12"
    assert latest["hidden_evidence_count"] == 1


def test_estimate_cannot_satisfy_linked_cause_or_realized_saving():
    state = ProjectState("Prova", phase="ANALYZE")
    state.update_payload({
        "analysis_question": "Pergunta", "evidence": "Triagem",
        "causes": [{"status": "VALIDADA", "evidence_id": "E1", "evidence": "Ignorar fallback"}],
        "benefits": [{"status": "REALIZADO", "evidence_id": "E1", "evidence": "Ignorar fallback"}],
    })
    registry = EvidenceRegistry([EvidenceItem("E1", "Estimativa inicial", "ESTIMATIVA")])
    result = DMAICCoordinator(state, registry).evaluate()
    assert {item.code for item in result.findings} == {"CAUSE_WITHOUT_EVIDENCE", "FINANCIAL_EVIDENCE_REQUIRED"}


def test_rejects_inverted_evidence_period():
    with pytest.raises(ValueError, match="início do período"):
        EvidenceItem("A1", "Registro", "FATO", period_start="2026-01-02", period_end="2026-01-01")


def test_history_query_keeps_blank_scope_separate(tmp_path):
    store = Database(tmp_path / "escopo.sqlite")
    store.append_coordinator_history("Projeto A", "DEFINE", "gate_evaluated", {"status": "READY"})
    assert store.dataframe("dmaic_history", "").empty
    assert len(store.dataframe("dmaic_history", "Projeto A")) == 1
    assert len(store.dataframe("dmaic_history")) == 1
