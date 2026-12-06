"""Anforderungs-Analyse: Analysen, Import (Text, md, feature, docx, pdf, csv, xlsx), Zusammenfassen, Zerlegen."""
import io
import zipfile

import pytest

from app.ai import importer
from app.database import SessionLocal
from app.models.ai import AiAnalysis, AiRequirement


@pytest.fixture(autouse=True)
def _clean():
    def purge():
        db = SessionLocal()
        try:
            db.query(AiRequirement).delete()
            db.query(AiAnalysis).delete()
            db.commit()
        finally:
            db.close()
    purge()
    yield
    purge()


def _analysis(client, title="Portoberechnung", language="de"):
    r = client.post("/api/ai/analyses", json={"title": title, "language": language})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _reqs(client, aid):
    return client.get(f"/api/ai/analyses/{aid}").json()["requirements"]


def _tree(reqs, parent=None, depth=0):
    """Baum als Liste "  Titel" in Reihenfolge, zum leichten Vergleichen."""
    out = []
    for r in sorted([r for r in reqs if r["parent_id"] == parent], key=lambda r: r["position"]):
        out.append("  " * depth + r["title"])
        out += _tree(reqs, r["id"], depth + 1)
    return out


def _upload(client, aid, name, data, mode="auto"):
    return client.post(f"/api/ai/analyses/{aid}/import/file", files={"file": (name, data)}, data={"mode": mode})


# ---------------------------------------------------------------------------
# Analysen und Rechte
# ---------------------------------------------------------------------------

def test_create_list_update_analysis(editor_client):
    aid = _analysis(editor_client)
    lst = editor_client.get("/api/ai/analyses").json()
    assert lst[0]["id"] == aid and lst[0]["title"] == "Portoberechnung"
    assert lst[0]["created_by_name"] and lst[0]["requirement_count"] == 0
    r = editor_client.put(f"/api/ai/analyses/{aid}", json={"title": "Porto 2027", "description": "D", "language": "en"})
    assert r.status_code == 200
    assert r.json()["title"] == "Porto 2027" and r.json()["language"] == "en"


@pytest.fixture
def viewer_client():
    import sys
    conftest = next(m for name, m in list(sys.modules.items())
                    if name.split(".")[-1] == "conftest" and hasattr(m, "_make_token_client"))
    return conftest._make_token_client("viewertest", "viewer")


def test_viewer_reads_but_cannot_change(editor_client, viewer_client):
    auth_client = viewer_client
    aid = _analysis(editor_client)
    editor_client.post(f"/api/ai/analyses/{aid}/import/text", json={"text": "Pakete bis 20 kg"})
    assert auth_client.get("/api/ai/analyses").status_code == 200
    assert auth_client.get(f"/api/ai/analyses/{aid}").json()["requirements"][0]["text"] == "Pakete bis 20 kg"
    assert auth_client.post("/api/ai/analyses", json={"title": "X"}).status_code == 403
    assert auth_client.post(f"/api/ai/analyses/{aid}/import/text", json={"text": "x"}).status_code == 403
    assert auth_client.delete(f"/api/ai/analyses/{aid}").status_code == 403


def test_only_creator_or_admin_deletes(editor_client, admin_client):
    aid = _analysis(admin_client)
    r = editor_client.delete(f"/api/ai/analyses/{aid}")
    assert r.status_code == 403 and r.json()["detail"]["code"] == "analysis_delete_forbidden"
    mine = _analysis(editor_client)
    editor_client.post(f"/api/ai/analyses/{mine}/import/text", json={"text": "a"})
    assert editor_client.delete(f"/api/ai/analyses/{mine}").status_code == 204
    assert admin_client.delete(f"/api/ai/analyses/{aid}").status_code == 204
    db = SessionLocal()
    try:
        assert db.query(AiRequirement).count() == 0
    finally:
        db.close()


def test_unknown_analysis_404_and_validation(editor_client):
    assert editor_client.get("/api/ai/analyses/99999").status_code == 404
    assert editor_client.post("/api/ai/analyses", json={"title": "  "}).status_code == 422
    assert editor_client.post("/api/ai/analyses", json={"title": "A", "language": "fr"}).status_code == 422


