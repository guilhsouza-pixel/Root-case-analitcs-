"""Replay do TC008. A chave de avaliação é comparada fora deste processo."""
from __future__ import annotations

import csv
import json
import sys
from datetime import date
from pathlib import Path

from core.database import Database
from core.dmaic_coordinator import DMAICCoordinator
from core.dmaic_state import ProjectState
from core.evidence_registry import EvidenceItem

PROJECT = "TC008 — Conferência fictícia de ordens"


def run(csv_path: Path, db_path: Path) -> dict:
    with csv_path.open(newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))

    def rate(group):
        cohort = [row for row in rows if row["grupo"] == group]
        return 100 * sum(int(row["fora_prazo"]) for row in cohort) / sum(
            int(row["inspecionados"]) for row in cohort
        )

    metrics = {}
    stages = []

    def replay(step, day, values, items=()):
        day = date.fromisoformat(day)
        store = Database(db_path)
        state = store.load_project_state(PROJECT) or ProjectState(PROJECT)
        registry = store.load_evidence_registry(PROJECT)
        for item in items:
            registry.upsert(item)
        state.update_payload(values)
        coordinator = DMAICCoordinator(state, registry, store=store, as_of=day)
        decision = coordinator.evaluate()
        coordinator.advance()
        after = Database(db_path).load_project_state(PROJECT)
        stages.append([
            step, decision.phase, decision.status,
            sorted(item.code for item in decision.findings if item.severity == "BLOCKER"),
            after.phase,
        ])
        return decision

    replay("definir", "2026-01-05", {
        "problem_statement": "Há ordens liberadas após o prazo informado.",
        "scope": "Conferência fictícia do turno A",
        "primary_indicator": "Ordens fora do prazo por ordem conferida",
        "primary_indicator_role": "y", "team_roles": ["Operação", "Qualidade"],
        "decision_evidence_ids": ["D1"],
    }, [EvidenceItem("D1", "Ocorrências narradas na abertura", "FATO",
                     source="TC008 · registro inicial", available_on="2026-01-05")])

    replay("denominador_pendente", "2026-01-10", {
        "primary_indicator": "Ordens fora do prazo por ordem conferida",
        "measurement_definition": "Ordens após o horário limite divididas pelas conferidas",
        "data_source": "Contagem consolidada por turno", "baseline": "A confirmar",
    })
    metrics["baseline_pct"] = rate("baseline")
    replay("baseline_fechado", "2026-01-12", {
        "baseline": metrics["baseline_pct"], "baseline_aligned_to_primary_indicator": True,
        "decision_evidence_ids": ["M1"],
    }, [EvidenceItem(
        "M1", f"Taxa de referência: {metrics['baseline_pct']}%", "CÁLCULO", "MEASURE",
        source="TC008 · diário de conferência", period_start="2026-01-01",
        period_end="2026-01-10", available_on="2026-01-12",
    )])

    metrics["ensaio_com_checagem_pct"] = rate("lote_com_checagem")
    metrics["ensaio_sem_checagem_pct"] = rate("lote_sem_checagem")
    metrics["diferenca_ensaio_pp"] = metrics["ensaio_sem_checagem_pct"] - metrics["ensaio_com_checagem_pct"]
    early = replay("causa_antes_da_data", "2026-01-14", {
        "analysis_question": "O efeito acompanha a etapa de checagem no ensaio?",
        "evidence": "Protocolo de comparação registrado",
        "causes": [{"description": "Ausência da checagem no ensaio", "status": "VALIDADA", "evidence_id": "A1"}],
    }, [EvidenceItem(
        "A1", f"Diferença observada no ensaio: {metrics['diferenca_ensaio_pp']} pp", "CÁLCULO", "ANALYZE",
        source="TC008 · ficha A v1", period_start="2026-01-13",
        period_end="2026-01-14", available_on="2026-01-15",
    )])
    on_time = replay("ensaio_disponivel", "2026-01-15", {})

    metrics["piloto_pct"] = rate("piloto")
    replay("piloto_sem_implantacao", "2026-01-18", {
        "selected_improvement": "Incluir a checagem na instrução do turno A", "pilot_required": True,
        "pilot_evidence": f"Piloto registrou {metrics['piloto_pct']}%",
        "decision_evidence_ids": ["I1"],
    }, [EvidenceItem(
        "I1", f"Taxa medida no piloto: {metrics['piloto_pct']}%", "CÁLCULO", "IMPROVE",
        source="TC008 · diário de piloto", period_start="2026-01-16",
        period_end="2026-01-17", available_on="2026-01-18",
    )])
    replay("implantacao_registrada", "2026-01-22", {
        "implementation_evidence": "Instrução revisada e liberada no turno A",
        "decision_evidence_ids": ["I1", "I2"],
    }, [EvidenceItem("I2", "Revisão aprovada pela supervisão fictícia", "FATO", "IMPROVE",
                     source="TC008 · instrução v2", available_on="2026-01-22")])

    metrics["controle_pct"] = rate("controle")
    metrics["custo_evitado_estimado_brl"] = 4 * 75
    benefit = {"type": "Cost avoidance", "amount": metrics["custo_evitado_estimado_brl"],
               "evidence_id": "C2"}
    replay("beneficio_indevido", "2026-02-09", {
        "control_indicator": "Ordens fora do prazo por ordem conferida",
        "owner": "Operação", "frequency": "Semanal",
        "reaction_plan": "Reabrir análise se a taxa superar 3% no período",
        "result_claimed": True, "sustainment_evidence": f"Taxa de {metrics['controle_pct']}% em três janelas",
        "benefits": [{**benefit, "status": "REALIZADO", "direct_saving": True}],
        "decision_evidence_ids": ["C1"],
    }, [
        EvidenceItem("C1", f"Taxa consolidada: {metrics['controle_pct']}%", "CÁLCULO", "CONTROL",
                     source="TC008 · controle semanal", period_start="2026-01-23",
                     period_end="2026-02-09", available_on="2026-02-09"),
        EvidenceItem("C2", "Horas potenciais vezes taxa fictícia, sem desembolso comprovado",
                     "ESTIMATIVA", "CONTROL", source="TC008 · memória de estimativa", available_on="2026-02-09"),
    ])
    final = replay("controle_sustentado", "2026-02-10", {
        "benefits": [{**benefit, "status": "ESTIMADO", "direct_saving": False}],
    })

    store = Database(db_path)
    recovered = store.load_project_state(PROJECT)
    benefits = recovered.payload()["benefits"]
    metrics["saving_direto_realizado_brl"] = sum(
        item["amount"] for item in benefits
        if not final.blocked and item["direct_saving"] and item["status"] in {"REALIZADO", "APROVADO FINANCEIRAMENTE"}
    )

    registry = store.load_evidence_registry(PROJECT)
    registry.upsert(EvidenceItem(
        "A1", "Ajuste de referência documental", "CÁLCULO", "ANALYZE", source="TC008 · ficha A v2",
        period_start="2026-01-13", period_end="2026-01-14", available_on="2026-01-15",
    ))
    store.save_evidence_registry(PROJECT, registry)
    history = Database(db_path).dataframe("dmaic_history", PROJECT)
    original = [
        item for row in history[history.phase == "ANALYZE"].itertuples()
        if row.event == "gate_evaluated" for item in json.loads(row.details)["visible_evidence"]
        if item["id"] == "A1"
    ]
    return {
        "indicadores": metrics,
        "etapas": stages,
        "fases_concluidas": recovered.completed_phases,
        "encerramentos": int((history.event == "dmaic_completed").sum()),
        "ensaio_visivel_antes_da_data": "A1" in early.visible_evidence_ids,
        "ensaio_visivel_na_data": "A1" in on_time.visible_evidence_ids,
        "fonte_original_depois_de_editar": original[0]["source"] if original else None,
    }


if __name__ == "__main__":
    csv_path, db_path = map(Path, sys.argv[1:])
    if db_path.exists():
        raise FileExistsError(db_path)
    print(json.dumps(run(csv_path, db_path), ensure_ascii=False, indent=2))
