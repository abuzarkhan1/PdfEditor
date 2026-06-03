from app.pdf_engine.hit_tester import HitTester


def test_hit_tester_selects_exact_span():
    page = {
        "spans": [
            {
                "id": "span_1",
                "text": "5000",
                "bbox": [100, 100, 140, 116],
                "font": {"normalized_name": "Helvetica", "size": 12, "weight": "regular", "style": "normal"},
                "color": "#111111",
                "baseline": 113,
            }
        ]
    }

    result = HitTester().hit_test(page, 120, 108)

    assert result["selected"] is True
    assert result["span_id"] == "span_1"
    assert result["text"] == "5000"


def test_hit_tester_supports_word_line_and_block_modes():
    page = {
        "blocks": [
            {
                "id": "block_1",
                "type": "text",
                "text": "Invoice 5000",
                "bbox": [70, 88, 150, 104],
                "font": {"normalized_name": "Helvetica", "size": 12, "weight": "regular", "style": "normal"},
                "color": "#111111",
                "baseline": 101,
                "lines": [
                    {
                        "id": "line_1",
                        "text": "Invoice 5000",
                        "bbox": [70, 88, 150, 104],
                        "font": {"normalized_name": "Helvetica", "size": 12, "weight": "regular", "style": "normal"},
                        "color": "#111111",
                        "baseline": 101,
                        "words": [
                            {
                                "id": "word_1",
                                "text": "Invoice",
                                "bbox": [70, 88, 112, 104],
                                "font": {"normalized_name": "Helvetica", "size": 12, "weight": "regular", "style": "normal"},
                                "color": "#111111",
                                "baseline": 101,
                            },
                            {
                                "id": "word_2",
                                "text": "5000",
                                "bbox": [116, 88, 150, 104],
                                "font": {"normalized_name": "Helvetica", "size": 12, "weight": "regular", "style": "normal"},
                                "color": "#111111",
                                "baseline": 101,
                            },
                        ],
                        "spans": [],
                    }
                ],
            }
        ],
        "words": [
            {
                "id": "word_1",
                "text": "Invoice",
                "bbox": [70, 88, 112, 104],
                "font": {"normalized_name": "Helvetica", "size": 12, "weight": "regular", "style": "normal"},
                "color": "#111111",
                "baseline": 101,
            },
            {
                "id": "word_2",
                "text": "5000",
                "bbox": [116, 88, 150, 104],
                "font": {"normalized_name": "Helvetica", "size": 12, "weight": "regular", "style": "normal"},
                "color": "#111111",
                "baseline": 101,
            },
        ],
    }

    word = HitTester().hit_test(page, 124, 96, selection_mode="word")
    line = HitTester().hit_test(page, 124, 96, selection_mode="line")
    block = HitTester().hit_test(page, 124, 96, selection_mode="block")

    assert word["selection_type"] == "word"
    assert word["span_id"] == "word_2"
    assert word["text"] == "5000"
    assert line["selection_type"] == "line"
    assert line["span_id"] == "line_1"
    assert line["text"] == "Invoice 5000"
    assert block["selection_type"] == "block"
    assert block["span_id"] == "block_1"
