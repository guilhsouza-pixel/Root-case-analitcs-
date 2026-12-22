from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from typing import Iterable

from core.schema import normalize

PHASE_ORDER = {
    "DEFINE": 1,
    "MEASURE": 2,
    "ANALYZE": 3,
    "IMPROVE": 4,
    "CONTROL": 5,
}

EVIDENCE_STATES = {"FATO", "CÁLCULO", "ESTIMATIVA", "HIPÓTESE", "RECOMENDAÇÃO", "A CONFIRMAR"}
BENEFIT_STATES = {"POTENCIAL", "ESTIMADO", "VALIDADO", "REALIZADO", "APROVADO FINANCEIRAMENTE"}


@dataclass
class GateFinding:
    code: str
    severity: str
    message: str


@dataclass
class GateResult:
    phase: str
    ready: bool
    findings: list[GateFinding] = field(default_factory=list)

    @property
    def blockers(self) -> list[GateFinding]:
        return [x for x in self.findings if x.severity == "BLOCKER"]


def _has_value(value: object) -> bool:
    if isinstance(value, str):
        return value.strip().casefold() not in {"", "a confirmar", "a medir", "a definir", "não informado", "não disponível", "pendente"}
    if isinstance(value, list):
        return any(_has_value(item) for item in value)
    return value is not None and value != {}


def validate_evidence_labels(items: Iterable[dict]) -> list[GateFinding]:
    findings: list[GateFinding] = []
    for item in items:
        state = str(item.get("classification", "")).upper().strip()
        if state and state not in EVIDENCE_STATES:
            findings.append(GateFinding("INVALID_EVIDENCE_STATE", "BLOCKER", f"Classificação de evidência inválida: {state}."))
    return findings


def validate_benefit(benefit: dict) -> list[GateFinding]:
    findings: list[GateFinding] = []
    status = str(benefit.get("status", "")).upper().strip()
    if status and status not in BENEFIT_STATES:
        findings.append(GateFinding("INVALID_BENEFIT_STATUS", "BLOCKER", f"Status de benefício inválido: {status}."))
    if status in {"REALIZADO", "APROVADO FINANCEIRAMENTE"} and not _has_value(benefit.get("evidence") or None):
        findings.append(GateFinding("FINANCIAL_EVIDENCE_REQUIRED", "BLOCKER", "Benefício realizado/aprovado exige evidência de realização ou validação financeira."))
    benefit_type = normalize(benefit.get("type"))
    if "amount" in benefit and (benefit.get("direct_saving") or status in {"REALIZADO", "APROVADO FINANCEIRAMENTE"}):
        if not benefit_type:
            findings.append(GateFinding("FINANCIAL_TYPE_REQUIRED", "BLOCKER", "Informe o tipo de benefício declarado."))
        amount = benefit.get("amount")
        if type(amount) not in (int, float) or not isfinite(amount) or amount <= 0:
            findings.append(GateFinding("FINANCIAL_AMOUNT_REQUIRED", "BLOCKER", "Informe o valor positivo do benefício declarado."))
    avoided_capex = benefit_type in {
        "capex evitado", "investimento de implantacao evitado",
        "investimento de implantacao evitado capex", "capex avoidance",
    }
    indirect_benefit = benefit_type in {"cost avoidance", "produtividade teorica", "beneficio ambiental"}
    if (avoided_capex or indirect_benefit) and benefit.get("direct_saving") is True:
        findings.append(GateFinding("FALSE_DIRECT_SAVING", "BLOCKER", "CAPEX evitado, cost avoidance, produtividade teórica ou benefício ambiental não podem ser classificados como saving direto."))
    if avoided_capex and benefit.get("recurring") is True:
        findings.append(GateFinding("RECURRING_CAPEX_AVOIDANCE", "BLOCKER", "CAPEX de implantação evitado é um benefício pontual."))
    return findings




def validate_benefit_set(benefits: list[dict]) -> list[GateFinding]:
    findings: list[GateFinding] = []
    groups: dict[str, list[dict]] = {}
    for benefit in benefits:
        group = str(benefit.get("double_count_group", "")).strip()
        if group and benefit.get("direct_saving") is True:
            groups.setdefault(group, []).append(benefit)
    for group, members in groups.items():
        if len(members) > 1:
            findings.append(GateFinding(
                "FINANCIAL_DOUBLE_COUNT",
                "BLOCKER",
                f"Mais de um saving direto deriva da mesma redução ({group}); revisar dupla contagem.",
            ))
    return findings


