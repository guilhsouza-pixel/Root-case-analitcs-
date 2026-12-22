"""Phase I screening of ordered, comparable samples. No automatic stability claim."""
from dataclasses import dataclass
from math import isfinite, sqrt
from numbers import Integral, Real
from statistics import mean

import pandas as pd

from core.analytics import capability
from core.dmaic_validator import validate_statistical_governance

MIN_POINTS = 20
D2, D4 = 1.128, 3.267  # consecutive pairs only


@dataclass(frozen=True)
class Selection:
    chart: str
    reason: str

    @property
    def available(self):
        return self.chart in ("I-MR", "p")


def recommend(kind, *, subgroup=None, constant=None, counts=False):
    if kind == "continuous":
        if isinstance(subgroup, bool) or not isinstance(subgroup, Integral) or subgroup < 1:
            raise ValueError("Informe o tamanho inteiro de cada subgrupo racional.")
        if subgroup == 1:
            return Selection("I-MR", "Uma medida contínua por período, em ordem temporal.")
        if constant is not True:
            raise ValueError("Subgrupos variáveis exigem revisão do plano de amostragem.")
        if subgroup <= 10:
            return Selection("X̄-R", "Subgrupos constantes de 2 a 10 observações.")
        return Selection("X̄-S", "Subgrupos constantes acima de 10 observações.")
    if not isinstance(constant, bool):
        raise ValueError("Confirme se o tamanho ou a oportunidade é constante.")
    if kind == "units":
        if counts and constant:
            return Selection("np", "Contagem de unidades não conformes com n constante.")
        return Selection("p", "Proporção de unidades não conformes com n conhecido por período.")
    if kind == "defects":
        if constant:
            return Selection("c", "Contagem de defeitos em oportunidades equivalentes.")
        return Selection("u", "Defeitos por unidade de exposição variável.")
    raise ValueError("Diferencie medidas, unidades não conformes e defeitos.")


@dataclass(frozen=True)
class Chart:
    name: str
    values: tuple
    center: float
    lower: tuple
    upper: tuple
    start: int = 1
    warning: str = ""

    def __post_init__(self):
        if not all(isfinite(v) for v in (self.center, *self.values, *self.lower, *self.upper)):
            raise ValueError("Valores fora da faixa numérica. Revise a escala.")
        if any(lo >= hi for lo, hi in zip(self.lower, self.upper)):
            raise ValueError("Limites indistinguíveis. Revise escala e variação.")

    @property
    def signals(self):
        return [i for i, (x, lo, hi) in enumerate(
            zip(self.values, self.lower, self.upper), self.start) if x < lo or x > hi]


def _values(series, counts=False):
    values = tuple(series)
    if len(values) < MIN_POINTS:
        raise ValueError(f"Use pelo menos {MIN_POINTS} períodos nesta triagem.")
    for i, v in enumerate(values, 1):
        if isinstance(v, bool) or not isinstance(v, Real) or not isfinite(v):
            raise ValueError(f"Valor ausente ou não numérico no ponto {i}.")
        if counts and (v < 0 or v > 2**53 - 1 or int(v) != v):
            raise ValueError(f"Contagem inválida no ponto {i}. Use inteiros não negativos.")
    return tuple(map(int if counts else float, values))


def imr(series):
    x = _values(series)
    ranges = tuple(abs(a - b) for a, b in zip(x, x[1:]))
    center, mr = mean(x), mean(ranges)
    if not 0 < mr < float("inf"):
        raise ValueError("Amplitude móvel média nula ou inválida. Revise a medição.")
    delta = 3 * mr / D2
    return (Chart("I", x, center, (center-delta,) * len(x), (center+delta,) * len(x)),
            Chart("MR", ranges, mr, (0.,) * len(ranges), (D4*mr,) * len(ranges), 2))


def p_chart(nonconforming, inspected):
    d, n = _values(nonconforming, True), _values(inspected, True)
    if len(d) != len(n):
        raise ValueError("Cada contagem exige seu próprio denominador.")
    if any(size <= 0 or count > size for count, size in zip(d, n)):
        raise ValueError("Exige-se 0 ≤ não conformes ≤ inspecionadas e denominador positivo.")
    p = sum(d) / sum(n)
    values = tuple(a/b for a, b in zip(d, n))
    if not 0 < p < 1 or len(set(values)) == 1:
        raise ValueError("Proporção sem variação. Revise a amostragem antes de estimar limites.")
    spans = [3 * sqrt(p * (1-p) / size) for size in n]
    warning = ""
    if min(n) * min(p, 1-p) < 5:
        warning = "Contagem esperada abaixo de 5. Revise a aproximação normal com método binomial."
    return Chart("p", values, p, tuple(max(0., p-s) for s in spans),
                 tuple(min(1., p+s) for s in spans), warning=warning)


def assessed_capability(series, lsl, usl, *, source, stable):
    individuals, moving = imr(series)
    if individuals.signals or moving.signals or stable is not True:
        raise ValueError("Confirme a estabilidade e investigue os sinais de I e MR antes de Cp/Cpk.")
    if any(isinstance(x, bool) or not isinstance(x, Real) or not isfinite(x)
           for x in (lsl, usl)) or lsl >= usl:
        raise ValueError("Informe dois limites de especificação finitos, com LIE menor que LSE.")
    findings = validate_statistical_governance({
        "capability_claimed": True, "process_stability_checked": True,
        "specification_limits_source": source if isinstance(source, str) else None,
    })
    if findings:
        raise ValueError(findings[0].message)
    indices = capability(pd.Series(individuals.values), lsl, usl, sigma=moving.center/D2)
    if any(v is None or not isfinite(v) for v in indices):
        raise ValueError("Índices fora da faixa numérica. Revise a escala.")
    return indices
