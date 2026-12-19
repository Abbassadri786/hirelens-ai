"""PDF extraction works even when native extensions cannot load."""

import sys

import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from app.services.resume_parser import ResumeParseError, extract_pdf, extract_resume_text


def test_portable_pdf_reader(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "fitz", None)
    writer = PdfWriter()
    page = writer.add_blank_page(612, 792)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    page["/Resources"][NameObject("/Font")] = DictionaryObject({NameObject("/F1"): font})
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 50 700 Td (Python engineer) Tj ET")
    page.replace_contents(stream)
    path = tmp_path / "resume.pdf"
    writer.write(path)
    assert extract_pdf(path) == "Python engineer"


def test_pdf_database_text(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.resume_parser.extract_pdf", lambda _: "Python\x00Developer")
    assert extract_resume_text(tmp_path / "cv.pdf", "PDF") == "Python Developer"


def test_question_sheet(monkeypatch, tmp_path):
    sheet = "SQL interview questions\nWhat is SQL? What is a key? What is a join?"
    monkeypatch.setattr("app.services.resume_parser.extract_pdf", lambda _: sheet)
    with pytest.raises(ResumeParseError, match="question sheet"):
        extract_resume_text(tmp_path / "test.pdf", "PDF")

    cv = "Education\nBSc Computer Science\nProjects\n" + sheet
    monkeypatch.setattr("app.services.resume_parser.extract_pdf", lambda _: cv)
    assert extract_resume_text(tmp_path / "cv.pdf", "PDF") == cv
