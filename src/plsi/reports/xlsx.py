"""A minimal .xlsx writer (no dependency): sheets of rows, the first row a bold shaded header with a filter, frozen;
dates as real dates (yyyy-mm-dd, with a time when there is one), whole numbers as #,##0, others to two decimals,
everything else inline text. Text is never a formula here (no <f> cells), so nothing a spreadsheet would run.

`merge` writes the sheets into a copy of an existing workbook at the package level: a sheet of the same name is
replaced, a new one is added at the end, and every other part (sheets, styles, charts, pictures) stays as it was."""

from __future__ import annotations

import io
import re
import zipfile
from datetime import date, datetime
from typing import Any
from xml.sax.saxutils import escape

Sheets = dict[str, list[list[Any]]]

_BAD_NAME = re.compile(r"[\[\]:*?/\\]")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_ATTR = re.compile(r'([\w:]+)="([^"]*)"')
_NS = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
_SHEET_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"
_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
_EPOCH = datetime(1899, 12, 30)
_EMPTY_STYLES = (f'{_HEAD}<styleSheet {_NS}><fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>'
                 '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/>'
                 '</fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" '
                 'fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" '
                 'borderId="0" xfId="0"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/>'
                 '</cellStyles></styleSheet>')
HEADER, TEXT, DAY, MOMENT, WHOLE, DECIMAL = range(6)  # our styles, mapped onto the workbook's own by _add_styles


def _col(n: int) -> str:
    name = ""
    while n:
        n, r = divmod(n - 1, 26)
        name = chr(65 + r) + name
    return name


def _bump(xml: str, tag: str, items: list[str]) -> tuple[str, int]:
    """Append `items` to the <tag count=N> list; -> (xml, the index of the first one appended)."""
    m = re.search(rf'<{tag}\b[^>]*count="(\d+)"[^>]*>', xml)
    if m is None:
        raise ValueError(f"styles.xml has no <{tag}> list")
    n = int(m[1])
    end = xml.index(f"</{tag}>", m.end())
    head = m[0].replace(f'count="{n}"', f'count="{n + len(items)}"')
    return xml[:m.start()] + head + xml[m.end():end] + "".join(items) + xml[end:], n


def _add_styles(xml: str) -> tuple[str, list[int]]:
    """Our six cell styles added to a styles.xml; -> (xml, their indexes in it)."""
    ids = [int(i) for i in re.findall(r'<numFmt\b[^>]*numFmtId="(\d+)"', xml)] or [163]
    day, moment, decimal = (max(ids) + k for k in (1, 2, 3))
    fmts = [f'<numFmt numFmtId="{day}" formatCode="yyyy-mm-dd"/>', f'<numFmt numFmtId="{moment}" formatCode="yyyy-mm-dd hh:mm"/>',
            f'<numFmt numFmtId="{decimal}" formatCode="#,##0.0#"/>']
    if "<numFmts" not in xml:  # it must be the stylesheet's first list
        xml = re.sub(r"(<styleSheet\b[^>]*>)", r'\1<numFmts count="0"></numFmts>', xml, count=1)
    xml, _ = _bump(xml, "numFmts", fmts)
    xml, bold = _bump(xml, "fonts", ['<font><b/><sz val="11"/><name val="Calibri"/></font>'])
    xml, shade = _bump(xml, "fills", ['<fill><patternFill patternType="solid"><fgColor rgb="FFDDEBD9"/></patternFill></fill>'])
    xf = 'fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"'
    xml, first = _bump(xml, "cellXfs", [
        f'<xf numFmtId="0" fontId="{bold}" fillId="{shade}" borderId="0" xfId="0" applyFont="1" applyFill="1"/>',
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="top"/></xf>',
        f'<xf numFmtId="{day}" {xf}/>', f'<xf numFmtId="{moment}" {xf}/>', f'<xf numFmtId="3" {xf}/>',
        f'<xf numFmtId="{decimal}" {xf}/>'])
    return xml, [first + k for k in range(6)]


