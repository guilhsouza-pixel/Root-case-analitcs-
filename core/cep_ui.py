"""CEP panel within the existing Capabilidade page."""
import hashlib

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.cep import assessed_capability, imr, p_chart, recommend
from core.schema import CANONICAL_FIELDS

PROFILES = {
    "Escolha o plano de amostragem": {},
    "Medida individual": dict(kind="continuous", subgroup=1),
    "Medidas em subgrupos constantes": dict(kind="continuous", constant=True),
    "Proporção de unidades não conformes com amostra fixa": dict(kind="units", constant=True),
    "Unidades não conformes com amostra variável": dict(kind="units", constant=False),
    "Contagem de unidades não conformes com amostra fixa": dict(kind="units", constant=True, counts=True),
    "Defeitos com oportunidade constante": dict(kind="defects", constant=True),
    "Defeitos com oportunidade variável": dict(kind="defects", constant=False),
}


def profile(previous=None, *, form=False):
    previous = previous or {}
    labels = list(PROFILES)
    selected = next((name for name, settings in PROFILES.items()
                     if settings and all(previous.get(k) == v for k, v in settings.items())
                     and bool(previous.get("counts")) == bool(settings.get("counts"))), labels[0])
    label = st.selectbox("Amostragem para CEP", labels, index=labels.index(selected))
    context = PROFILES[label].copy()
    grouped = context.get("kind") == "continuous" and context.get("constant")
    if form or grouped:
        size = st.number_input("Tamanho do subgrupo constante (apenas medidas agrupadas)",
                               min_value=2, value=max(2, previous.get("subgroup", 2)))
        if grouped:
            context["subgroup"] = size
    return context


def display_chart(chart):
    points = list(range(chart.start, chart.start + len(chart.values)))
    flags = set(chart.signals)
    fig = go.Figure()
    fig.add_scatter(x=points, y=chart.values, name=chart.name, mode="lines+markers",
                    line_color="#0B5CAB", marker=dict(
                        symbol=["x" if i in flags else "circle" for i in points],
                        size=[11 if i in flags else 6 for i in points],
                        color=["#B42318" if i in flags else "#0B5CAB" for i in points]))
    for name, values in [("LSC", chart.upper), ("LIC", chart.lower)]:
        fig.add_scatter(x=points, y=values, name=name, mode="lines",
                        line=dict(color="#B42318", dash="dash"))
    fig.add_hline(y=chart.center, line_color="#13765B")
    fig.update_layout(title=f"Carta {chart.name} · LC {chart.center:.5g}",
                      xaxis_title="Ponto na sequência", legend_orientation="h", height=340)
    if chart.name == "p":
        fig.update_yaxes(tickformat=".1%")
    st.plotly_chart(fig, use_container_width=True)
    if chart.warning:
        st.warning(chart.warning)
    if flags:
        st.warning(f"{chart.name} fora dos limites nos pontos {', '.join(map(str, chart.signals))}.")
    else:
        st.caption(f"{chart.name} sem pontos fora dos limites. Isso não comprova estabilidade.")
    with st.expander(f"Valores e limites da carta {chart.name}"):
        st.dataframe(pd.DataFrame({"Ponto": points, "Valor": chart.values, "LIC": chart.lower,
                                   "LC": chart.center, "LSC": chart.upper,
                                   "Fora dos limites": [i in flags for i in points]}),
                     hide_index=True, use_container_width=True)


def render_cep(df, numeric, metric, project):
    st.subheader("Controle estatístico de processo")
    st.caption("Triagem de fase I com os registros filtrados. Os limites de controle são estimados "
               "pelos dados. As especificações vêm do requisito externo.")
    context = profile()
    if not context:
        return
    choice = recommend(**context)
    st.write(f"**{choice.chart}** — {choice.reason}")
    if not choice.available:
        st.info("Somente recomendação. Esta carta ainda não tem cálculo homologado.")
        return
    if "data" in df and df["data"].notna().any():
        if df["data"].isna().any():
            st.warning("Há datas ausentes. Revise a sequência de coleta.")
            return
        df = df.sort_values("data", kind="stable")
        st.caption("Ordem crescente por data. Empates mantêm a ordem do arquivo.")
    else:
        st.caption("Sem data válida. A sequência segue a ordem do arquivo.")
    if choice.chart == "p":
        if len(numeric) < 2:
            st.warning("Mapeie contagens de unidades não conformes e inspecionadas.")
            return
        def choose(label, default, options):
            return st.selectbox(label, options, index=options.index(default) if default in options else 0,
                                format_func=lambda x: CANONICAL_FIELDS.get(x, x))
        metric = choose("Unidades não conformes", "nao_conformes", numeric)
        base = choose("Total inspecionado", "inspecionadas", [v for v in numeric if v != metric])
        if context["constant"] and df[base].nunique() > 1:
            st.warning("O denominador varia. Escolha a amostragem variável.")
            return
        st.caption("Use um lote por linha. Conte cada unidade no máximo uma vez.")
    else:
        st.caption(f"Uma medição de {CANONICAL_FIELDS.get(metric, metric)} por linha.")
    columns = [metric, base] if choice.chart == "p" else [metric]
    if choice.chart == "I-MR" and metric in {"nao_conformes", "inspecionadas"}:
        st.warning("Contagens de unidades pedem uma carta de atributos. Revise a variável.")
        return
    digest = hashlib.sha256(pd.util.hash_pandas_object(df, index=True).values.tobytes()).hexdigest()
    key = f"{project}-{columns}-{digest}"
    if not st.checkbox("Confirmei a ordem de coleta e a comparabilidade das amostras", key="order-"+key):
        return
    try:
        if choice.chart == "p":
            display_chart(p_chart(df[metric], df[base]))
            return
        charts = imr(df[metric])
    except ValueError as exc:
        st.warning(str(exc))
        return
    for col, chart in zip(st.columns(2), charts):
        with col:
            display_chart(chart)
    st.subheader("Cp e Cpk")
    if any(c.signals for c in charts):
        st.warning("Cp/Cpk bloqueados. Investigue os sinais em I e MR.")
        return
    st.caption("Estimativa com σ intraprocesso pela amplitude móvel. Revise independência, "
               "distribuição, estabilidade e representatividade do período.")
    stable = st.checkbox("Validei a estabilidade e a adequação do modelo normal", key="stable-"+key)
    source = st.text_input("Fonte dos limites de especificação", key="source-"+key)
    left, right = st.columns(2)
    lsl = left.number_input("Limite inferior de especificação", value=None, key="lsl-"+key)
    usl = right.number_input("Limite superior de especificação", value=None, key="usl-"+key)
    if not stable or lsl is None or usl is None:
        st.info("Confirme a estabilidade e informe a fonte, o LIE e o LSE para calcular os índices.")
        return
    try:
        cp, cpk = assessed_capability(df[metric], lsl, usl, source=source, stable=stable)
    except ValueError as exc:
        st.warning(str(exc))
        return
    left.metric("Cp", f"{cp:.3f}")
    right.metric("Cpk", f"{cpk:.3f}")
