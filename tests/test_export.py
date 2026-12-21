from pathlib import Path

from cv_generator import pdf_export
from models.schemas import ParsedJob, TailoredCV
from tests.fixtures.sample_jds import PARSED_JOB_MOROCCO


def test_html_fallback_escapes_text_and_preserves_previous_export(tmp_path, monkeypatch):
    monkeypatch.setattr(pdf_export.settings, "pdf_output_dir", str(tmp_path))
    monkeypatch.setattr(pdf_export, "_pdf_bytes", lambda html: None)
    job = ParsedJob(**PARSED_JOB_MOROCCO)
    cv = TailoredCV(summary="R&D <example>")
    first = Path(pdf_export.export_pdf(cv, job))
    second = Path(pdf_export.export_pdf(cv, job))
    assert first != second
    assert first.suffix == ".html"
    text = first.read_text()
    assert "R&amp;D &lt;example&gt;" in text
    assert "default-src 'none'" in text
    assert "Salim Tagemouati" in text


def test_pdf_bytes_are_saved_without_html_copy(tmp_path, monkeypatch):
    monkeypatch.setattr(pdf_export.settings, "pdf_output_dir", str(tmp_path))
    monkeypatch.setattr(pdf_export, "_pdf_bytes", lambda html: b"%PDF-test")
    output = Path(pdf_export.export_pdf(TailoredCV(summary="Fixture"), ParsedJob(**PARSED_JOB_MOROCCO)))
    assert output.suffix == ".pdf"
    assert output.read_bytes() == b"%PDF-test"
    assert list(tmp_path.iterdir()) == [output]