def test_analysis_routes_blocked_for_api_tokens():
    from app.auth_deps import _is_api_token_blocked_path
    assert _is_api_token_blocked_path("/api/ai/analyses")
    assert _is_api_token_blocked_path("/api/v1/ai/analyses/1/import/file")


# ---------------------------------------------------------------------------
# Text
# ---------------------------------------------------------------------------

def test_import_text_whole_paragraphs_and_headings(editor_client):
    aid = _analysis(editor_client)
    text = "Pakete bis 20 kg kosten 6,99 EUR.\nInnerhalb Deutschlands.\n\nPakete ueber 20 kg sind Sperrgut."
    r = editor_client.post(f"/api/ai/analyses/{aid}/import/text", json={"title": "Porto", "text": text})
    assert r.json()["added"] == 1
    first = _reqs(editor_client, aid)[0]
    assert first["title"] == "Porto" and first["text"] == text and first["source_kind"] == "text"

    r = editor_client.post(f"/api/ai/analyses/{aid}/import/text", json={"text": text, "mode": "paragraphs"})
    assert r.json()["added"] == 2
    reqs = _reqs(editor_client, aid)
    assert [x["title"] for x in reqs][1:] == ["Pakete bis 20 kg kosten 6,99 EUR.", "Pakete ueber 20 kg sind Sperrgut."]
    assert reqs[2]["source_ref"] == "Absatz 2"

    md = "# Versand\nAllgemein\n## Inland\nbis 20 kg\n## Ausland\nnur EU"
    editor_client.post(f"/api/ai/analyses/{aid}/import/text", json={"text": md, "mode": "auto"})
    assert _tree(_reqs(editor_client, aid))[3:] == ["Versand", "  Inland", "  Ausland"]


def test_empty_text_rejected(editor_client):
    aid = _analysis(editor_client)
    r = editor_client.post(f"/api/ai/analyses/{aid}/import/text", json={"text": " \n "})
    assert r.status_code == 422 and r.json()["detail"] == {"code": "import_failed", "detail": "empty"}


# ---------------------------------------------------------------------------
# Dateien
# ---------------------------------------------------------------------------

def test_import_markdown_builds_tree_with_source(editor_client):
    aid = _analysis(editor_client)
    md = ("Vorwort ohne Ueberschrift\n\n# Kapitel 1\nText 1\n## 1.1 Inland\nbis 20 kg\n```\n# kein Titel\n```\n"
          "### 1.1.1 Express\nam naechsten Tag\n# Kapitel 2\nText 2\n")
    r = _upload(editor_client, aid, "anforderungen.md", md.encode("utf-8"))
    assert r.status_code == 200, r.text
    reqs = _reqs(editor_client, aid)
    assert _tree(reqs) == ["anforderungen", "Kapitel 1", "  1.1 Inland", "    1.1.1 Express", "Kapitel 2"]
    inland = next(x for x in reqs if x["title"] == "1.1 Inland")
    assert "# kein Titel" in inland["text"]
    assert inland["source_name"] == "anforderungen.md" and inland["source_kind"] == "md"
    assert inland["source_ref"] == "1.1 Inland"


def test_import_markdown_whole_mode(editor_client):
    aid = _analysis(editor_client)
    _upload(editor_client, aid, "a.md", b"# A\nx\n# B\ny", mode="whole")
    reqs = _reqs(editor_client, aid)
    assert len(reqs) == 1 and reqs[0]["title"] == "a" and "# B" in reqs[0]["text"]


FEATURE_DE = """# language: de
@porto
Funktionalität: Portoberechnung
  Als Kunde moechte ich das Porto sehen.

  Grundlage:
    Angenommen der Shop ist geoeffnet

  Regel: Inland
    Szenario: Leichtes Paket
      Angenommen ein Paket mit 2 kg
      Dann kostet es 6,99 EUR

    Szenariogrundriss: Gewichte
      Angenommen ein Paket mit <kg> kg
      Beispiele:
        | kg |
        | 20 |

  Szenario: Ausland
    Dann kostet es mehr
"""


