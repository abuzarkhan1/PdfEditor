from app.utils.colors import hex_to_rgb_tuple, int_to_hex
from app.utils.font_utils import base14_font_for, normalize_font_name


def test_color_conversion():
    assert int_to_hex(0x112233) == "#112233"
    assert hex_to_rgb_tuple("#ffffff") == (1, 1, 1)


def test_font_normalization_and_base14_mapping():
    assert normalize_font_name("ABCDEE+Inter-Regular") == "Inter Regular"
    assert base14_font_for("Courier Prime") == "cour"
    assert base14_font_for("Times New Roman") == "tiro"
    assert base14_font_for("Inter Regular") == "helv"

