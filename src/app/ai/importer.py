"""Import von Anforderungen aus Text und Dateien in einen Baum.

Formate:
- Text, .txt   ganzer Text oder nach Absaetzen (Leerzeile)
- .md          nach Ueberschriften (#, ##, …) als Baum
- .feature     Feature -> (Regel ->) Szenarien (Gherkin, deutsch und englisch)
- .docx        nach Ueberschriften (Formatvorlagen "Ueberschrift N"/"Heading N"), Tabellen als Zeilen
- .pdf         Text aller Seiten (benoetigt das Paket pypdf)
- .csv, .xlsx  je Zeile eine Anforderung; Spalten werden am Namen erkannt (ID, Titel, Beschreibung,
               Epic/Parent zum Gruppieren); weitere Spalten werden als "Spalte: Wert" angehaengt

Modus: ``auto`` (Struktur des Formats), ``whole`` (eine Anforderung), ``paragraphs`` (je Absatz).
Bei Tabellen gilt immer: je Zeile eine Anforderung.
"""
from __future__ import annotations

import csv
import io
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import PurePath
from typing import Dict, List, Optional
from xml.etree import ElementTree as ET
from xml.parsers import expat

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_ITEMS = 2000
MAX_TOTAL_CHARS = 1_000_000
MAX_XML_BYTES = 30 * 1024 * 1024
MAX_PDF_PAGES = 500
TITLE_MAX = 300

MODES = ("auto", "whole", "paragraphs")
KINDS = ("txt", "md", "feature", "docx", "pdf", "csv", "xlsx")
TEXT_KINDS = ("text", "txt", "md", "feature", "docx", "pdf")


class ImportFailed(Exception):
    """Import nicht moeglich; ``code`` fuer die Oberflaeche."""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(code)
        self.code = code
        self.detail = detail


@dataclass
class Item:
    title: str
    text: str = ""
    key: Optional[str] = None
    source_ref: Optional[str] = None
    children: List["Item"] = field(default_factory=list)


def count_items(items: List[Item]) -> int:
    return sum(1 + count_items(i.children) for i in items)


def _chars(items: List[Item]) -> int:
    return sum(len(i.text) + len(i.title) + _chars(i.children) for i in items)


def _title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        line = line.strip().lstrip("#").strip()
        if line:
            return line[:TITLE_MAX - 1] + "…" if len(line) > TITLE_MAX else line
    return fallback


def kind_of(filename: str) -> str:
    ext = PurePath(filename).suffix.lower().lstrip(".")
    if ext in ("text", "txt"):
        return "txt"
    if ext in ("markdown", "md"):
        return "md"
    if ext == "xlsm":
        return "xlsx"
    if ext not in KINDS:
        raise ImportFailed("unsupported_format", ext or filename)
    return ext


def decode(data: bytes) -> str:
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1")


