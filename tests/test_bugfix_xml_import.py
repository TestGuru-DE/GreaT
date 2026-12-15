"""Word-Import: DOCTYPE- und ENTITY-Deklarationen werden in jeder Kodierung abgelehnt."""
import io
import zipfile

import pytest

from app.ai import importer

_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _docx(document_xml: bytes) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", document_xml)
    return buf.getvalue()


def _doc(prolog: str = "") -> str:
    return (f'<?xml version="1.0" encoding="UTF-16"?>{prolog}'
            f'<w:document xmlns:w="{_W}"><w:body><w:p><w:r><w:t>Hallo &x;</w:t></w:r></w:p></w:body></w:document>')


@pytest.mark.parametrize("encoding", ["utf-16", "utf-16-le"])
def test_entity_in_utf16_rejected(encoding):
    xml = _doc('<!DOCTYPE w:document [<!ENTITY x "ausgedehnt">]>')
    data = xml.encode(encoding) if encoding == "utf-16" else b"\xff\xfe" + xml.encode("utf-16-le")
    with pytest.raises(importer.ImportFailed) as exc:
        importer.parse_docx(_docx(data), "a.docx", "whole")
    assert exc.value.code == "unreadable_file"


def test_plain_utf16_docx_still_readable():
    xml = _doc().replace("&x;", "Welt")
    items = importer.parse_docx(_docx(xml.encode("utf-16")), "a.docx", "whole")
    assert "Hallo Welt" in " ".join(i.text for i in items)
