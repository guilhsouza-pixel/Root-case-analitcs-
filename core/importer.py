from __future__ import annotations

from datetime import datetime
from io import BytesIO, StringIO
from collections.abc import Iterable
from typing import Any

import pandas as pd
from lxml import etree


OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
ZIP_MAGIC = b"PK\x03\x04"
SPREADSHEET = "{urn:schemas-microsoft-com:office:spreadsheet}"


class ImportErrorDetail(ValueError):
    """Erro de importação com mensagem adequada para exibição ao usuário."""


def _name(uploaded: Any) -> str:
    return str(getattr(uploaded, "name", "arquivo")).strip() or "arquivo"


def _bytes(uploaded: Any) -> bytes:
    if hasattr(uploaded, "getvalue"):
        raw = uploaded.getvalue()
    elif isinstance(uploaded, (bytes, bytearray)):
        raw = bytes(uploaded)
    else:
        raise ImportErrorDetail("O arquivo recebido não fornece conteúdo binário.")
    if not raw:
        raise ImportErrorDetail("O arquivo está vazio.")
    return raw


def detect_kind(uploaded: Any) -> str:
    """Detecta o formato pelo conteúdo; extensão é apenas fallback."""
    raw = _bytes(uploaded)
    head = raw[:4096].lstrip()
    lower = head.lower()

    if raw.startswith(OLE_MAGIC):
        return "xls"
    if raw.startswith(ZIP_MAGIC):
        return "xlsx"
    if head.startswith((b"<", b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff", b"\x00<")):
        try:
            _, root = next(etree.iterparse(
                BytesIO(raw), events=("start",), load_dtd=False, no_network=True,
                resolve_entities=False,
            ))
        except (etree.XMLSyntaxError, StopIteration):
            pass
        else:
            if root.tag == SPREADSHEET + "Workbook":
                return "spreadsheetml"
    if lower.startswith((b"<html", b"<!doctype html")) or b"<table" in lower[:2048]:
        return "html"
    if lower.startswith(b"<?xml") or b"<workbook" in lower[:2048]:
        return "xml"

    name = _name(uploaded).lower()
    if name.endswith(".csv"):
        return "csv"
    if name.endswith(".xlsx"):
        return "xlsx"
    if name.endswith(".xls"):
        # Exportações corporativas podem ser texto/CSV com extensão .xls.
        # Se não houver assinatura binária, tente como texto antes de falhar.
        return "text-xls"
    return "text"


def _read_csv_bytes(raw: bytes) -> pd.DataFrame:
    errors: list[str] = []
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            text = raw.decode(encoding)
        except UnicodeDecodeError as exc:
            errors.append(f"{encoding}: {exc}")
            continue
        try:
            return pd.read_csv(StringIO(text), sep=None, engine="python")
        except Exception as exc:  # pragma: no cover - mensagem acumulada
            errors.append(f"{encoding}: {exc}")
    raise ImportErrorDetail(
        "Não foi possível interpretar o arquivo como CSV/texto. "
        + " | ".join(errors[-3:])
    )


def _read_html_bytes(raw: bytes, sheet_name: str | int | None = None) -> pd.DataFrame:
    try:
        tables = pd.read_html(BytesIO(raw))
    except Exception as exc:
        raise ImportErrorDetail(f"Não foi possível interpretar a tabela HTML: {exc}") from exc
    if not tables:
        raise ImportErrorDetail("Nenhuma tabela foi encontrada no arquivo HTML.")
    index = 0
    if isinstance(sheet_name, int):
        index = sheet_name
    if index < 0 or index >= len(tables):
        raise ImportErrorDetail("A tabela selecionada não existe no arquivo.")
    return tables[index]


def _spreadsheet_worksheets(raw: bytes) -> list[tuple[str, etree._Element]]:
    parser = etree.XMLParser(load_dtd=False, no_network=True, resolve_entities=False)
    root = etree.fromstring(raw, parser)
    if root.getroottree().docinfo.doctype:
        raise ImportErrorDetail("O Workbook SpreadsheetML declara um DTD não suportado.")
    return [
        (sheet.get(SPREADSHEET + "Name") or f"Aba {index}", sheet)
        for index, sheet in enumerate(root.findall(SPREADSHEET + "Worksheet"), start=1)
    ]


def _spreadsheet_cell(cell: etree._Element) -> object:
    data = cell.find(SPREADSHEET + "Data")
    if data is None:
        return None
    value = "".join(data.itertext())
    kind = data.get(SPREADSHEET + "Type")
    if kind == "Number":
        return int(value) if value.strip().lstrip("+-").isdigit() else float(value)
    if kind == "Boolean":
        return {"0": False, "1": True}[value.strip()]
    if kind == "DateTime":
        return datetime.fromisoformat(value)
    return value


def _read_spreadsheetml(raw: bytes, sheet_name: str | int | None) -> pd.DataFrame:
    sheets = _spreadsheet_worksheets(raw)
    if not sheets:
        raise ImportErrorDetail("Nenhuma aba foi encontrada no Workbook SpreadsheetML.")
    if isinstance(sheet_name, str):
        sheet = dict(sheets).get(sheet_name)
        if sheet is None:
            raise ImportErrorDetail("A aba selecionada não existe no Workbook SpreadsheetML.")
    else:
        index = 0 if sheet_name is None else sheet_name
        if not 0 <= index < len(sheets):
            raise ImportErrorDetail("A aba selecionada não existe no Workbook SpreadsheetML.")
        _, sheet = sheets[index]

    table = sheet.find(SPREADSHEET + "Table")
    if table is None:
        return pd.DataFrame()
    rows: list[list[object]] = []
    next_row = 1
    for row in table.findall(SPREADSHEET + "Row"):
        row_index = int(row.get(SPREADSHEET + "Index", next_row))
        if not next_row <= row_index <= 65_536:
            raise ImportErrorDetail("Índice de linha inválido no Workbook SpreadsheetML.")
        if rows:
            rows.extend([] for _ in range(row_index - next_row))
        next_row = row_index + 1

        values: list[object] = []
        next_column = 1
        for cell in row.findall(SPREADSHEET + "Cell"):
            column = int(cell.get(SPREADSHEET + "Index", next_column))
            span = int(cell.get(SPREADSHEET + "MergeAcross", 0))
            if span < 0 or not next_column <= column <= column + span <= 256:
                raise ImportErrorDetail("Índice ou mesclagem de coluna inválido no Workbook SpreadsheetML.")
            values.extend([None] * (column - next_column))
            values.append(_spreadsheet_cell(cell))
            values.extend([None] * span)
            next_column = column + span + 1
        rows.append(values)

    while rows and all(value is None for value in rows[-1]):
        rows.pop()
    if not rows:
        return pd.DataFrame()
    width = max(map(len, rows))
    header, *data = rows
    columns = header + [None] * (width - len(header))
    return pd.DataFrame([row + [None] * (width - len(row)) for row in data], columns=columns)


def _normalized_headers(columns: Iterable[object]) -> list[str]:
    names: list[str] = []
    seen: set[str] = set()
    for index, value in enumerate(columns, start=1):
        base = "" if value is None else str(value).strip()
        if not base or base.lower() == "nan":
            base = f"coluna_{index}"
        name = base
        suffix = 2
        while name in seen:
            name = f"{base}_{suffix}"
            suffix += 1
        seen.add(name)
        names.append(name)
    return names


def list_sheets(uploaded: Any) -> list[str]:
    kind = detect_kind(uploaded)
    raw = _bytes(uploaded)
    try:
        if kind == "xlsx":
            return pd.ExcelFile(BytesIO(raw), engine="openpyxl").sheet_names
        if kind == "xls":
            return pd.ExcelFile(BytesIO(raw), engine="xlrd").sheet_names
        if kind == "html":
            tables = pd.read_html(BytesIO(raw))
            return [f"Tabela {i + 1}" for i in range(len(tables))]
        if kind == "spreadsheetml":
            return [name for name, _ in _spreadsheet_worksheets(raw)]
        # Arquivos de texto ou XML genérico não têm abas.
        return []
    except Exception as exc:
        raise ImportErrorDetail(
            f"Não foi possível listar as abas de {_name(uploaded)}: {exc}"
        ) from exc


def load_uploaded(uploaded: Any, sheet_name: str | int | None = None) -> pd.DataFrame:
    kind = detect_kind(uploaded)
    raw = _bytes(uploaded)

    try:
        if kind == "xlsx":
            frame = pd.read_excel(
                BytesIO(raw),
                sheet_name=sheet_name if sheet_name is not None else 0,
                engine="openpyxl",
            )
        elif kind == "xls":
            frame = pd.read_excel(
                BytesIO(raw),
                sheet_name=sheet_name if sheet_name is not None else 0,
                engine="xlrd",
            )
        elif kind == "html":
            index = 0
            if isinstance(sheet_name, str) and sheet_name.startswith("Tabela "):
                try:
                    index = int(sheet_name.split()[-1]) - 1
                except ValueError:
                    index = 0
            elif isinstance(sheet_name, int):
                index = sheet_name
            frame = _read_html_bytes(raw, index)
        elif kind == "spreadsheetml":
            frame = _read_spreadsheetml(raw, sheet_name)
        elif kind == "xml":
            try:
                tables = pd.read_html(BytesIO(raw))
                if tables:
                    frame = tables[0]
                else:
                    raise ValueError("nenhuma tabela")
            except Exception:
                frame = pd.read_xml(BytesIO(raw))
        else:
            frame = _read_csv_bytes(raw)
    except ImportErrorDetail:
        raise
    except Exception as exc:
        raise ImportErrorDetail(
            f"Falha ao ler {_name(uploaded)} (formato detectado: {kind}): {exc}"
        ) from exc

    if isinstance(frame, dict):
        # Segurança caso um leitor seja chamado com sheet_name=None.
        frame = next(iter(frame.values()), pd.DataFrame())

    if frame is None or frame.empty:
        raise ImportErrorDetail("O arquivo foi lido, mas não contém linhas de dados.")

    frame.columns = _normalized_headers(frame.columns)
    return frame
