"""Independent Decimal oracle for TC009. No imports from the application."""
import csv
import json
from decimal import Decimal as D
from pathlib import Path

with Path(__file__).with_name("observacoes.csv").open() as f:
    rows = list(csv.DictReader(f))


def column(name):
    return [D(row[name]) for row in rows]


def summary(values, center, bounds, start=1):
    return dict(center=float(center), bounds=[[float(l), float(u)] for l, u in bounds],
                signals=[i for i, (v, (l, u)) in enumerate(zip(values, bounds), start)
                         if not l <= v <= u])


key = {}
for name in ("tempo_parada", "tempo_com_pico"):
    xs = column(name)
    ranges = [abs(a - b) for a, b in zip(xs[1:], xs)]
    mean = sum(xs) / len(xs)
    mr = sum(ranges) / len(ranges)
    span = mr * D(375) / 141
    key[name] = [summary(xs, mean, [(mean - span, mean + span)] * len(xs)),
                 summary(ranges, mr, [(0, mr * D("3.267"))] * len(ranges), 2)]
sizes = column("inspecionadas")
for name in ("nao_conformes", "nao_conformes_com_pico"):
    counts = column(name)
    ratio = sum(counts) / sum(sizes)
    spans = [(9 * ratio * (1 - ratio) / n).sqrt() for n in sizes]
    key[name] = summary([c/n for c, n in zip(counts, sizes)], ratio,
                        [(max(0, ratio - s), min(1, ratio + s)) for s in spans])
print(json.dumps(key, indent=2))