def _cell(ref: str, value: Any, header: bool, style: list[int]) -> tuple[str, int]:
    """One cell and its width in characters."""
    if value is None or value == "":
        return "", 0
    if header:
        kind, number = HEADER, None
    elif isinstance(value, datetime):
        kind, number = MOMENT, (value.replace(tzinfo=None) - _EPOCH).total_seconds() / 86400
    elif isinstance(value, date):
        kind, number = DAY, (value - _EPOCH.date()).days
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        kind, number = (WHOLE if float(value).is_integer() else DECIMAL), value
    else:
        kind, number = TEXT, None
    if number is not None:
        shown = {DAY: 10, MOMENT: 16}.get(kind) or len(f"{value:,.2f}")
        return f'<c r="{ref}" s="{style[kind]}"><v>{number:.10g}</v></c>', shown
    text = _CONTROL.sub("", str(value))
    return f'<c r="{ref}" s="{style[kind]}" t="inlineStr"><is><t xml:space="preserve">{escape(text)}</t></is></c>', len(text)


def _sheet(rows: list[list[Any]], style: list[int]) -> str:
    widths: dict[int, int] = {}
    body = []
    for r, row in enumerate(rows, 1):
        cells = []
        for c, value in enumerate(row, 1):
            xml, width = _cell(f"{_col(c)}{r}", value, r == 1 and len(rows) > 1, style)
            widths[c] = max(widths.get(c, 8), min(width + 2, 60))
            cells.append(xml)
        body.append(f'<row r="{r}">{"".join(cells)}</row>')
    table = len(rows) > 1 and len(rows[0]) > 1
    pane = ('<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" '
            'state="frozen"/></sheetView></sheetViews>') if table else ""
    cols = "".join(f'<col min="{c}" max="{c}" width="{w}" customWidth="1"/>' for c, w in sorted(widths.items()))
    end = f'<autoFilter ref="A1:{_col(len(rows[0]))}{len(rows)}"/>' if table else ""
    return (f'{_HEAD}<worksheet {_NS}>{pane}{f"<cols>{cols}</cols>" if cols else ""}'
            f'<sheetData>{"".join(body)}</sheetData>{end}</worksheet>')


def _empty() -> dict[str, bytes]:
    return {"[Content_Types].xml": (f'{_HEAD}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                                    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.'
                                    'relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override '
                                    'PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.'
                                    'spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType='
                                    '"application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>').encode(),
            "_rels/.rels": (f'{_HEAD}<Relationships xmlns="{_PKG}"><Relationship Id="rId1" Type="{_REL}/officeDocument" '
                            'Target="xl/workbook.xml"/></Relationships>').encode(),
            "xl/workbook.xml": f'{_HEAD}<workbook {_NS} xmlns:r="{_REL}"><sheets></sheets></workbook>'.encode(),
            "xl/_rels/workbook.xml.rels": (f'{_HEAD}<Relationships xmlns="{_PKG}"><Relationship Id="rIdStyles" '
                                           f'Type="{_REL}/styles" Target="styles.xml"/></Relationships>').encode(),
            "xl/styles.xml": _EMPTY_STYLES.encode()}