def test_import_feature_german_with_rule(editor_client):
    aid = _analysis(editor_client)
    r = _upload(editor_client, aid, "porto.feature", FEATURE_DE.encode("utf-8"))
    assert r.status_code == 200, r.text
    reqs = _reqs(editor_client, aid)
    # Gherkin: Szenarien nach einer Regel gehoeren zu dieser Regel (Einrueckung zaehlt nicht)
    assert _tree(reqs) == ["Portoberechnung", "  Inland", "    Leichtes Paket", "    Gewichte", "    Ausland"]
    feat = next(x for x in reqs if x["title"] == "Portoberechnung")
    assert "@porto" in feat["text"] and "Als Kunde" in feat["text"] and "Grundlage:" in feat["text"]
    outline = next(x for x in reqs if x["title"] == "Gewichte")
    assert "Beispiele:" in outline["text"] and "| 20 |" in outline["text"]
    assert outline["source_ref"] == "Szenariogrundriss: Gewichte"


def test_import_feature_english():
    items = importer.parse_feature("Feature: Login\n  Scenario: ok\n    Given a user\n  Scenario Outline: bad\n"
                                   "    Examples:\n      | x |\n", "f")
    assert items[0].title == "Login"
    assert [c.title for c in items[0].children] == ["ok", "bad"]
    assert "Examples:" in items[0].children[1].text


