from pathlib import Path

import fitz

from app.pdf_engine.content_stream_editor import ContentStreamEditor


def _make_pdf(path: Path, text: str = "Invoice 5000") -> None:
    document = fitz.open()
    page = document.new_page(width=320, height=220)
    page.insert_text((72, 92), text, fontsize=12, fontname="helv", color=(0, 0, 0))
    document.save(path)
    document.close()


def test_content_stream_editor_rewrites_simple_tj_array(tmp_path):
    source = tmp_path / "source.pdf"
    output = tmp_path / "rewritten.pdf"
    _make_pdf(source)

    with fitz.open(source) as document:
        result = ContentStreamEditor().replace_text(document, 0, "Invoice 5000", "Invoice 9000")
        assert result.rewritten is True
        document.save(output)

    with fitz.open(output) as document:
        text = document[0].get_text()
        assert "Invoice 9000" in text
        assert "Invoice 5000" not in text


def test_content_stream_editor_rejects_ambiguous_text(tmp_path):
    source = tmp_path / "ambiguous.pdf"
    document = fitz.open()
    page = document.new_page(width=320, height=220)
    page.insert_text((72, 92), "Total", fontsize=12, fontname="helv")
    page.insert_text((72, 112), "Total", fontsize=12, fontname="helv")
    document.save(source)
    document.close()

    with fitz.open(source) as document:
        result = ContentStreamEditor().replace_text(document, 0, "Total", "Amount")
        assert result.rewritten is False
        assert result.reason == "ambiguous_source_text"