def _write(parts: dict[str, bytes], sheets: Sheets) -> bytes:
    """Put the sheets into the package parts (replacing same-named sheets) and zip them."""
    book, rels = parts["xl/workbook.xml"].decode("utf-8"), parts["xl/_rels/workbook.xml.rels"].decode("utf-8")
    if not (ns := re.search(rf'xmlns:(\w+)="{re.escape(_REL)}"', book)):
        raise ValueError("workbook.xml declares no relationships namespace")
    prefix = ns[1]
    targets = {a["Id"]: a["Target"] for a in (dict(_ATTR.findall(m)) for m in re.findall(r"<Relationship\b[^>]*>", rels))}
    listed = [dict(_ATTR.findall(m)) for m in re.findall(r"<sheet\b[^>]*/>", book)]
    by_name = {s["name"]: s for s in listed}
    styles, style = _add_styles(parts["xl/styles.xml"].decode("utf-8"))
    parts["xl/styles.xml"] = styles.encode()
    types = parts["[Content_Types].xml"].decode("utf-8")
    next_id = max([int(s["sheetId"]) for s in listed] or [0]) + 1
    for given, rows in sheets.items():
        name = escape(_BAD_NAME.sub(" ", given)[:31], {'"': "&quot;"})
        if name in by_name:
            target = targets[by_name[name][f"{prefix}:id"]]
            part = target.lstrip("/") if target.startswith("/") else f"xl/{target}"
        else:  # a part name and an id no part or relationship of the workbook uses yet
            k = next(k for k in range(1, len(parts) + len(sheets) + 2)
                     if f"xl/worksheets/plsi{k}.xml" not in parts and f"rIdPlsi{k}" not in targets)
            part, rid = f"xl/worksheets/plsi{k}.xml", f"rIdPlsi{k}"
            targets[rid] = part
            rels = rels.replace("</Relationships>", f'<Relationship Id="{rid}" Type="{_REL}/worksheet" '
                                                    f'Target="worksheets/plsi{k}.xml"/></Relationships>')
            book = book.replace("</sheets>", f'<sheet name="{name}" sheetId="{next_id}" {prefix}:id="{rid}"/></sheets>')
            types = types.replace("</Types>", f'<Override PartName="/{part}" ContentType="{_SHEET_TYPE}"/></Types>')
            next_id += 1
        parts[part] = _sheet(rows, style).encode("utf-8")
    if "xl/calcChain.xml" in parts:  # a replaced sheet's formulas would leave it stale; Excel rebuilds it
        del parts["xl/calcChain.xml"]
        rels = re.sub(r'<Relationship\b[^>]*Target="calcChain.xml"[^>]*/>', "", rels)
        types = re.sub(r'<Override PartName="/xl/calcChain.xml"[^>]*/>', "", types)
    parts.update({"xl/workbook.xml": book.encode(), "xl/_rels/workbook.xml.rels": rels.encode(),
                  "[Content_Types].xml": types.encode()})
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(name, data)
    return buf.getvalue()


def build(sheets: Sheets) -> bytes:
    r"""{sheet name: rows} -> a new workbook's bytes. Names are cut to 31 characters without []:*?/\\."""
    return _write(_empty(), sheets)


REQUIRED = ("[Content_Types].xml", "xl/workbook.xml", "xl/_rels/workbook.xml.rels", "xl/styles.xml")


def check(base: bytes, most: int) -> list[str]:
    """The sheet names of a workbook PLSI can write into; ValueError when it is no .xlsx, lacks a part `merge`
    needs, or unpacks to more than `most` bytes."""
    try:
        with zipfile.ZipFile(io.BytesIO(base)) as z:
            names = set(z.namelist())
            if missing := [p for p in REQUIRED if p not in names]:
                raise ValueError(f"it lacks {', '.join(missing)}")
            if sum(i.file_size for i in z.infolist()) > most:
                raise ValueError(f"it unpacks to more than {most // 1_000_000} MB")
            book = z.read("xl/workbook.xml").decode("utf-8")
    except zipfile.BadZipFile:
        raise ValueError("it is not a zip package") from None
    return [dict(_ATTR.findall(m)).get("name", "") for m in re.findall(r"<sheet\b[^>]*/>", book)]


def merge(base: bytes, sheets: Sheets) -> bytes:
    """The workbook `base` (passed `check`) with these sheets written in (same name: replaced; else added)."""
    with zipfile.ZipFile(io.BytesIO(base)) as z:
        return _write({n: z.read(n) for n in z.namelist()}, sheets)