def _norm(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return re.sub(r"\n{3,}", "\n\n", text).strip()


# ---------------------------------------------------------------------------
# Text-Strukturen
# ---------------------------------------------------------------------------

def split_paragraphs(text: str) -> List[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", _norm(text)) if p.strip()]


def _paragraph_items(text: str, ref_prefix: str) -> List[Item]:
    return [Item(title=_title(p, f"{ref_prefix} {i}"), text=p, source_ref=f"{ref_prefix} {i}")
            for i, p in enumerate(split_paragraphs(text), 1)]


def _heading_tree(sections: List[tuple]) -> List[Item]:
    """sections: (level oder 0 fuer Text vor der ersten Ueberschrift, Titel, Text) -> Baum nach Ebenen."""
    root: List[Item] = []
    stack: List[tuple] = []   # (level, Item)
    for level, title, text in sections:
        item = Item(title=title[:TITLE_MAX], text=_norm(text), source_ref=title[:200] if level else None)
        while stack and stack[-1][0] >= level:
            stack.pop()
        (stack[-1][1].children if stack and level else root).append(item)
        if level:
            stack.append((level, item))
    return root


# Ende der Ueberschrift (Leerraum, schliessende #) kuerzt _heading: im Ausdruck selbst wuerde die Suche bei
# vielen Leerzeichen sehr langsam und hielte alle Anfragen auf
_HEADING_RE = re.compile(r"^(#{1,6})\s+(\S.*)$")


def _heading(line: str) -> Optional[tuple]:
    """(Ebene, Titel) einer Markdown-Ueberschrift, sonst None."""
    m = _HEADING_RE.match(line)
    if m is None:
        return None
    return len(m.group(1)), m.group(2).rstrip().rstrip("#").rstrip() or "#"


def parse_markdown(text: str, name: str) -> List[Item]:
    sections: List[list] = []
    current = [0, name, []]
    in_code = False
    for line in _norm(text).split("\n"):
        if line.strip().startswith("```"):
            in_code = not in_code
        heading = None if in_code else _heading(line)
        if heading:
            sections.append(current)
            current = [*heading, []]
        else:
            current[2].append(line)
    sections.append(current)
    sections = [(lvl, title, "\n".join(lines)) for lvl, title, lines in sections
                if lvl or "\n".join(lines).strip()]
    return _heading_tree(sections)


_GHERKIN = {
    "feature": ("Feature", "Funktionalität", "Funktion", "Business Need", "Ability"),
    "rule": ("Rule", "Regel"),
    "background": ("Background", "Grundlage", "Hintergrund", "Voraussetzungen", "Vorbedingungen"),
    "scenario": ("Scenario Outline", "Scenario Template", "Szenariogrundriss", "Szenarien", "Scenario",
                 "Szenario", "Example", "Beispiel"),
}


def _gherkin_kind(line: str) -> Optional[tuple]:
    s = line.strip()
    for kind, words in _GHERKIN.items():
        for w in words:
            if s.startswith(w + ":"):
                return kind, s[len(w) + 1:].strip(), w
    return None


def parse_feature(text: str, name: str) -> List[Item]:
    features: List[Item] = []
    feature: Optional[Item] = None
    rule: Optional[Item] = None
    target: Optional[Item] = None   # Item, das die folgenden Zeilen bekommt
    tags: List[str] = []
    for raw in _norm(text).split("\n"):
        s = raw.strip()
        if s.startswith("#") and not target:
            continue
        if s.startswith("@") and not _gherkin_kind(s):
            tags.append(s)
            continue
        k = _gherkin_kind(raw)
        if k:
            kind, title, word = k
            if kind == "feature":
                feature = Item(title=title or name, text="\n".join(tags), source_ref=f"{word}: {title}"[:200])
                features.append(feature)
                rule, target = None, feature
            elif kind == "rule":
                if feature is None:
                    feature = Item(title=name)
                    features.append(feature)
                rule = Item(title=title or word, source_ref=f"{word}: {title}"[:200])
                feature.children.append(rule)
                target = rule
            elif kind == "background":
                holder = rule or feature
                if holder is None:
                    feature = holder = Item(title=name)
                    features.append(feature)
                holder.text = (holder.text + f"\n\n{word}:").strip()
                target = holder
            else:
                parent = rule or feature
                if parent is None:
                    feature = parent = Item(title=name)
                    features.append(feature)
                sc = Item(title=title or word, text="\n".join(tags), source_ref=f"{word}: {title}"[:200])
                parent.children.append(sc)
                target = sc
            tags = []
            continue
        if target is not None:
            target.text = (target.text + "\n" + raw.rstrip()).strip("\n")
        elif s:
            feature = target = Item(title=name, text=raw.rstrip())
            features.append(feature)

    def clean(items: List[Item]) -> None:
        for it in items:
            it.text = _norm("\n".join(line[min(len(line) - len(line.lstrip()), 4):] if line.strip() else ""
                                      for line in it.text.split("\n")))
            clean(it.children)
    clean(features)
    return features


# ---------------------------------------------------------------------------
# DOCX (ohne Zusatzpaket: ZIP + XML)
# ---------------------------------------------------------------------------

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _read_zip_xml(z: zipfile.ZipFile, name: str) -> Optional[ET.Element]:
    try:
        info = z.getinfo(name)
    except KeyError:
        return None
    if info.file_size > MAX_XML_BYTES:
        raise ImportFailed("file_too_large")
    with z.open(info) as f:
        data = f.read(MAX_XML_BYTES + 1)
    if len(data) > MAX_XML_BYTES:
        raise ImportFailed("file_too_large")
    _reject_dtd(data)
    return ET.fromstring(data)


class _DtdFound(Exception):
    pass


def _reject_dtd(data: bytes) -> None:
    """DOCTYPE- und ENTITY-Deklarationen ablehnen, unabhaengig von der Kodierung (z. B. UTF-16).

    Der XML-Parser selbst meldet die Deklarationen; ein Byte-Vergleich wuerde andere Kodierungen
    uebersehen. Word-Dokumente enthalten nie eine DTD.
    """
    def forbid(*_args):
        raise _DtdFound()

    parser = expat.ParserCreate()
    parser.StartDoctypeDeclHandler = forbid
    parser.EntityDeclHandler = forbid
    parser.ExternalEntityRefHandler = forbid
    try:
        parser.Parse(data, True)
    except _DtdFound:
        raise ImportFailed("unreadable_file", "docx") from None
    except expat.ExpatError as exc:
        raise ImportFailed("unreadable_file", "docx") from exc


def _docx_heading_levels(z: zipfile.ZipFile) -> Dict[str, int]:
    """styleId -> Ueberschriftenebene (aus styles.xml: Name "heading N" bzw. outlineLvl)."""
    levels: Dict[str, int] = {}
    styles = _read_zip_xml(z, "word/styles.xml")
    if styles is None:
        return levels
    for st in styles.iter(f"{_W}style"):
        sid = st.get(f"{_W}styleId") or ""
        name_el = st.find(f"{_W}name")
        name = (name_el.get(f"{_W}val") if name_el is not None else "") or ""
        m = re.match(r"(?i)^(heading|überschrift|berschrift)\s*(\d)$", name.strip())
        if m:
            levels[sid] = int(m.group(2))
            continue
        lvl = st.find(f"{_W}pPr/{_W}outlineLvl")
        if lvl is not None and (lvl.get(f"{_W}val") or "").isdigit() and int(lvl.get(f"{_W}val")) < 9:
            levels[sid] = int(lvl.get(f"{_W}val")) + 1
    return levels


def _para_text(p: ET.Element) -> str:
    parts = []
    for el in p.iter():
        if el.tag == f"{_W}t" and el.text:
            parts.append(el.text)
        elif el.tag == f"{_W}tab":
            parts.append("\t")
        elif el.tag in (f"{_W}br", f"{_W}cr"):
            parts.append("\n")
    return "".join(parts)


def parse_docx(data: bytes, name: str, mode: str) -> List[Item]:
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        doc = _read_zip_xml(z, "word/document.xml")
        levels = _docx_heading_levels(z)
    except (zipfile.BadZipFile, ET.ParseError, OSError) as exc:
        raise ImportFailed("unreadable_file", "docx") from exc
    if doc is None:
        raise ImportFailed("unreadable_file", "docx")
    body = doc.find(f"{_W}body")
    sections: List[list] = [[0, name, []]]
    for el in list(body) if body is not None else []:
        if el.tag == f"{_W}p":
            style = el.find(f"{_W}pPr/{_W}pStyle")
            sid = style.get(f"{_W}val") if style is not None else None
            text = _para_text(el)
            if sid in levels and text.strip():
                sections.append([levels[sid], text.strip(), []])
            else:
                sections[-1][2].append(text)
        elif el.tag == f"{_W}tbl":
            for row in el.iter(f"{_W}tr"):
                cells = [" ".join(_para_text(p) for p in tc.iter(f"{_W}p")).strip() for tc in row.iter(f"{_W}tc")]
                if any(cells):
                    sections[-1][2].append(" | ".join(cells))
            sections[-1][2].append("")
    full = [(lvl, title, "\n".join(lines)) for lvl, title, lines in sections]
    if mode != "auto":
        blocks = ["\n".join(([title] if lvl else []) + ([t.strip()] if t.strip() else [])) for lvl, title, t in full]
        return _plain("\n\n".join(b for b in blocks if b), name, mode)
    return _heading_tree([s for s in full if s[0] or s[2].strip()])


# ---------------------------------------------------------------------------
# PDF (pypdf)
# ---------------------------------------------------------------------------

def pdf_available() -> bool:
    try:
        import pypdf  # noqa: F401
    except ImportError:
        return False
    return True


def parse_pdf(data: bytes, name: str, mode: str) -> List[Item]:
    try:
        import pypdf
    except ImportError as exc:
        raise ImportFailed("pdf_unavailable") from exc
    try:
        reader = pypdf.PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ImportFailed("pdf_encrypted")
        pages = reader.pages
        if len(pages) > MAX_PDF_PAGES:
            raise ImportFailed("too_many_pages", str(MAX_PDF_PAGES))
        texts = [(p.extract_text() or "") for p in pages]
    except ImportFailed:
        raise
    except Exception as exc:  # pypdf meldet viele verschiedene Fehler
        raise ImportFailed("unreadable_file", "pdf") from exc
    if not any(t.strip() for t in texts):
        raise ImportFailed("pdf_no_text")   # z. B. gescanntes Dokument (OCR folgt nicht in Stufe 1)
    if mode == "paragraphs":
        out: List[Item] = []
        for no, t in enumerate(texts, 1):
            for i, p in enumerate(split_paragraphs(t), 1):
                out.append(Item(title=_title(p, f"{no}.{i}"), text=p, source_ref=f"Seite {no}"))
        return out
    full = "\n\n".join(t.strip() for t in texts if t.strip())
    ref = "Seite 1" if len(texts) == 1 else f"Seiten 1–{len(texts)}"
    return [Item(title=name, text=_norm(full), source_ref=ref)]


# ---------------------------------------------------------------------------
# Tabellen (CSV, Excel)
# ---------------------------------------------------------------------------

_COLS = {
    "key": ("id", "key", "schlüssel", "schluessel", "nr", "nr.", "nummer", "issue key", "vorgangsschlüssel",
            "vorgangsschluessel", "kennung", "req id", "anforderungs-id"),
    "title": ("title", "titel", "summary", "zusammenfassung", "name", "überschrift", "ueberschrift",
              "story", "user story", "betreff", "anforderung"),
    "text": ("text", "description", "beschreibung", "details", "requirement", "inhalt",
             "anforderungstext", "story text"),
    "group": ("epic", "epic link", "epic name", "parent", "parent summary", "eltern", "übergeordnet",
              "uebergeordnet", "feature", "gruppe", "group", "kapitel", "bereich"),
}


def _map_columns(header: List[str]) -> Dict[str, int]:
    norm = [h.strip().lower() for h in header]
    mapping: Dict[str, int] = {}
    for role, names in _COLS.items():
        for i, h in enumerate(norm):
            if h in names and i not in mapping.values():
                mapping[role] = i
                break
    return mapping


def _rows_to_items(rows: List[List[str]], ref_prefix: str) -> List[Item]:
    rows = [[("" if c is None else str(c)).strip() for c in r] for r in rows]
    rows = [r for r in rows if any(r)]
    if not rows:
        return []
    header, body = rows[0], rows[1:]
    cols = _map_columns(header)
    if not cols:   # keine bekannten Spalten: erste Spalte Titel, Rest als Text
        cols = {"title": 0}
    groups: Dict[str, Item] = {}
    out: List[Item] = []
    for n, r in enumerate(body, 2):
        if len(out) + len(groups) > MAX_ITEMS:
            raise ImportFailed("too_many_items", str(MAX_ITEMS))
        get = lambda role: r[cols[role]] if role in cols and cols[role] < len(r) else ""  # noqa: E731
        main = get("text")
        extra = [f"{header[i] or f'Spalte {i + 1}'}: {v}" for i, v in enumerate(r)
                 if v and i not in cols.values()]
        text = "\n".join([main] + extra if main else extra).strip()
        title = get("title") or _title(text, f"{ref_prefix} {n}")
        item = Item(title=title[:TITLE_MAX], text=text, key=(get("key") or None), source_ref=f"{ref_prefix} {n}"[:200])
        group = get("group")
        if group:
            if group not in groups:
                groups[group] = Item(title=group[:TITLE_MAX], source_ref=header[cols["group"]] or None)
                out.append(groups[group])
            groups[group].children.append(item)
        else:
            out.append(item)
    return out


def parse_csv(data: bytes) -> List[Item]:
    text = decode(data)
    try:
        delimiter = csv.Sniffer().sniff(text[:5000], delimiters=";,\t|").delimiter
    except csv.Error:
        delimiter = ";" if text[:2000].count(";") > text[:2000].count(",") else ","
    rows = list(csv.reader(io.StringIO(text), delimiter=delimiter))
    if len(rows) > MAX_ITEMS + 1:
        raise ImportFailed("too_many_items", str(MAX_ITEMS))
    return _rows_to_items(rows, "Zeile")


def parse_xlsx(data: bytes) -> List[Item]:
    from openpyxl import load_workbook
    try:
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:  # openpyxl meldet viele verschiedene Fehler
        raise ImportFailed("unreadable_file", "xlsx") from exc
    out: List[Item] = []
    try:
        sheets = wb.worksheets
        for ws in sheets:
            rows = []
            for row in ws.iter_rows(values_only=True):
                rows.append(list(row))
                if len(rows) > MAX_ITEMS + 1:
                    raise ImportFailed("too_many_items", str(MAX_ITEMS))
            items = _rows_to_items(rows, f"{ws.title}, Zeile" if len(sheets) > 1 else "Zeile")
            out.extend(items)
    finally:
        wb.close()
    return out


# ---------------------------------------------------------------------------
# Einstieg
# ---------------------------------------------------------------------------

def _plain(text: str, name: str, mode: str) -> List[Item]:
    text = _norm(text)
    if not text:
        return []
    if mode == "paragraphs":
        return _paragraph_items(text, "Absatz")
    return [Item(title=_title(text, name) if name == "" else name, text=text)]


def parse_text(text: str, title: str, mode: str = "whole") -> List[Item]:
    """Eingefuegter Text: ganz, nach Absaetzen oder (auto) nach Markdown-Ueberschriften."""
    if mode == "auto" and re.search(r"(?m)^#{1,6}\s+\S", text):
        return parse_markdown(text, title)
    if mode == "paragraphs":
        return _paragraph_items(text, "Absatz")
    t = _norm(text)
    return [Item(title=title or _title(t, "Text"), text=t)] if t else []


def parse_file(filename: str, data: bytes, mode: str = "auto") -> List[Item]:
    if mode not in MODES:
        raise ImportFailed("unknown_mode", mode)
    if len(data) > MAX_FILE_BYTES:
        raise ImportFailed("file_too_large", str(MAX_FILE_BYTES // (1024 * 1024)))
    kind = kind_of(filename)
    name = PurePath(filename).stem[:TITLE_MAX] or filename
    if kind == "csv":
        items = parse_csv(data)
    elif kind == "xlsx":
        items = parse_xlsx(data)
    elif kind == "docx":
        items = parse_docx(data, name, mode)
    elif kind == "pdf":
        items = parse_pdf(data, name, mode)
    else:
        text = decode(data)
        if "\x00" in text:
            raise ImportFailed("unreadable_file", kind)
        if mode == "auto" and kind == "md":
            items = parse_markdown(text, name)
        elif mode == "auto" and kind == "feature":
            items = parse_feature(text, name)
        else:
            items = _plain(text, name, "paragraphs" if mode == "paragraphs" else "whole")
    check_limits(items)
    return items


def check_limits(items: List[Item]) -> None:
    if not items:
        raise ImportFailed("empty")
    if count_items(items) > MAX_ITEMS:
        raise ImportFailed("too_many_items", str(MAX_ITEMS))
    if _chars(items) > MAX_TOTAL_CHARS:
        raise ImportFailed("too_much_text", str(MAX_TOTAL_CHARS))