def _docx(paragraphs, table=None, german_styles=False):
    """Minimales Word-Dokument: paragraphs = [(styleId|None, text)]."""
    W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    body = ""
    for style, text in paragraphs:
        ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
        body += f"<w:p>{ppr}<w:r><w:t>{text}</w:t></w:r></w:p>"
    if table:
        rows = "".join("<w:tr>" + "".join(f"<w:tc><w:p><w:r><w:t>{c}</w:t></w:r></w:p></w:tc>" for c in row) + "</w:tr>"
                       for row in table)
        body += f"<w:tbl>{rows}</w:tbl>"
    doc = f'<?xml version="1.0"?><w:document {W}><w:body>{body}</w:body></w:document>'
    h1, h2 = ("berschrift1", "berschrift2") if german_styles else ("Heading1", "Heading2")
    n1, n2 = ("Überschrift 1", "Überschrift 2") if german_styles else ("heading 1", "heading 2")
    styles = (f'<?xml version="1.0"?><w:styles {W}>'
              f'<w:style w:styleId="{h1}"><w:name w:val="{n1}"/></w:style>'
              f'<w:style w:styleId="{h2}"><w:name w:val="{n2}"/></w:style></w:styles>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", doc)
        z.writestr("word/styles.xml", styles)
    return buf.getvalue(), h1, h2


@pytest.mark.parametrize("german", [False, True])
def test_import_docx_by_headings_with_table(editor_client, german):
    _, h1, h2 = _docx([], german_styles=german)
    data, _, _ = _docx([(None, "Einleitung"), (h1, "Versand"), (None, "Pakete bis 20 kg"),
                        (h2, "Tarife"), (None, "Siehe Tabelle")],
                       table=[["Gewicht", "Preis"], ["2 kg", "6,99"]], german_styles=german)
    aid = _analysis(editor_client)
    r = _upload(editor_client, aid, "Lastenheft.docx", data)
    assert r.status_code == 200, r.text
    reqs = _reqs(editor_client, aid)
    assert _tree(reqs) == ["Lastenheft", "Versand", "  Tarife"]
    tarife = next(x for x in reqs if x["title"] == "Tarife")
    assert "Gewicht | Preis" in tarife["text"] and "2 kg | 6,99" in tarife["text"]


def test_import_docx_whole_and_broken(editor_client):
    data, _, _ = _docx([("Heading1", "A"), (None, "x")])
    aid = _analysis(editor_client)
    _upload(editor_client, aid, "d.docx", data, mode="whole")
    reqs = _reqs(editor_client, aid)
    assert len(reqs) == 1 and reqs[0]["text"] == "A\nx"
    r = _upload(editor_client, aid, "kaputt.docx", b"kein zip")
    assert r.status_code == 422 and r.json()["detail"]["detail"] == "unreadable_file:docx"


def test_docx_with_entities_is_rejected():
    W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    doc = f'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><w:document {W}><w:body/></w:document>'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", doc)
    with pytest.raises(importer.ImportFailed) as err:
        importer.parse_file("x.docx", buf.getvalue())
    assert err.value.code == "unreadable_file"


def test_import_csv_maps_columns_groups_by_epic(editor_client):
    csv_data = ("Vorgangsschlüssel;Zusammenfassung;Beschreibung;Epic Link;Priorität\n"
                "SHOP-1;Porto Inland;Pakete bis 20 kg kosten 6,99;Versand;Hoch\n"
                "SHOP-2;Porto Ausland;EU-Zuschlag 5 EUR;Versand;Mittel\n"
                "SHOP-3;Login;Mit E-Mail;;Niedrig\n").encode("cp1252")
    aid = _analysis(editor_client)
    r = _upload(editor_client, aid, "export.csv", csv_data)
    assert r.status_code == 200, r.text
    reqs = _reqs(editor_client, aid)
    assert _tree(reqs) == ["Versand", "  Porto Inland", "  Porto Ausland", "Login"]
    inland = next(x for x in reqs if x["title"] == "Porto Inland")
    assert inland["key"] == "SHOP-1"
    assert inland["text"] == "Pakete bis 20 kg kosten 6,99\nPriorität: Hoch"
    assert inland["source_ref"] == "Zeile 2" and inland["source_kind"] == "csv"


def test_import_csv_without_known_columns_uses_first_column():
    items = importer.parse_csv(b"A,B\nerste,zweite\n")
    assert items[0].title == "erste" and items[0].text == "B: zweite"


def test_import_xlsx_rows_per_sheet(editor_client):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Storys"
    ws.append(["ID", "Titel", "Beschreibung"])
    ws.append(["US-1", "Paket anlegen", "Gewicht in kg"])
    ws.append([None, None, None])
    ws.append(["US-2", "Porto anzeigen", 6.99])
    ws2 = wb.create_sheet("Regeln")
    ws2.append(["Titel", "Text"])
    ws2.append(["Sperrgut", "ab 31,5 kg"])
    buf = io.BytesIO()
    wb.save(buf)
    aid = _analysis(editor_client)
    r = _upload(editor_client, aid, "storys.xlsx", buf.getvalue())
    assert r.status_code == 200, r.text
    reqs = _reqs(editor_client, aid)
    assert _tree(reqs) == ["Paket anlegen", "Porto anzeigen", "Sperrgut"]
    assert reqs[1]["text"] == "6.99" and reqs[1]["key"] == "US-2"
    assert reqs[2]["source_ref"] == "Regeln, Zeile 2"


def test_unsupported_and_oversized_files(editor_client, monkeypatch):
    aid = _analysis(editor_client)
    r = _upload(editor_client, aid, "bild.png", b"\x89PNG")
    assert r.status_code == 422 and r.json()["detail"]["detail"] == "unsupported_format:png"
    monkeypatch.setattr(importer, "MAX_FILE_BYTES", 10)
    r = _upload(editor_client, aid, "a.txt", b"x" * 11)
    assert r.json()["detail"]["detail"].startswith("file_too_large")
    r = _upload(editor_client, aid, "b.txt", b"\x00\x01binary")
    assert r.status_code == 422


def test_too_many_items_rejected(monkeypatch):
    monkeypatch.setattr(importer, "MAX_ITEMS", 3)
    with pytest.raises(importer.ImportFailed) as err:
        importer.parse_file("a.md", b"# 1\n# 2\n# 3\n# 4\n")
    assert err.value.code == "too_many_items"


def test_txt_cp1252_and_paragraphs(editor_client):
    aid = _analysis(editor_client)
    _upload(editor_client, aid, "alt.txt", "Größe\n\nGewicht".encode("cp1252"), mode="paragraphs")
    assert [r["text"] for r in _reqs(editor_client, aid)] == ["Größe", "Gewicht"]


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------

def _pdf(pages):
    """Kleines PDF mit einer Textzeile je Seite (ohne Zusatzpaket erzeugt)."""
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for text in pages:
        stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
        objs.append(f"<< /Length {len(stream)} >>\nstream\n{stream.decode()}\nendstream")
        content_no = len(objs)
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {content_no} 0 R "
                    f"/Resources << /Font << /F1 3 0 R >> >> >>")
        kids.append(f"{len(objs)} 0 R")
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return out


def test_import_pdf(editor_client):
    pytest.importorskip("pypdf")
    aid = _analysis(editor_client)
    r = _upload(editor_client, aid, "spec.pdf", _pdf(["Pakete bis 20 kg", "Sperrgut ab 31 kg"]))
    assert r.status_code == 200, r.text
    reqs = _reqs(editor_client, aid)
    assert len(reqs) == 1 and reqs[0]["source_ref"] == "Seiten 1–2"
    assert "Pakete bis 20 kg" in reqs[0]["text"] and "Sperrgut" in reqs[0]["text"]
    _upload(editor_client, aid, "spec.pdf", _pdf(["A", "B"]), mode="paragraphs")
    assert [x["source_ref"] for x in _reqs(editor_client, aid)][1:] == ["Seite 1", "Seite 2"]


