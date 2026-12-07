import json
import sqlite3
from fractions import Fraction

import pytest

from core.database import Database
from core.dmaic_coordinator import DMAICCoordinator
from core.dmaic_state import PHASES, ProjectState
from core.dmaic_validator import validate_benefit
from core.evidence_registry import EvidenceItem, EvidenceRegistry


def findings(result):
    return {finding.code for finding in result.findings}


def test_cost_driver_does_not_replace_transport_baseline(tmp_path):
    state = ProjectState("TC005 — reprodução anonimizada")
    state.update_payload({
        "problem_statement": "Investigar custo de transporte de retornáveis.",
        "scope": "Fluxo de um componente entre fornecedor e planta",
        "primary_indicator": "custo de transporte por período",
        "team_roles": ["planejamento logístico"],
    })
    database = Database(tmp_path / "denso.sqlite")
    evidence = EvidenceRegistry([
        EvidenceItem("D1", "Oportunidade de acondicionamento reportada.", "FATO", source="Caso anonimizado"),
        EvidenceItem("M1", "Volume por embalagem é variável diagnóstica.", "FATO", "MEASURE"),
    ])
    coordinator = DMAICCoordinator(state, evidence, store=database)
    assert coordinator.evaluate().visible_evidence_ids == ["D1"]
    assert coordinator.advance().phase == "MEASURE"

    state.update_payload({
        "primary_indicator": "custo de transporte por período",
        "measurement_definition": "valor faturado por período e rota",
        "data_source": "a confirmar",
        "baseline": "a medir",
    })
    missing = coordinator.advance()
    assert findings(missing) == {"MEASURE_MISSING_DATA_SOURCE", "MEASURE_MISSING_BASELINE"}
    state.update_payload({"baseline": 24, "baseline_aligned_to_primary_indicator": False})
    mismatch = coordinator.advance()
    assert mismatch.blocked
    assert "BASELINE_INDICATOR_MISMATCH" in findings(mismatch)

    saved = database.load_project_state(state.project)
    assert saved.completed_phases == ["DEFINE"]
    assert all(not saved.payload(phase) for phase in PHASES[2:])


@pytest.mark.parametrize("kind", ["CAPEX evitado", "Investimento de implantação evitado (CAPEX)", "Cost-Avoidance"])
def test_avoided_capex_or_cost_cannot_be_direct_saving(kind):
    findings = validate_benefit({
        "type": kind, "status": "VALIDADO", "direct_saving": True,
    })
    assert {item.code for item in findings} == {"FALSE_DIRECT_SAVING"}


def test_financial_approval_does_not_make_avoided_capex_recurring():
    # TC007: numbers are fictitious. Approval concerns the investment comparison.
    reference, alternative = 1_250_000, 250_000
    assert reference - alternative == 1_000_000
    assert Fraction(reference - alternative, reference) == Fraction(4, 5)
    benefit = {
        "type": "CAPEX evitado",
        "status": "APROVADO FINANCEIRAMENTE",
        "direct_saving": False,
        "amount": reference - alternative,
        "evidence": "A confirmar",
    }
    assert {f.code for f in validate_benefit(benefit)} == {"FINANCIAL_EVIDENCE_REQUIRED"}
    benefit["evidence"] = "Parecer fictício sobre orçamento de implantação"
    assert validate_benefit(benefit) == []
    benefit["recurring"] = True
    assert {f.code for f in validate_benefit(benefit)} == {"RECURRING_CAPEX_AVOIDANCE"}


def test_gate_audit_keeps_evidence_as_seen_when_it_was_evaluated(tmp_path):
    db = Database(tmp_path / "trace.sqlite")
    state = ProjectState("Rastreabilidade")
    first = EvidenceItem("D1", "Relato original", "FATO", source="Registro v1",
                         metadata={"recorte": "posto A", "disponibilidade": "2026-01-09"})
    future = EvidenceItem("A1", "Hipótese futura", "HIPÓTESE", "ANALYZE", source="Ensaio")
    registry = EvidenceRegistry([first, future])
    state.update_payload({"decision_evidence_ids": ["D1"]})
    coordinator = DMAICCoordinator(state, registry, store=db)
    coordinator.evaluate()
    registry.upsert(EvidenceItem("D1", "Relato revisto", "FATO", source="Registro v2"))
    coordinator.evaluate()
    history = db.dataframe("dmaic_history", state.project)
    latest, original = map(json.loads, history["details"])

    assert original["visible_evidence"] == [{
        "id": "D1", "text": "Relato original", "classification": "FATO",
        "available_from_phase": "DEFINE", "source": "Registro v1", "metadata": first.metadata,
    }]
    assert latest["visible_evidence"][0]["source"] == "Registro v2"
    assert original["decision_evidence_ids"] == ["D1"]
    assert original["hidden_evidence_count"] == 1
    assert "A1" not in json.dumps(original)


