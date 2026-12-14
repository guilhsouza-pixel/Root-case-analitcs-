from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest

from core.importer import ImportErrorDetail, detect_kind, list_sheets, load_uploaded
from core.schema import suggest_mapping


class Uploaded:
    def __init__(self, name: str, raw: bytes):
        self.name = name
        self._raw = raw

    def getvalue(self):
        return self._raw


def make_xlsx() -> bytes:
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        pd.DataFrame({"Fornecedor": ["A", "B"], "Custo": [10, 20]}).to_excel(
            writer, sheet_name="Dados", index=False
        )
        pd.DataFrame({"Outro": [1]}).to_excel(writer, sheet_name="Resumo", index=False)
    return buffer.getvalue()


def test_xlsx_normal_and_sheets():
    uploaded = Uploaded("base.xlsx", make_xlsx())
    assert detect_kind(uploaded) == "xlsx"
    assert list_sheets(uploaded) == ["Dados", "Resumo"]
    frame = load_uploaded(uploaded, "Dados")
    assert frame.shape == (2, 2)
    assert frame["Custo"].sum() == 30


def test_xlsx_renamed_as_xls_is_detected_by_content():
    uploaded = Uploaded("exportacao.xls", make_xlsx())
    assert detect_kind(uploaded) == "xlsx"
    frame = load_uploaded(uploaded, "Dados")
    assert list(frame["Fornecedor"]) == ["A", "B"]


def test_cp1252_csv_import():
    raw = "Fornecedor;Descrição;Custo\nMegatech;Peça coluna;1234,50\n".encode("cp1252")
    uploaded = Uploaded("base.csv", raw)
    frame = load_uploaded(uploaded)
    assert frame.iloc[0]["Fornecedor"] == "Megatech"
    assert "Descrição" in frame.columns


def test_html_export_disguised_as_xls():
    raw = b"""<html><body><table>
    <tr><th>Fornecedor</th><th>QTD</th></tr>
    <tr><td>Megatech</td><td>28</td></tr>
    </table></body></html>"""
    uploaded = Uploaded("relatorio.xls", raw)
    assert detect_kind(uploaded) == "html"
    frame = load_uploaded(uploaded, "Tabela 1")
    assert frame.iloc[0]["Fornecedor"] == "Megatech"
    assert int(frame.iloc[0]["QTD"]) == 28


def test_duplicate_column_names_are_made_unique():
    raw = b"A;A\n1;2\n"
    uploaded = Uploaded("duplicadas.csv", raw)
    frame = load_uploaded(uploaded)
    assert len(set(frame.columns)) == len(frame.columns)


SPREADSHEETML = """<?xml version="1.0"?>
<?mso-application progid="Excel.Sheet"?>
<ss:Workbook xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet"
             xmlns="urn:schemas-microsoft-com:office:spreadsheet">
  <Worksheet ss:Name="Dados"><Table>
    <Row>
      <Cell><Data ss:Type="String"> Fornecedor </Data></Cell>
      <Cell ss:Index="3" ss:MergeAcross="1"><Data ss:Type="String">Quantidade</Data></Cell>
      <Cell><Data ss:Type="String">Quantidade</Data></Cell>
    </Row>
    <Row>
      <Cell><Data ss:Type="String">Fictício A</Data></Cell>
      <Cell ss:Index="3"><Data ss:Type="Number">28</Data></Cell>
      <Cell ss:Index="5"><Data ss:Type="Number">2.5</Data></Cell>
    </Row>
    <Row ss:Index="4">
      <Cell><Data ss:Type="String">Fictício B</Data></Cell>
      <Cell ss:Index="3"><Data ss:Type="Number">4</Data></Cell>
    </Row>
  </Table></Worksheet>
  <Worksheet ss:Name="Resumo"><Table>
    <Row><Cell><Data ss:Type="String">Conferido</Data></Cell>
         <Cell><Data ss:Type="String">Data</Data></Cell></Row>
    <Row><Cell><Data ss:Type="Boolean">1</Data></Cell>
         <Cell><Data ss:Type="DateTime">2026-01-15T00:00:00.000</Data></Cell></Row>
  </Table></Worksheet>
  <Worksheet ss:Name="Sem dados"><Table/></Worksheet>
</ss:Workbook>"""