def test_pdf_without_text_or_library(editor_client, monkeypatch):
    aid = _analysis(editor_client)
    if importer.pdf_available():
        r = _upload(editor_client, aid, "scan.pdf", _pdf([""]))
        assert r.json()["detail"]["detail"] == "pdf_no_text"
    import builtins
    real_import = builtins.__import__

    def no_pypdf(name, *a, **kw):
        if name == "pypdf":
            raise ImportError("x")
        return real_import(name, *a, **kw)
    monkeypatch.setattr(builtins, "__import__", no_pypdf)
    r = _upload(editor_client, aid, "spec.pdf", _pdf(["x"]))
    assert r.status_code == 422 and r.json()["detail"]["detail"] == "pdf_unavailable"
    assert editor_client.get("/api/ai/analyses/import/formats").json() == {"pdf": False}


# ---------------------------------------------------------------------------
# Zusammenfassen, Zerlegen, Aufloesen, Verschieben, Bearbeiten
# ---------------------------------------------------------------------------

def _three(client):
    aid = _analysis(client)
    client.post(f"/api/ai/analyses/{aid}/import/text",
                json={"text": "Story A\n\nStory B\n\nStory C", "mode": "paragraphs"})
    return aid, {r["title"]: r["id"] for r in _reqs(client, aid)}


def test_merge_siblings_into_story_keeps_texts(editor_client):
    aid, ids = _three(editor_client)
    r = editor_client.post(f"/api/ai/analyses/{aid}/requirements/merge",
                           json={"ids": [ids["Story C"], ids["Story B"]], "title": "Epic BC"})
    assert r.status_code == 200, r.text
    reqs = r.json()["analysis"]["requirements"]
    assert _tree(reqs) == ["Story A", "Epic BC", "  Story B", "  Story C"]
    group = next(x for x in reqs if x["title"] == "Epic BC")
    assert group["source_kind"] == "group" and group["text"] == ""

    from app.routers.api_ai_analysis import effective_text
    db = SessionLocal()
    try:
        assert effective_text(db, db.get(AiRequirement, group["id"])) == "Story B\nStory B\n\nStory C\nStory C"
    finally:
        db.close()


def test_merge_rules(editor_client):
    aid, ids = _three(editor_client)
    url = f"/api/ai/analyses/{aid}/requirements/merge"
    editor_client.post(url, json={"ids": [ids["Story A"], ids["Story B"]], "title": "G"})
    r = editor_client.post(url, json={"ids": [ids["Story A"], ids["Story C"]], "title": "X"})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "merge_not_siblings"
    r = editor_client.post(url, json={"ids": [ids["Story C"], ids["Story C"]], "title": "X"})
    assert r.json()["detail"]["code"] == "merge_needs_two"
    other = _analysis(editor_client, "Andere")
    r = editor_client.post(f"/api/ai/analyses/{other}/requirements/merge",
                           json={"ids": [ids["Story A"], ids["Story B"]], "title": "X"})
    assert r.status_code == 404


def test_ungroup_restores_and_keeps_own_text(editor_client):
    aid, ids = _three(editor_client)
    r = editor_client.post(f"/api/ai/analyses/{aid}/requirements/merge",
                           json={"ids": [ids["Story A"], ids["Story B"]], "title": "G"})
    gid = r.json()["id"]
    r = editor_client.post(f"/api/ai/analyses/{aid}/requirements/{gid}/ungroup")
    assert _tree(r.json()["requirements"]) == ["Story A", "Story B", "Story C"]
    # Gruppe mit eigenem Text bleibt als Eintrag erhalten (Markdown-Kapitel mit Unterkapiteln)
    editor_client.post(f"/api/ai/analyses/{aid}/import/text", json={"text": "# K\nEinleitung\n## U\nx", "mode": "auto"})
    k = next(x for x in _reqs(editor_client, aid) if x["title"] == "K")
    r = editor_client.post(f"/api/ai/analyses/{aid}/requirements/{k['id']}/ungroup")
    assert _tree(r.json()["requirements"])[-2:] == ["K", "U"]
    r = editor_client.post(f"/api/ai/analyses/{aid}/requirements/{k['id']}/ungroup")
    assert r.status_code == 422 and r.json()["detail"]["code"] == "ungroup_no_children"