def validate_premise_conflicts(conflicts: Iterable[dict]) -> list[GateFinding]:
    findings: list[GateFinding] = []
    for conflict in conflicts:
        if conflict.get("resolved"):
            continue
        if conflict.get("material", True):
            findings.append(GateFinding(
                "UNRESOLVED_MATERIAL_PREMISE",
                "BLOCKER",
                "Há premissas materiais conflitantes ainda não reconciliadas.",
            ))
        else:
            findings.append(GateFinding(
                "UNRESOLVED_MINOR_PREMISE",
                "WARNING",
                "Há premissa conflitante não material ainda pendente.",
            ))
    return findings


def validate_indicator_role(payload: dict) -> list[GateFinding]:
    role = str(payload.get("primary_indicator_role", "")).lower().strip()
    if role in {"driver", "x", "diagnostic", "process driver"}:
        return [GateFinding(
            "PRIMARY_INDICATOR_IS_DRIVER",
            "BLOCKER",
            "O indicador primário deve representar o problema/resultado (Y); drivers de processo podem ser indicadores diagnósticos ou secundários.",
        )]
    return []


def validate_baseline_alignment(payload: dict) -> list[GateFinding]:
    if payload.get("baseline_aligned_to_primary_indicator") is False:
        return [GateFinding(
            "BASELINE_INDICATOR_MISMATCH",
            "BLOCKER",
            "O baseline informado não mede o mesmo indicador primário do projeto.",
        )]
    return []




def validate_statistical_governance(payload: dict) -> list[GateFinding]:
    findings: list[GateFinding] = []
    if payload.get("capability_claimed"):
        if (payload.get("process_stability_checked") is not True
                or payload.get("process_stable", True) is not True
                or payload.get("control_chart_signals")):
            findings.append(GateFinding(
                "CAPABILITY_WITHOUT_STABILITY",
                "BLOCKER",
                "Cp/Cpk não devem sustentar decisão de capacidade sem verificação prévia da estabilidade do processo.",
            ))
        if not _has_value(payload.get("specification_limits_source") or None):
            findings.append(GateFinding(
                "SPEC_LIMITS_UNVERIFIED",
                "BLOCKER",
                "Limites de especificação usados em Cp/Cpk precisam de fonte/requisito válido; não podem ser inferidos dos dados observados.",
            ))
        if payload.get("spec_limits_from_observed_min_max"):
            findings.append(GateFinding(
                "OBSERVED_RANGE_USED_AS_SPEC",
                "BLOCKER",
                "Mínimo e máximo observados não são limites de especificação.",
            ))
    if payload.get("control_chart_claimed") and not _has_value(payload.get("control_chart_method") or None):
        findings.append(GateFinding(
            "CONTROL_CHART_METHOD_REQUIRED",
            "BLOCKER",
            "Uma conclusão de estabilidade por CEP precisa registrar o tipo de carta e sua adequação ao dado/amostragem.",
        ))
    return findings


def validate_cause(cause: dict, phase: str | None = None) -> list[GateFinding]:
    status = str(cause.get("status", "HIPÓTESE")).upper().strip()
    if status not in {"VALIDADA", "CAUSA RAIZ", "CONFIRMADA"}:
        return []
    if phase in {"DEFINE", "MEASURE"}:
        return [GateFinding(f"CAUSE_CONFIRMED_IN_{phase}", "BLOCKER", "A confirmação de causa raiz pertence à etapa Analyze e exige evidência.")]
    if not _has_value(cause.get("evidence") or None):
        return [GateFinding("CAUSE_WITHOUT_EVIDENCE", "BLOCKER", "Uma causa não pode ser validada sem evidência observável ou mensurável.")]
    return []


