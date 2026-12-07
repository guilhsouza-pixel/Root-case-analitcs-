import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from core.database import Database
from core.dmaic_state import ProjectState
from core.evidence_registry import EvidenceItem, EvidenceRegistry

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):
    database = Database(tmp_path / "coordinator.sqlite")
    monkeypatch.setattr("core.database.Database", lambda _: database)
    return database


def _assert_no_exceptions(app):
    assert len(app.exception) == 0, [item.message for item in app.exception]


def test_coordinator_page_loads_and_blocks_empty_project():
    app = AppTest.from_file(APP_PATH, default_timeout=20).run()
    _assert_no_exceptions(app)

    # A navegação lateral deve conter a nova página.
    labels = [item.options for item in app.sidebar.radio]
    assert any("Coordenador DMAIC" in options for options in labels)

    nav = app.sidebar.radio[0]
    nav.set_value("Coordenador DMAIC")
    app.run()
    _assert_no_exceptions(app)

    assert any("Coordenador DMAIC" in item.value for item in app.header)

    # Projeto vazio deve ser bloqueado pelo gate, não quebrar a interface.
    evaluate_buttons = [button for button in app.button if button.label == "Avaliar gate"]
    assert evaluate_buttons, "Botão Avaliar gate não encontrado."
    evaluate_buttons[0].click()
    app.run()
    _assert_no_exceptions(app)

    assert any("Gate: Bloqueado" in item.value for item in app.subheader)


def test_coordinator_define_form_can_be_saved():
    app = AppTest.from_file(APP_PATH, default_timeout=20).run()
    app.sidebar.radio[0].set_value("Coordenador DMAIC")
    app.run()
    _assert_no_exceptions(app)

    # Preenche o mínimo do Define pela interface.
    areas = {item.label: item for item in app.text_area}
    inputs = {item.label: item for item in app.text_input}

    areas["Problema / oportunidade"].set_value("Investigar oportunidade logística no fluxo de um fornecedor.")
    areas["Escopo"].set_value("Fornecedor até planta.")
    inputs["Indicador primário (Y)"].set_value("Custo/eficiência logística do fluxo")
    inputs["Equipe / papéis principais"].set_value("líder, sponsor")

    save_buttons = [button for button in app.button if button.label == "Salvar dados da fase"]
    assert save_buttons, "Botão de salvar fase não encontrado."
    save_buttons[0].click()
    app.run()
    _assert_no_exceptions(app)

    # Após salvar, o gate deve poder ser avaliado sem bloqueios estruturais do Define.
    evaluate_buttons = [button for button in app.button if button.label == "Avaliar gate"]
    evaluate_buttons[0].click()
    app.run()
    _assert_no_exceptions(app)

    assert any(
        "Gate: Pronto" in item.value or "Gate: Pronto com pendências" in item.value
        for item in app.subheader
    )

    # Alterar um campo obrigatório invalida o parecer anterior até nova avaliação.
    next(item for item in app.text_input if item.label == "Equipe / papéis principais").set_value("A confirmar")
    next(button for button in app.button if button.label == "Salvar dados da fase").click().run()
    _assert_no_exceptions(app)
    assert not any(item.value.startswith("Gate:") for item in app.subheader)

    next(button for button in app.button if button.label == "Avaliar gate").click().run()
    _assert_no_exceptions(app)
    assert any(item.value == "Gate: Bloqueado" for item in app.subheader)


