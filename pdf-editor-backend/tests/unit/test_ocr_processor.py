from pathlib import Path

import fitz

from app.pdf_engine.edit_planner import EditPlanner
from app.pdf_engine.image_inpainter import ImageInpainter
from app.pdf_engine.ocr_processor import OcrProcessor


class FakeSettings:
    ocr_enabled = True
    ocr_min_confidence = 45
    tesseract_cmd = "tesseract"


def test_ocr_tsv_parsing_filters_confidence_and_converts_coordinates():
    processor = OcrProcessor(FakeSettings())
    tsv = "\n".join(
        [
            "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext",
            "5\t1\t1\t1\t1\t1\t144\t160\t80\t32\t92\tInvoice",
            "5\t1\t1\t1\t1\t2\t240\t160\t60\t32\t20\tnoise",
            "5\t1\t1\t1\t1\t3\t320\t160\t64\t32\t88\t5000",
        ]
    )

    spans = processor.parse_tsv(
        tsv,
        {"page_number": 1, "width": 320, "height": 220},
        (640, 440),
    )

    assert [span["text"] for span in spans] == ["Invoice", "5000"]
    assert spans[0]["bbox"] == [72.0, 80.0, 112.0, 96.0]
    assert spans[0]["source"] == "ocr"
    assert spans[0]["confidence"] == 0.92


def test_ocr_unavailable_when_disabled():
    class DisabledSettings(FakeSettings):
        ocr_enabled = False

    assert OcrProcessor(DisabledSettings()).available() is False


def test_edit_planner_routes_ocr_spans_to_image_reconstruction():
    plan = EditPlanner().plan_replace_text(
        {
            "text": "5000",
            "source": "ocr",
            "confidence": 0.9,
            "bbox": [72, 80, 112, 96],
            "font": {"size": 14, "is_subset": False},
        },
        "9000",
    )

    assert plan["strategy"] == "ocr_image_reconstruction"
    assert plan["label"] == "Smart edit"


def test_image_inpainter_samples_background_and_draws_text(tmp_path):
    output = tmp_path / "patched.pdf"
    document = fitz.open()
    page = document.new_page(width=200, height=120)
    page.draw_rect(fitz.Rect(0, 0, 200, 120), color=(0.5, 0.5, 0.5), fill=(0.5, 0.5, 0.5))

    result = ImageInpainter().apply(
        page,
        {
            "target": {"bbox": [40, 40, 90, 56], "baseline": 56},
            "replacement": {"text": "New", "font_size": 12, "font": "Helvetica", "color": "#111111"},
        },
    )
    document.save(output)
    document.close()

    assert result["method"] == "sampled_patch"
    assert all(0.4 <= channel <= 0.6 for channel in result["fill"])
    with fitz.open(output) as exported:
        assert "New" in exported[0].get_text()