def validate_phase(phase: str, payload: dict) -> GateResult:
    phase = phase.upper().strip()
    findings: list[GateFinding] = []

    if phase not in PHASE_ORDER:
        return GateResult(phase, False, [GateFinding("UNKNOWN_PHASE", "BLOCKER", "Fase DMAIC inválida.")])

    findings.extend(validate_evidence_labels(payload.get("evidence_items", [])))
    benefits = payload.get("benefits", [])
    for benefit in benefits:
        findings.extend(validate_benefit(benefit))
    findings.extend(validate_benefit_set(benefits))
    findings.extend(validate_premise_conflicts(payload.get("premise_conflicts", [])))
    findings.extend(validate_indicator_role(payload))
    findings.extend(validate_baseline_alignment(payload))
    findings.extend(validate_statistical_governance(payload))
    for cause in payload.get("causes", []):
        findings.extend(validate_cause(cause, phase))

    if payload.get("uses_future_result"):
        findings.append(GateFinding("FUTURE_INFORMATION_LEAK", "BLOCKER", "A avaliação usa evidência indisponível na fase ou na data de corte."))

    if phase in {"DEFINE", "MEASURE", "ANALYZE"} and (
        payload.get("solution_committed") is True or _has_value(payload.get("selected_improvement"))
    ):
        findings.append(GateFinding(f"SOLUTION_IN_{phase}", "BLOCKER", "A seleção da solução pertence à etapa Improve."))

    if phase == "DEFINE":
        for key, label in [
            ("problem_statement", "declaração do problema/oportunidade"),
            ("scope", "escopo"),
            ("primary_indicator", "indicador primário"),
            ("team_roles", "papéis principais"),
        ]:
            if not _has_value(payload.get(key)):
                findings.append(GateFinding("DEFINE_MISSING_" + key.upper(), "BLOCKER", f"Define sem {label} suficiente."))

        if _has_value(payload.get("numeric_target")) and not _has_value(payload.get("baseline")):
            findings.append(GateFinding("TARGET_WITHOUT_BASELINE", "BLOCKER", "Meta numérica não deve ser validada sem baseline medido ou fonte equivalente."))

    elif phase == "MEASURE":
        for key, label in [
            ("primary_indicator", "indicador primário"),
            ("measurement_definition", "definição de medição"),
            ("data_source", "fonte de dados"),
            ("baseline", "baseline"),
        ]:
            if not _has_value(payload.get(key)):
                findings.append(GateFinding("MEASURE_MISSING_" + key.upper(), "BLOCKER", f"Measure sem {label} suficiente."))

        if payload.get("measurement_system_required") and not payload.get("measurement_system_checked"):
            findings.append(GateFinding("MSA_PENDING", "BLOCKER", "O sistema de medição precisa ser verificado antes de usar os dados como baseline."))

    elif phase == "ANALYZE":
        if not _has_value(payload.get("analysis_question")):
            findings.append(GateFinding("ANALYZE_NO_QUESTION", "BLOCKER", "Analyze precisa declarar a pergunta que está sendo testada."))
        if not _has_value(payload.get("evidence")):
            findings.append(GateFinding("ANALYZE_NO_EVIDENCE", "BLOCKER", "Analyze precisa registrar evidência para sustentar a decisão."))
        if payload.get("forced_tool"):
            findings.append(GateFinding("FORCED_TOOL", "BLOCKER", "Ferramenta não deve ser obrigatória apenas por pertencer ao catálogo."))

    elif phase == "IMPROVE":
        if not _has_value(payload.get("selected_improvement")):
            findings.append(GateFinding("IMPROVE_NO_SOLUTION", "BLOCKER", "Improve precisa registrar a melhoria selecionada."))
        if payload.get("pilot_required") and not _has_value(payload.get("pilot_evidence")):
            findings.append(GateFinding("IMPROVE_PILOT_PENDING", "BLOCKER", "A melhoria exige piloto/teste antes da implementação em escala."))
        if payload.get("high_risk") and not _has_value(payload.get("risk_assessment")):
            findings.append(GateFinding("IMPROVE_RISK_ASSESSMENT_PENDING", "BLOCKER", "Melhoria de alto risco exige avaliação de riscos antes da implementação."))
        if not _has_value(payload.get("implementation_evidence")):
            findings.append(GateFinding("IMPROVE_NO_IMPLEMENTATION_EVIDENCE", "BLOCKER", "Implementação precisa de evidência de execução ou teste."))

    elif phase == "CONTROL":
        for key, label in [
            ("control_indicator", "indicador de controle"),
            ("owner", "responsável"),
            ("frequency", "frequência"),
            ("reaction_plan", "plano de reação"),
        ]:
            if not _has_value(payload.get(key)):
                findings.append(GateFinding("CONTROL_MISSING_" + key.upper(), "BLOCKER", f"Control sem {label}."))
        if payload.get("result_claimed") and not _has_value(payload.get("sustainment_evidence")):
            findings.append(GateFinding("CONTROL_NO_SUSTAINMENT", "BLOCKER", "Resultado sustentado exige evidência de acompanhamento após implementação."))

    return GateResult(phase, not any(x.severity == "BLOCKER" for x in findings), findings)
