"""Tests del evaluador determinista de pósters (sin navegador)."""
import json
import os
import sys

import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import poster_eval as pe  # noqa: E402

COPY_PATH = os.path.join(os.path.dirname(__file__), "..", "docs", "posts", "w1-mon", "copy.json")


def el(text="hola mundo", font=16.0, color=(255, 255, 255), bg=(0, 0, 0), x=0, y=0, w=100, h=20,
       clipped=False, idx=0, ancestors=()):
    return {"idx": idx, "tag": "div", "text": text, "font_px": font, "color": color, "bg": bg,
            "rect": {"x": x, "y": y, "w": w, "h": h}, "clipped": clipped,
            "ancestors": list(ancestors)}


def test_contrast_ratio_black_on_white_is_21():
    assert pe.contrast_ratio((0, 0, 0), (255, 255, 255)) == pytest.approx(21.0)


def test_contrast_ratio_same_color_is_1():
    assert pe.contrast_ratio((10, 10, 10), (10, 10, 10)) == pytest.approx(1.0)


def test_font_below_hard_limit_fails():
    f = pe.check_font_size([el(font=8.0)])
    assert [x["severity"] for x in f] == ["fail"]


def test_font_between_limits_warns():
    f = pe.check_font_size([el(font=pe.MIN_FONT_WARN_PX - 0.5)])
    assert [x["severity"] for x in f] == ["warn"]


def test_font_ok_has_no_findings():
    assert pe.check_font_size([el(font=16)]) == []


def test_low_contrast_fails_and_mid_warns():
    low = pe.check_contrast([el(color=(100, 100, 100), bg=(110, 110, 110))])
    mid = pe.check_contrast([el(color=(100, 100, 100), bg=(0, 0, 0))])
    assert low[0]["severity"] == "fail"
    assert mid[0]["severity"] == "warn"


def test_good_contrast_has_no_findings():
    assert pe.check_contrast([el()]) == []


def test_clipped_element_fails():
    assert pe.check_clipping([el(clipped=True)], 1220, 1520)[0]["severity"] == "fail"


def test_element_outside_page_fails():
    out = el(x=1200, w=100)
    assert pe.check_clipping([out], 1220, 1520)[0]["severity"] == "fail"


def test_overlap_between_siblings_fails():
    a, b = el(idx=0, x=0, w=100), el(idx=1, x=50, w=100)
    assert pe.check_overlap([a, b])[0]["severity"] == "fail"


def test_overlap_ignores_ancestor_pairs():
    parent = el(idx=0, x=0, w=200)
    child = el(idx=1, x=10, w=50, ancestors=[0])
    assert pe.check_overlap([parent, child]) == []


def test_no_overlap_when_apart():
    assert pe.check_overlap([el(idx=0, x=0), el(idx=1, x=300)]) == []


def test_simplicity_warns_and_fails_by_word_count():
    warn = pe.check_simplicity([el(text=" ".join(["w"] * (pe.WORDS_WARN + 1)))])
    fail = pe.check_simplicity([el(text=" ".join(["w"] * (pe.WORDS_FAIL + 1)))])
    assert warn[0]["severity"] == "warn"
    assert fail[0]["severity"] == "fail"
    assert pe.check_simplicity([el(text="pocas palabras")]) == []


def test_dominant_color_picks_background_over_small_text():
    img = Image.new("RGB", (60, 20), (10, 20, 30))
    for x in range(5):
        for y in range(5):
            img.putpixel((x, y), (255, 255, 255))
    r, g, b = pe.dominant_color(img)
    assert abs(r - 10) < 20 and abs(g - 20) < 20 and abs(b - 30) < 20


@pytest.fixture
def cp():
    with open(COPY_PATH, encoding="utf-8") as f:
        return json.load(f)


def test_numbers_traceable_real_copy_has_no_findings(cp):
    assert pe.check_numbers_traceable(cp, "es") == []
    assert pe.check_numbers_traceable(cp, "en") == []


def test_numbers_traceable_flags_invented_figure(cp):
    cp["poster"]["subtitle"]["es"] = "Reduce 93% los errores"
    found = pe.check_numbers_traceable(cp, "es")
    assert found and found[0]["severity"] == "fail" and "93" in found[0]["detail"]


def test_verdict_levels():
    assert pe.verdict([]) == "aprobado_reglas"
    assert pe.verdict([{"severity": "warn"}]) == "revisar"
    assert pe.verdict([{"severity": "warn"}, {"severity": "fail"}]) == "reprobado"


def test_report_marks_pending_dimensions_honestly(cp):
    report = pe.build_report("w1-mon", "es", [el()], cp)
    dims = report["dimensions"]
    assert dims["claridad_visual"]["status"] == "revision_humana"
    assert dims["originalidad"]["status"] == "pendiente_memoria"
    assert dims["fidelidad_semantica"]["status"] == "pendiente_juez"
    assert report["verdict"] in ("aprobado_reglas", "revisar", "reprobado")
