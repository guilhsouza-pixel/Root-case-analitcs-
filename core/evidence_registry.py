from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from zoneinfo import ZoneInfo
from typing import Iterable

from core.dmaic_state import PHASES

_PHASE_INDEX = {phase: index for index, phase in enumerate(PHASES)}


def evidence_today() -> date:
    return datetime.now(ZoneInfo("America/Sao_Paulo")).date()


@dataclass(frozen=True)
class EvidenceItem:
    id: str
    text: str
    classification: str
    available_from_phase: str = "DEFINE"
    source: str | None = None
    metadata: dict = field(default_factory=dict)
    period_start: str | None = None
    period_end: str | None = None
    available_on: str | None = None

    def __post_init__(self) -> None:
        phase = self.available_from_phase.upper().strip()
        if phase not in _PHASE_INDEX:
            raise ValueError(f"Fase de liberação inválida: {self.available_from_phase}")
        object.__setattr__(self, "available_from_phase", phase)
        for name in ("period_start", "period_end", "available_on"):
            value = getattr(self, name)
            if value is not None:
                try:
                    canonical = date.fromisoformat(value).isoformat()
                except (TypeError, ValueError) as exc:
                    raise ValueError("Use datas no formato AAAA-MM-DD.") from exc
                object.__setattr__(self, name, canonical)
        if self.period_start and self.period_end and self.period_start > self.period_end:
            raise ValueError("O início do período deve ser anterior ou igual ao fim.")

    def snapshot(self) -> dict:
        data = asdict(self)
        for name in ("period_start", "period_end", "available_on"):
            if data[name] is None:
                del data[name]
        return data


class EvidenceRegistry:
    def __init__(self, items: Iterable[EvidenceItem] | None = None) -> None:
        self._items: list[EvidenceItem] = list(items or [])

    def add(self, item: EvidenceItem) -> None:
        if any(existing.id == item.id for existing in self._items):
            raise ValueError(f"Evidência duplicada: {item.id}")
        self._items.append(item)

    def upsert(self, item: EvidenceItem) -> None:
        self._items = [existing for existing in self._items if existing.id != item.id]
        self._items.append(item)

    def remove(self, evidence_id: str) -> None:
        self._items = [item for item in self._items if item.id != evidence_id]

    def all(self) -> list[EvidenceItem]:
        return list(self._items)

    def visible(self, phase: str, as_of: date | None = None) -> list[EvidenceItem]:
        phase = phase.upper().strip()
        if phase not in _PHASE_INDEX:
            raise ValueError(f"Fase DMAIC inválida: {phase}")
        threshold = _PHASE_INDEX[phase]
        cutoff = (as_of or evidence_today()).isoformat()
        return [
            item for item in self._items
            if _PHASE_INDEX[item.available_from_phase] <= threshold
            and (item.available_on is None or item.available_on <= cutoff)
        ]

    def hidden(self, phase: str, as_of: date | None = None) -> list[EvidenceItem]:
        visible_ids = {item.id for item in self.visible(phase, as_of)}
        return [item for item in self._items if item.id not in visible_ids]

    def as_validator_payload(self, phase: str, as_of: date | None = None) -> list[dict]:
        return [
            {
                "id": item.id,
                "text": item.text,
                "classification": item.classification,
                "source": item.source,
            }
            for item in self.visible(phase, as_of)
        ]

    def pending(self, phase: str, as_of: date | None = None) -> list[EvidenceItem]:
        return [
            item for item in self.visible(phase, as_of)
            if item.classification.upper().strip() == "A CONFIRMAR"
        ]
