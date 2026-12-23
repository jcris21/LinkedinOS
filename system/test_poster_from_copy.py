"""Tests del puente copy.json -> caso del motor de pósters (sin navegador)."""
import copy
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(__file__))
import poster_from_copy as pfc  # noqa: E402

COPY_PATH = os.path.join(os.path.dirname(__file__), "..", "docs", "posts", "w1-mon", "copy.json")


def _real_copy():
    with open(COPY_PATH, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def cp():
    return _real_copy()


def test_split_step_with_colon():
    assert pfc.split_step("Vacío: no se pudo determinar") == ("Vacío", "no se pudo determinar")


def test_split_step_without_colon():
    assert pfc.split_step("Solo título") == ("Solo título", "")


def test_short_ref_extracts_author_year_and_arxiv_without_version():
    ref = ("Eser Kandogan et al. (2025). Orchestrating Agents and Data for Enterprise. "
           "arXiv:2504.08148v1")
    assert pfc.short_ref(ref) == "Kandogan et al. (2025). arXiv:2504.08148"


def test_short_ref_falls_back_to_original_when_unparseable():
    assert pfc.short_ref("algo raro") == "algo raro"


def test_build_case_es_cards_follow_steps(cp):
    case = pfc.build_case(cp, "es")
    cards = case["content"]["steps_flow"]
    assert [c["title"] for c in cards] == ["Confirmada", "Inferida", "Vacío", "Decisión humana"]
    assert case["signals"]["n_steps"] == 4
    assert case["content"]["title"] == "Lo que solo sabe Juan"


def test_build_case_en_uses_english_texts(cp):
    case = pfc.build_case(cp, "en")
    assert case["content"]["title"] == "What only Juan knows"
    assert case["content"]["steps_flow"][0]["title"] == "Confirmed"
    assert "Read the full analysis" in case["content"]["cta"]


def test_build_case_metrics_row_and_annotation(cp):
    content = pfc.build_case(cp, "es")["content"]
    assert [m["value"] for m in content["metrics_row"]] == ["490", "24", "3"]
    assert "sin auditoría externa" in content["annotation"]


def test_build_case_refs_are_short(cp):
    refs = pfc.build_case(cp, "es")["content"]["refs"]
    assert refs == ["Kandogan et al. (2025). arXiv:2504.08148",
                    "Macedo et al. (2026). arXiv:2605.18684"]


def test_build_case_does_not_mutate_input(cp):
    before = copy.deepcopy(cp)
    pfc.build_case(cp, "es")
    assert cp == before


def test_build_case_rejects_unknown_language(cp):
    with pytest.raises(ValueError):
        pfc.build_case(cp, "fr")


def test_validate_real_copy_has_no_problems(cp):
    assert pfc.validate(cp) == []


def test_validate_flags_unknown_claim_id(cp):
    cp["poster"]["steps"][0]["claim_ids"] = ["c99"]
    assert any("c99" in p for p in pfc.validate(cp))


def test_validate_flags_metric_not_in_evidence(cp):
    cp["poster"]["metrics"][0]["value"] = "999"
    assert any("999" in p for p in pfc.validate(cp))


def test_validate_flags_unapproved_copy(cp):
    cp["status"] = "borrador"
    assert any("aprobado" in p for p in pfc.validate(cp))


def test_propose_layout_composes_custom_for_this_post(cp):
    result = pfc.propose_layout(pfc.build_case(cp, "es"))
    assert result["needs_composition"] is True


def test_render_html_contains_poster_texts(cp):
    html = pfc.render_html(pfc.build_case(cp, "es"))
    for text in ("Lo que solo sabe Juan", "Confirmada", "490", "Kandogan"):
        assert text in html