def test_megatech_ui_keeps_measure_evidence_hidden_in_define():
    app = AppTest.from_file(APP_PATH, default_timeout=20).run()
    _assert_no_exceptions(app)

    app.sidebar.text_input[0].set_value("Megatech UI Validation")
    app.sidebar.radio[0].set_value("Coordenador DMAIC")
    app.run()
    _assert_no_exceptions(app)

    areas = {item.label: item for item in app.text_area}
    inputs = {item.label: item for item in app.text_input}

    areas["Problema / oportunidade"].set_value(
        "Investigar oportunidade de melhorar a eficiência logística no fluxo Megatech–Anchieta."
    )
    areas["Escopo"].set_value("Acondicionamento e fluxo entre fornecedor e Anchieta.")
    inputs["Indicador primário (Y)"].set_value("eficiência/custo logístico do fluxo")
    inputs["Equipe / papéis principais"].set_value(
        "líder, sponsor, fornecedor, transporte, qualidade"
    )

    [b for b in app.button if b.label == "Salvar dados da fase"][0].click()
    app.run()
    _assert_no_exceptions(app)

    # Evidência disponível já em Define.
    inputs = {item.label: item for item in app.text_input}
    areas = {item.label: item for item in app.text_area}
    selects = {item.label: item for item in app.selectbox}

    inputs["ID da evidência"].set_value("D1")
    areas["Descrição da evidência"].set_value(
        "Fornecedor de alto volume e localizado a longa distância da planta."
    )
    selects["Classificação"].set_value("FATO")
    selects["Liberar a partir da fase"].set_value("DEFINE")
    [b for b in app.button if b.label == "Adicionar / atualizar evidência"][0].click()
    app.run()
    _assert_no_exceptions(app)

    next(button for button in app.button if button.label == "Avaliar gate").click().run()
    _assert_no_exceptions(app)
    assert {item.label: str(item.value) for item in app.metric}["Evidências futuras bloqueadas"] == "0"

    # Evidência conhecida hoje, mas que só poderia aparecer a partir de Measure.
    inputs = {item.label: item for item in app.text_input}
    areas = {item.label: item for item in app.text_area}
    selects = {item.label: item for item in app.selectbox}

    inputs["ID da evidência"].set_value("M1")
    areas["Descrição da evidência"].set_value("Quantidade/capacidade medida na fase Measure.")
    inputs["Fonte / referência"].set_value("Fonte sintética de Medir")
    selects["Classificação"].set_value("CÁLCULO")
    selects["Liberar a partir da fase"].set_value("MEASURE")
    [b for b in app.button if b.label == "Adicionar / atualizar evidência"][0].click()
    app.run()
    _assert_no_exceptions(app)

    assert {item.label: item.value for item in app.text_input}["ID da evidência"] == ""
    assert {item.label: item.value for item in app.text_input}["Fonte / referência"] == ""
    assert {item.label: item.value for item in app.text_area}["Descrição da evidência"] == ""
    assert not any(item.value.startswith("Gate:") for item in app.subheader)

    [b for b in app.button if b.label == "Avaliar gate"][0].click()
    app.run()
    _assert_no_exceptions(app)

    assert any("Gate: Pronto" in item.value for item in app.subheader)

    metrics = {item.label: str(item.value) for item in app.metric}
    assert metrics["Evidências liberadas"] == "1"
    assert metrics["Evidências futuras bloqueadas"] == "1"
    assert metrics["Pendências visíveis"] == "0"

    evidence_table = app.dataframe[0].value
    assert evidence_table["ID"].tolist() == ["D1"]


def test_original_dmaic_page_keeps_saved_checklist_items_editable(isolated_database):
    project = "Projeto legado"
    isolated_database.execute(
        "INSERT INTO dmaic(project, phase, item, content, completed) VALUES(?,?,?,?,?)",
        (project, "DEFINE", "Problema", "Registro original", 1),
    )
    app = AppTest.from_file(APP_PATH, default_timeout=20).run()
    app.sidebar.text_input[0].set_value(project)
    app.sidebar.radio[0].set_value("DMAIC")
    app.run()
    _assert_no_exceptions(app)

    previous_item = next((item for item in app.text_area if item.label == "Problema"), None)
    assert previous_item is not None
    assert previous_item.value == "Registro original"
    assert next(item for item in app.checkbox if item.label == "Concluir: Problema").value

    previous_item.set_value("Registro atualizado")
    next(button for button in app.button if button.label == "Salvar DEFINE").click().run()
    _assert_no_exceptions(app)
    saved = isolated_database.dataframe("dmaic", project).set_index("item")
    assert saved.loc["Problema", "content"] == "Registro atualizado"
    assert saved.loc["Problema", "completed"] == 1


def test_ui_saves_decision_links_and_offers_only_released_evidence(isolated_database):
    project = "Vínculo de evidência"
    state = ProjectState(project)
    state.update_payload({
        "problem_statement": "Investigar desvio", "scope": "Posto de conferência",
        "primary_indicator": "Ocorrências", "team_roles": ["Operação"],
    })
    isolated_database.save_project_state(state)
    isolated_database.save_evidence_registry(project, EvidenceRegistry([
        EvidenceItem("D1", "Registro disponível", "FATO", source="Registro v1"),
        EvidenceItem("D2", "Pendência", "A CONFIRMAR"),
        EvidenceItem("M1", "Registro futuro", "FATO", "MEASURE"),
    ]))

    app = AppTest.from_file(APP_PATH, default_timeout=20).run()
    app.sidebar.text_input[0].set_value(project)
    app.sidebar.radio[0].set_value("Coordenador DMAIC")
    app.run()
    _assert_no_exceptions(app)

    decision = next(item for item in app.multiselect if item.label == "Evidências que sustentam a decisão")
    assert decision.options == ["D1"]
    decision.set_value(["D1"])
    next(button for button in app.button if button.label == "Salvar dados da fase").click().run()
    next(button for button in app.button if button.label == "Avaliar gate").click().run()
    _assert_no_exceptions(app)
    assert isolated_database.load_project_state(project).payload()["decision_evidence_ids"] == ["D1"]
    details = json.loads(isolated_database.dataframe("dmaic_history", project).iloc[0].details)
    assert details["decision_evidence_ids"] == ["D1"]
    assert details["visible_evidence"][0]["source"] == "Registro v1"
    assert details["pending_evidence_ids"] == ["D2"]
    assert details["hidden_evidence_count"] == 1
