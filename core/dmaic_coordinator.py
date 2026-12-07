from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from typing import Any

from core.dmaic_state import PHASES, ProjectState
from core.dmaic_validator import GateFinding, validate_phase
from core.evidence_registry import EvidenceRegistry
from core.tool_router import ToolDecision, select_tools


@dataclass
class CoordinationResult:
    project: str
    phase: str
    status: str
    next_phase: str | None
    findings: list[GateFinding]
    tools: list[ToolDecision]
    visible_evidence_ids: list[str]
    hidden_evidence_count: int
    pending_evidence_ids: list[str]

    @property
    def blocked(self) -> bool:
        return self.status == "BLOCKED"


class DMAICCoordinator:
    def __init__(
        self,
        state: ProjectState,
        evidence: EvidenceRegistry | None = None,
        store: Any | None = None,
    ) -> None:
        self.state = state
        self.evidence = evidence or EvidenceRegistry()
        self.store = store

    def _save_event(self, state: ProjectState, event: str, details: dict) -> None:
        if self.store is not None:
            self.store.save_coordinator_checkpoint(state, self.evidence, event, details)

    def _record(self, event: str, **details: Any) -> None:
        self._save_event(self.state, event, details)
        self.state.record(event, **details)

    def evaluate(self) -> CoordinationResult:
        phase = self.state.phase
        payload = self.state.payload()
        visible = self.evidence.visible(phase)
        visible_ids = [item.id for item in visible]
        pending_ids = [item.id for item in self.evidence.pending(phase)]
        hidden_ids = {item.id for item in self.evidence.hidden(phase)}
        decision_ids = payload.get("decision_evidence_ids", [])
        payload["evidence_items"] = self.evidence.as_validator_payload(phase)
        if any(item_id in hidden_ids for item_id in decision_ids):
            payload["uses_future_result"] = True

        findings = validate_phase(phase, payload).findings
        for item_id in decision_ids:
            if item_id in pending_ids:
                findings.append(GateFinding(
                    "PENDING_DECISION_EVIDENCE", "BLOCKER",
                    f"A evidência {item_id} está pendente e ainda não sustenta a decisão.",
                ))
            elif item_id not in visible_ids and item_id not in hidden_ids:
                findings.append(GateFinding(
                    "DECISION_EVIDENCE_NOT_FOUND", "BLOCKER",
                    f"A evidência {item_id} não está cadastrada.",
                ))
        tools = select_tools(phase, payload)

        blocker_codes = [item.code for item in findings if item.severity == "BLOCKER"]
        if blocker_codes:
            status = "BLOCKED"
            next_phase = None
        else:
            status = "READY_WITH_PENDING" if pending_ids else "READY"
            if phase == "CONTROL":
                next_phase = None
            else:
                next_phase = PHASES[PHASES.index(phase) + 1]

        result = CoordinationResult(
            project=self.state.project,
            phase=phase,
            status=status,
            next_phase=next_phase,
            findings=findings,
            tools=tools,
            visible_evidence_ids=visible_ids,
            hidden_evidence_count=len(hidden_ids),
            pending_evidence_ids=pending_ids,
        )
        self._record(
            "gate_evaluated",
            status=status,
            next_phase=next_phase,
            blockers=blocker_codes,
            tools=[item.tool for item in tools],
            visible_evidence=[asdict(item) for item in visible],
            hidden_evidence_count=result.hidden_evidence_count,
            pending_evidence_ids=pending_ids,
            decision_evidence_ids=[item_id for item_id in decision_ids if item_id in visible_ids],
        )
        return result

    def advance(self) -> CoordinationResult:
        result = self.evaluate()
        if result.blocked:
            self._record(
                "advance_blocked",
                blockers=[
                    item.code
                    for item in result.findings
                    if item.severity == "BLOCKER"
                ],
            )
            return result

        completed = list(self.state.completed_phases)
        if self.state.phase not in completed:
            completed.append(self.state.phase)
        if result.next_phase is None:
            if completed != self.state.completed_phases:
                details = {"status": result.status}
                self._save_event(
                    replace(self.state, completed_phases=completed), "dmaic_completed", details,
                )
                self.state.completed_phases.append(self.state.phase)
                self.state.record("dmaic_completed", **details)
            return result

        self._save_event(
            replace(self.state, phase=result.next_phase, completed_phases=completed),
            "phase_changed",
            {"previous_phase": self.state.phase, "new_phase": result.next_phase},
        )
        self.state.move_to(result.next_phase)
        return self.evaluate()