def test_genuine_binary_xls():
    file = Path(__file__).parent / "fixtures" / "importacao_ficticia_biff8.xls"
    uploaded = Uploaded(file.name, file.read_bytes())
    assert detect_kind(uploaded) == "xls"
    assert list_sheets(uploaded) == ["Dados", "Resumo"]
    assert load_uploaded(uploaded, "Dados").to_dict("records") == [
        {"Fornecedor": "Fictício A", "Quantidade": 28}
    ]
    assert load_uploaded(uploaded, "Resumo").iloc[0]["Total"] == 28


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16"])
def test_genuine_spreadsheetml_xls_preserves_types_indexes_and_sheets(encoding):
    uploaded = Uploaded("exportacao.xls", SPREADSHEETML.encode(encoding))
    assert detect_kind(uploaded) == "spreadsheetml"
    assert list_sheets(uploaded) == ["Dados", "Resumo", "Sem dados"]
    frame = load_uploaded(uploaded, "Dados")
    assert frame.columns.tolist() == [
        "Fornecedor", "coluna_2", "Quantidade", "coluna_4", "Quantidade_2"
    ]
    assert frame.loc[0, "Fornecedor"] == "Fictício A"
    assert frame.loc[0, "Quantidade"] == 28
    assert frame.loc[0, "Quantidade_2"] == 2.5
    assert frame.iloc[1].isna().all()
    assert frame.loc[2, "Quantidade"] == 4
    summary = load_uploaded(uploaded, 1)
    assert bool(summary.loc[0, "Conferido"])
    assert summary.loc[0, "Data"] == pd.Timestamp("2026-01-15")
    assert suggest_mapping(frame.columns.tolist())["quantidade"] == "Quantidade"


@pytest.mark.parametrize(("name", "message"), [
    ("Inexistente", "A aba selecionada não existe"),
    ("Sem dados", "não contém linhas de dados"),
])
def test_spreadsheetml_sheet_errors(name, message):
    with pytest.raises(ImportErrorDetail, match=message):
        load_uploaded(Uploaded("exportacao.xls", SPREADSHEETML.encode()), name)


def test_generic_html_with_xml_header_still_uses_html_reader():
    raw = b"<?xml version='1.0'?><html><table><tr><th>A</th></tr><tr><td>7</td></tr></table></html>"
    uploaded = Uploaded("exportacao.xls", raw)
    assert detect_kind(uploaded) == "html"
    assert load_uploaded(uploaded).iloc[0]["A"] == 7


@pytest.mark.parametrize(("uploaded", "message"), [
    (Uploaded("vazio.xls", b""), "O arquivo está vazio"),
    (Uploaded("inválido.xlsx", b"PK\x03\x04foo"), "formato detectado: xlsx"),
])
def test_import_keeps_actionable_error_messages(uploaded, message):
    with pytest.raises(ImportErrorDetail, match=message):
        load_uploaded(uploaded)


def test_normalized_headers_do_not_collide_with_preexisting_suffix():
    raw = b"<table><tr><th>A</th><th>A</th><th>A_2</th></tr><tr><td>1</td><td>2</td><td>3</td></tr></table>"
    assert load_uploaded(Uploaded("exportacao.xls", raw)).columns.is_unique


@pytest.mark.parametrize("kind", ["spreadsheetml", "xlsx_disfarçado", "html_disfarçado"])
def test_real_upload_mapping_and_coordinator_entry_point(kind, tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest

    from core.database import Database

    database = Database(tmp_path / "upload.sqlite")
    monkeypatch.setattr("core.database.Database", lambda _: database)
    if kind == "spreadsheetml":
        raw = SPREADSHEETML.encode("utf-8")
    elif kind == "xlsx_disfarçado":
        raw = make_xlsx()
    else:
        raw = b"<table><tr><th>Fornecedor</th></tr><tr><td>Ficticio A</td></tr></table>"

    app = AppTest.from_file(Path(__file__).parents[1] / "app.py", default_timeout=20).run()
    uploader = app.get("file_uploader")[0]
    if hasattr(uploader, "upload"):
        uploader.upload("exportacao.xls", raw).run()
    else:
        monkeypatch.setattr("streamlit.file_uploader", lambda *args, **kwargs: Uploaded("exportacao.xls", raw))
        app.run()
    assert not app.exception
    assert not app.error
    assert any("Arquivo lido" in item.value for item in app.success)
    next(button for button in app.button if button.label == "Aplicar e analisar").click().run()
    assert not app.exception
    output = app.session_state["data"]
    assert "fornecedor" in output.columns
    if kind == "spreadsheetml":
        assert output["quantidade"].sum() == 32
    app.sidebar.radio[0].set_value("Coordenador DMAIC").run()
    next(button for button in app.button if button.label == "Avaliar gate").click().run()
    assert not app.exception
    assert any(heading.value == "Gate: Bloqueado" for heading in app.subheader)
    assert app.session_state["data"].equals(output)