@pytest.mark.parametrize(("evidence_id", "expected"), [
    ("I2", "FUTURE_INFORMATION_LEAK"),
    ("M1", "PENDING_DECISION_EVIDENCE"),
    ("404", "DECISION_EVIDENCE_NOT_FOUND"),
])
def test_gate_blocks_invalid_decision_reference(evidence_id, expected):
    state = ProjectState("Vínculos", phase="MEASURE")
    state.update_payload({
        "primary_indicator": "Y", "measurement_definition": "Definição",
        "baseline": 1, "data_source": "Fonte", "decision_evidence_ids": [evidence_id],
    })
    evidence = EvidenceRegistry([
        EvidenceItem("D1", "Evidência disponível", "FATO"),
        EvidenceItem("M1", "Confirmação pendente", "A CONFIRMAR", "MEASURE"),
        EvidenceItem("I2", "Piloto de fase posterior", "FATO", "IMPROVE"),
    ])
    result = DMAICCoordinator(state, evidence).advance()
    assert result.blocked
    assert findings(result) == {expected}


def test_gate_and_phase_transition_commit_atomically(tmp_path):
    db = Database(tmp_path / "atomic.sqlite")
    state = ProjectState("Transação")
    state.update_payload({
        "problem_statement": "Problema", "scope": "Escopo",
        "primary_indicator": "Y", "team_roles": ["Operação"],
    })
    registry = EvidenceRegistry([EvidenceItem("D1", "Novo registro", "FATO")])
    db.execute("""
        CREATE TRIGGER fail_evidence BEFORE INSERT ON dmaic_evidence
        BEGIN SELECT RAISE(ABORT, 'falha de gravação simulada'); END
    """)
    coordinator = DMAICCoordinator(state, registry, store=db)
    with pytest.raises(sqlite3.IntegrityError):
        coordinator.evaluate()
    assert db.load_project_state(state.project) is None
    assert db.dataframe("dmaic_history", state.project).empty
    assert state.history == []

    db.execute("DROP TRIGGER fail_evidence")
    db.execute("""
        CREATE TRIGGER fail_phase BEFORE INSERT ON dmaic_history WHEN NEW.event = 'phase_changed'
        BEGIN SELECT RAISE(ABORT, 'falha de transição simulada'); END
    """)
    with pytest.raises(sqlite3.IntegrityError):
        coordinator.advance()
    assert state.phase == db.load_project_state(state.project).phase == "DEFINE"
    assert db.dataframe("dmaic_history", state.project)["event"].tolist() == ["gate_evaluated"]

    db.execute("DROP TRIGGER fail_phase")
    assert coordinator.advance().phase == "MEASURE"
    assert db.load_project_state(state.project).completed_phases == ["DEFINE"]