def test_split_requires_same_text_and_keeps_source(editor_client):
    aid = _analysis(editor_client)
    _upload(editor_client, aid, "story.txt", "Als Kunde will ich Porto sehen.\n\nAkzeptanz: 6,99 bis 20 kg.".encode())
    rid = _reqs(editor_client, aid)[0]["id"]
    url = f"/api/ai/analyses/{aid}/requirements/{rid}/split"
    r = editor_client.post(url, json={"parts": [{"text": "Als Kunde will ich Porto sehen."},
                                                {"text": "Akzeptanz: 7,99 bis 20 kg."}]})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "split_text_changed"
    r = editor_client.post(url, json={"parts": [{"title": "Story", "text": "Als Kunde will ich Porto sehen."},
                                                {"text": "Akzeptanz: 6,99 bis\n20 kg."}]})
    assert r.status_code == 200, r.text
    reqs = r.json()["requirements"]
    assert _tree(reqs) == ["story", "  Story", "  Akzeptanz: 6,99 bis"]
    parent = next(x for x in reqs if x["id"] == rid)
    part = next(x for x in reqs if x["title"] == "Story")
    assert parent["text"] == "" and part["source_name"] == "story.txt" and part["source_kind"] == "txt"
    r = editor_client.post(url, json={"parts": [{"text": "a"}, {"text": "b"}]})
    assert r.json()["detail"]["code"] == "split_has_children"
    # Aufloesen nach dem Zerlegen: Teile wieder auf oberster Ebene, leere Huelle entfaellt
    r = editor_client.post(f"/api/ai/analyses/{aid}/requirements/{rid}/ungroup")
    assert _tree(r.json()["requirements"]) == ["Story", "Akzeptanz: 6,99 bis"]


def test_move_edit_delete(editor_client):
    aid, ids = _three(editor_client)
    r = editor_client.post(f"/api/ai/analyses/{aid}/requirements/{ids['Story C']}/move", json={"direction": "up"})
    assert _tree(r.json()["requirements"]) == ["Story A", "Story C", "Story B"]
    r = editor_client.post(f"/api/ai/analyses/{aid}/requirements/{ids['Story A']}/move", json={"direction": "up"})
    assert _tree(r.json()["requirements"])[0] == "Story A"
    r = editor_client.put(f"/api/ai/analyses/{aid}/requirements/{ids['Story A']}",
                          json={"title": "Story A1", "key": " US-1 ", "text": "neu"})
    a1 = next(x for x in r.json()["requirements"] if x["id"] == ids["Story A"])
    assert a1["title"] == "Story A1" and a1["key"] == "US-1" and a1["text"] == "neu"
    merged = editor_client.post(f"/api/ai/analyses/{aid}/requirements/merge",
                                json={"ids": [ids["Story B"], ids["Story C"]], "title": "G"}).json()["id"]
    r = editor_client.delete(f"/api/ai/analyses/{aid}/requirements/{merged}")
    assert _tree(r.json()["requirements"]) == ["Story A1"]
    assert r.json()["requirements"][0]["position"] == 0


def test_every_frontend_route_is_served_by_the_backend(client):
    """Neue Seiten brauchen den SPA-Fallback im Backend, sonst liefert ein Neuladen 404."""
    import re
    from pathlib import Path
    from app import main
    if not main.FRONTEND_DIST.exists():
        pytest.skip("Frontend nicht gebaut")
    app_tsx = (Path(__file__).resolve().parents[1] / "frontend" / "src" / "App.tsx").read_text(encoding="utf-8")
    pages = {p for p in re.findall(r'<Route\s+path="([^"]+)"', app_tsx) if p not in ("/", "*")}
    broken = {}
    for page in sorted(pages):
        url = re.sub(r":\w+", "1", page).replace("/*", "/x")
        r = client.get(url)
        if r.status_code != 200 or "text/html" not in r.headers.get("content-type", ""):
            broken[page] = r.status_code
    assert not broken, broken
