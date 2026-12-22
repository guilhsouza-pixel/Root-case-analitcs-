import json
from pathlib import Path

import pandas as pd
import pytest

from core.cep import Chart, assessed_capability, imr, p_chart, recommend
from core.tool_router import select_tools

DATA = Path(__file__).parents[1] / "docs/homologation/tc009"
DF = pd.read_csv(DATA / "observacoes.csv")
KEY = json.loads((DATA / "chave.json").read_text())


def check(chart, reference):
    assert chart.center == pytest.approx(reference["center"], abs=1e-12)
    lo, hi = zip(*reference["bounds"])
    assert chart.lower == pytest.approx(lo, abs=1e-12)
    assert chart.upper == pytest.approx(hi, abs=1e-12)
    assert chart.signals == reference["signals"]


@pytest.mark.parametrize("column", ["tempo_parada", "tempo_com_pico"])
def test_tc009_individuals_and_range(column):
    i, mr = imr(DF[column])
    check(i, KEY[column][0])
    check(mr, KEY[column][1])
    assert mr.start == 2
    assert mr.values == tuple(DF[column].diff().abs().dropna())


@pytest.mark.parametrize("column", ["nao_conformes", "nao_conformes_com_pico"])
def test_tc009_p(column):
    chart = p_chart(DF[column], DF.inspecionadas)
    check(chart, KEY[column])
    assert chart.values == tuple(DF[column] / DF.inspecionadas)
    assert chart.center != pytest.approx(sum(chart.values) / len(chart.values))


def test_limits_are_inclusive_and_clipped():
    assert Chart("I", (0, 2), 1, (0, 0), (2, 2)).signals == []
    low = p_chart([0, 1] * 10, [4] * 20)
    high = p_chart([3, 4] * 10, [4] * 20)
    assert min(low.lower) == 0 and max(high.upper) == 1
    assert low.warning and high.warning


@pytest.mark.parametrize("series", [
    [], [1, 2] * 9, [5] * 20, [1, 2] * 10 + [None], [1, 2] * 10 + [float("nan")],
    [float("inf")] * 20, [True] * 20, ["2"] * 20,
])
def test_bad_individuals(series):
    with pytest.raises(ValueError):
        imr(series)


@pytest.mark.parametrize("count, size", [
    (3, 2), (0, 0), (-1, 1), (0, -1), (1.5, 3), (1, 2.4),
    (None, 3), (False, 3), (1, float("nan")), (1, float("inf")),
])
def test_bad_p_pair(count, size):
    with pytest.raises(ValueError):
        p_chart([1, 2] * 10 + [count], [10] * 20 + [size])


@pytest.mark.parametrize("d,n", [
    ([0]*20, [5]*20), ([5]*20, [5]*20), ([1,2]*10, [10,20]*10),
    ([1,2]*10, [10]*21), ([1,2]*9, [10]*18),
])
def test_bad_p_series(d, n):
    with pytest.raises(ValueError):
        p_chart(d, n)


@pytest.mark.parametrize("context, name", [
    (dict(kind="continuous", subgroup=1), "I-MR"),
    (dict(kind="continuous", subgroup=2, constant=True), "X̄-R"),
    (dict(kind="continuous", subgroup=10, constant=True), "X̄-R"),
    (dict(kind="continuous", subgroup=11, constant=True), "X̄-S"),
    (dict(kind="units", constant=False, counts=True), "p"),
    (dict(kind="units", constant=True), "p"),
    (dict(kind="units", constant=True, counts=True), "np"),
    (dict(kind="defects", constant=True), "c"),
    (dict(kind="defects", constant=False), "u"),
])
def test_router_only_when_requested(context, name):
    choice = recommend(**context)
    assert choice.chart == name
    assert choice.available == (name in ("I-MR", "p"))
    payload = {"cep_context": context}
    assert [t.tool for t in select_tools("CONTROL", payload)] == ["control_plan"]
    payload["control_chart_claimed"] = True
    assert not select_tools("ANALYZE", payload)
    decision, plan = select_tools("CONTROL", payload)
    assert decision.tool == "control_chart" and decision.reason.startswith(name + " —")
    assert ("pendente" in decision.reason) != choice.available
    assert plan.tool == "control_plan"


@pytest.mark.parametrize("context", [
    dict(kind="continuous", subgroup=0), dict(kind="continuous", subgroup=2.5),
    dict(kind="continuous", subgroup=4, constant=False), dict(kind="units"),
    dict(kind="defects"), dict(kind="unknown", constant=True),
])
def test_missing_sampling_plan(context):
    with pytest.raises(ValueError):
        recommend(**context)


def test_assessed_capability():
    cp, cpk = assessed_capability(DF.tempo_parada, 20, 42, source="Ficha fictícia", stable=True)
    sigma = (37/24)/1.128
    assert cp == pytest.approx(22/(6*sigma))
    assert cpk == pytest.approx(10.04/(3*sigma))


@pytest.mark.parametrize("series,low,high,source,stable", [
    (DF.tempo_parada, 20, 40, "pendente", True),
    (DF.tempo_parada, 20, 40, "", True),
    (DF.tempo_parada, 20, 40, "Ficha", False),
    (DF.tempo_com_pico, 20, 40, "Ficha", True),
    (DF.tempo_parada, 40, 20, "Ficha", True),
    (DF.tempo_parada, 20, float("inf"), "Ficha", True),
    (DF.tempo_parada, None, 40, "Ficha", True),
])
def test_block_capability(series, low, high, source, stable):
    with pytest.raises(ValueError):
        assessed_capability(series, low, high, source=source, stable=stable)


def test_gate_rejects_checked_but_unstable_process():
    from core.dmaic_validator import validate_statistical_governance
    problems = validate_statistical_governance(dict(
        capability_claimed=True, process_stability_checked=True, process_stable=False,
        specification_limits_source="Ficha"))
    assert [issue.code for issue in problems] == ["CAPABILITY_WITHOUT_STABILITY"]


def test_range_signal_alone_blocks_capability():
    # The jump at point 11 is large relative to other moving ranges.
    data = [30, 31, 30, 31, 30, 31, 30, 31, 30, 28, 33, 31, 30, 31, 30, 31, 30, 31, 30, 31]
    i, mr = imr(data)
    assert not i.signals and mr.signals == [11]
    with pytest.raises(ValueError, match="estabilidade"):
        assessed_capability(data, 20, 40, source="Ficha", stable=True)
