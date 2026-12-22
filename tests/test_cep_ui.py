from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from core.database import Database
from core.dmaic_state import ProjectState

ROOT = Path(__file__).parents[1]
DATA = ROOT / "docs/homologation/tc009/observacoes.csv"


@pytest.fixture
def app(tmp_path, monkeypatch):
    db = Database(tmp_path / "test.db")
    db.save_project_state(ProjectState("Projeto Lean Six Sigma", "CONTROL"))
    monkeypatch.setattr("core.database.Database", lambda _: db)
    return AppTest.from_file(ROOT / "app.py", default_timeout=20).run()


def field(items, name):
    return next(item for item in items if item.label == name)


def open_chart(app, df, profile):
    app.session_state["data"] = df
    app.sidebar.radio[0].set_value("Capabilidade").run()
    field(app.selectbox, "Amostragem para CEP").set_value(profile).run()
    app.checkbox[0].check().run()
    assert not app.exception


def test_imr_specs_not_inferred_and_reset_after_data_change(app):
    df = pd.read_csv(DATA)[["tempo_parada"]]
    open_chart(app, df, "Medida individual")
    assert all(v.value is None for v in app.number_input)
    assert len(app.get("plotly_chart")) == 4
    app.checkbox[1].check()
    app.number_input[0].set_value(20.0)
    app.number_input[1].set_value(42.0)
    field(app.text_input, "Fonte dos limites de especificação").set_value("Ficha").run()
    assert not app.exception and field(app.metric, "Cp").value == "2.683"
    app.session_state["data"] = df + 1
    app.run()
    assert not app.checkbox[0].value and "Cp" not in [m.label for m in app.metric]


def test_imr_alarm_blocks_cp(app):
    open_chart(app, pd.read_csv(DATA)[["tempo_com_pico"]], "Medida individual")
    assert any("17, 18" in w.value for w in app.warning)
    assert not app.number_input
    assert not any(m.label == "Cp" for m in app.metric)


def test_p_from_upload_to_chart(app):
    uploader = app.get("file_uploader")[0]
    if not hasattr(uploader, "upload"):
        pytest.skip("AppTest sem suporte ao upload")
    uploader.upload("tc009.csv", DATA.read_bytes()).run()
    field(app.button, "Aplicar e analisar").click().run()
    df = app.session_state["data"]
    assert {"nao_conformes", "inspecionadas"} <= set(df)
    open_chart(app, df, "Unidades não conformes com amostra variável")
    assert len(app.get("plotly_chart")) == 3
    assert any("p sem pontos" in c.value for c in app.caption)
    assert not app.number_input


def test_coordinator_uses_selected_context(app):
    app.sidebar.radio[0].set_value("Coordenador DMAIC").run()
    field(app.selectbox, "Amostragem para CEP").set_value("Medida individual")
    field(app.checkbox, "Usar CEP como evidência de estabilidade").check()
    field(app.button, "Salvar dados da fase").click().run()
    field(app.button, "Avaliar gate").click().run()
    assert not app.exception and any("I-MR" in t.value for t in app.markdown)


def test_variable_denominator_and_invalid_pair(app):
    df = pd.read_csv(DATA)[["nao_conformes", "inspecionadas"]]
    app.session_state["data"] = df
    app.sidebar.radio[0].set_value("Capabilidade").run()
    field(app.selectbox, "Amostragem para CEP").set_value(
        "Proporção de unidades não conformes com amostra fixa").run()
    assert any("denominador varia" in w.value for w in app.warning)
    df.loc[1, "inspecionadas"] = 0
    open_chart(app, df, "Unidades não conformes com amostra variável")
    assert any("denominador positivo" in w.value for w in app.warning)
    assert len(app.get("plotly_chart")) == 2
