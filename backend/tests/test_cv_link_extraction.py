"""
Verifies that hyperlink targets hidden behind display text reach the extracted CV text.

A CV often shows "GitHub" while the URL lives only in a link annotation.
"""

from io import BytesIO

from backend.app.model.cvs.cv_text_extraction_model import extract_file_text
from backend.app.model.github.github_profile_url_extraction_model import extract_approved_github_profile

PROFILE = "https://github.com/octo-dev"


def _pdf_with_link(uri):
    from pypdf import PdfWriter
    from pypdf.annotations import Link
    from pypdf.generic import (
        DictionaryObject,
        NameObject,
        TextStringObject,
    )

    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    link = Link(rect=(10, 10, 100, 30), target_page_index=0)
    link[NameObject("/A")] = DictionaryObject(
        {
            NameObject("/S"): NameObject("/URI"),
            NameObject("/URI"): TextStringObject(uri),
        }
    )
    del link["/Dest"]
    writer.add_annotation(page_number=0, annotation=link)
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def _docx_with_hyperlink(display_text, url):
    from docx import Document
    from docx.opc.constants import RELATIONSHIP_TYPE
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    document = Document()
    paragraph = document.add_paragraph("Python developer ")
    rel_id = document.part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), rel_id)
    run = OxmlElement("w:r")
    text = OxmlElement("w:t")
    text.text = display_text
    run.append(text)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def test_pdf_link_annotation_url_is_appended(monkeypatch):
    # A blank page has no visible text, so stub the text layer.
    from pypdf import PageObject

    monkeypatch.setattr(PageObject, "extract_text", lambda self, *a, **k: "Python developer GitHub")

    text, _content_type = extract_file_text(_pdf_with_link(PROFILE), "cv.pdf")

    assert PROFILE in text
    assert extract_approved_github_profile(text) == PROFILE


def test_docx_hyperlink_url_is_appended():
    text, _content_type = extract_file_text(_docx_with_hyperlink("GitHub", PROFILE), "cv.docx")

    assert "GitHub" in text
    assert PROFILE in text
    assert extract_approved_github_profile(text) == PROFILE


def test_visible_url_is_not_duplicated():
    text, _content_type = extract_file_text(_docx_with_hyperlink(PROFILE, PROFILE), "cv.docx")

    assert text.count(PROFILE) == 1
    assert "Links:" not in text


def test_non_http_links_are_ignored():
    text, _content_type = extract_file_text(
        _docx_with_hyperlink("Email", "mailto:dev@example.com"), "cv.docx"
    )

    assert "mailto:" not in text