def test_blind_synthetic_case_from_define_to_control(tmp_path):
    # The fixture packets below contain simulated observations, in release order.
    # This key belongs to the evaluator and never enters the coordinator payload.
    expected_rates = {
        "baseline": Fraction(1, 10),
        "clear": Fraction(1, 25),
        "obstructed": Fraction(13, 50),
        "pilot": Fraction(3, 200),
        "follow_up": Fraction(3, 200),
    }

    def pooled_rate(groups):
        return Fraction(sum(rejections for rejections, _ in groups),
                        sum(total for _, total in groups))

    state = ProjectState("TC006 — conferência fictícia da expedição")
    db = Database(tmp_path / "synthetic.sqlite")
    registry = EvidenceRegistry()
    coordinator = DMAICCoordinator(state, registry, store=db)
    released = []

    def release(evidence_id, text, *, metadata=None, classification="FATO"):
        registry.add(EvidenceItem(
            evidence_id, text, classification, state.phase, "Pacote sintético de homologação",
            metadata or {},
        ))
        released.append(evidence_id)
        assert coordinator.evaluate().visible_evidence_ids == released

    def require_block(*codes):
        result = coordinator.advance()
        assert result.phase == state.phase and result.next_phase is None
        assert result.blocked and findings(result) == set(codes)

    indicator = "Parcela de volumes rejeitados na primeira leitura"
    release("D1", "Há rejeições na primeira leitura da estação C.")
    state.update_payload({
        "problem_statement": "Rejeição de volumes na primeira leitura de etiquetas.",
        "scope": "Conferência de expedição na estação fictícia C",
        "primary_indicator": indicator,
        "team_roles": ["conferente", "coordenação do posto"],
        "decision_evidence_ids": ["D1"],
    })
    assert [tool.tool for tool in coordinator.evaluate().tools] == ["project_charter"]
    assert coordinator.advance().phase == "MEASURE"

    release("M1", "Janela de 05 a 09/01/2026. Lote B com denominador pendente.",
            metadata={"lotes": [[12, 100], [8, None], [10, 120]]}, classification="A CONFIRMAR")
    state.update_payload({
        "primary_indicator": indicator, "data_source": "Log da estação C",
        "measurement_definition": "Primeira leitura por ID de volume, deduplicada por janela",
        "baseline": "A medir",
    })
    require_block("MEASURE_MISSING_BASELINE")
    groups = [(12, 100), (8, 80), (10, 120)]
    release("M2", "Log reconciliado por ID de volume e com cobertura dos três lotes.",
            metadata={"lotes": groups, "tempo_min": 4.0, "recorte": "05 a 09/01/2026"})
    rate = pooled_rate(groups)
    assert rate == expected_rates["baseline"]
    state.update_payload({"baseline": float(rate), "decision_evidence_ids": ["M2"]})
    assert coordinator.advance().phase == "ANALYZE"

    release("A1", "O log histórico não descreve a condição do visor.", classification="HIPÓTESE")
    state.update_payload({
        "analysis_question": "A condição do visor altera a taxa de rejeição no ensaio?",
        "analysis_type": "technical_validation", "evidence": "Pendente",
    })
    require_block("ANALYZE_NO_EVIDENCE")
    clear, obstructed = [(1, 25), (1, 25)], [(7, 25), (6, 25)]
    release("A2", "Ensaio com leitor e configuração fixos e ordem alternada.",
            metadata={"limpo": clear, "obstruido": obstructed})
    assert pooled_rate(clear) == expected_rates["clear"]
    assert pooled_rate(obstructed) == expected_rates["obstructed"]
    state.update_payload({
        "evidence": "A2", "decision_evidence_ids": ["A2"],
        "causes": [{
            "status": "VALIDADA", "text": "Obstrução do visor no recorte do ensaio", "evidence": "A2",
        }],
    })
    assert [tool.tool for tool in coordinator.evaluate().tools] == ["technical_validation"]
    assert coordinator.advance().phase == "IMPROVE"

    rate_limit, time_limit = Fraction(3, 100), 5.0
    release("I1", "Selecionada limpeza padronizada para piloto com critérios de aceitação.",
            metadata={"limite_rejeicao": float(rate_limit), "limite_min": time_limit},
            classification="RECOMENDAÇÃO")
    state.update_payload({"selected_improvement": "Limpeza padronizada", "pilot_required": True})
    require_block("IMPROVE_PILOT_PENDING", "IMPROVE_NO_IMPLEMENTATION_EVIDENCE")
    pilot, pilot_time = [(1, 80), (2, 120)], 4.2
    release("I2", "Piloto fictício de duas semanas.",
            metadata={"leituras": pilot, "tempo_min": pilot_time})
    pilot_rate = pooled_rate(pilot)
    assert pilot_rate == expected_rates["pilot"] and pilot_rate <= rate_limit and pilot_time <= time_limit
    state.update_payload({"pilot_evidence": "I2", "decision_evidence_ids": ["I2"]})
    require_block("IMPROVE_NO_IMPLEMENTATION_EVIDENCE")
    release("I3", "Instrução emitida e aplicação em escala confirmada no início de turno.")
    state.update_payload({"implementation_evidence": "I3", "decision_evidence_ids": ["I2", "I3"]})
    assert coordinator.advance().phase == "CONTROL"

    release("C1", "Plano semanal com taxa, tempo por lote, inspeção e reação a desvios.")
    state.update_payload({
        "control_indicator": indicator, "owner": "coordenação", "frequency": "semanal",
        "reaction_plan": "Inspecionar visor, verificar padrão e registrar desvio se exceder critério.",
        "result_claimed": True,
    })
    require_block("CONTROL_NO_SUSTAINMENT")
    weeks = [(1, 100), (2, 100), (1, 100), (2, 100)]
    times = [4.0, 4.1, 4.2, 4.1]
    release("C2", "Acompanhamento de quatro semanas com a mesma definição de primeira leitura.",
            metadata={"semanas": weeks, "tempos_min": times})
    follow_up = pooled_rate(weeks)
    assert follow_up == expected_rates["follow_up"]
    assert all(Fraction(count, total) <= rate_limit for count, total in weeks)
    assert max(times) <= time_limit
    state.update_payload({"sustainment_evidence": "C2", "decision_evidence_ids": ["C1", "C2"]})
    closing = coordinator.advance()
    assert closing.next_phase is None and not closing.blocked

    saved = db.load_project_state(state.project)
    assert saved.completed_phases == list(PHASES)
    saved_evidence = db.load_evidence_registry(state.project)
    assert saved_evidence.all()[-1].metadata["tempos_min"] == times
    DMAICCoordinator(saved, saved_evidence, store=db).advance()
    history = db.dataframe("dmaic_history", state.project).sort_values("id")
    assert history.loc[history.event == "phase_changed", "phase"].tolist() == list(PHASES[1:])
    assert history.loc[history.event == "advance_blocked", "phase"].tolist() == [
        "MEASURE", "ANALYZE", "IMPROVE", "IMPROVE", "CONTROL",
    ]
    assert (history.event == "dmaic_completed").sum() == 1
