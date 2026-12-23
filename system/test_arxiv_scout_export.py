"""Tests de la selección del scout v2 y de su export a pillar_papers (sin red)."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import arxiv_scout as scout  # noqa: E402
import pillar_papers  # noqa: E402

PILLAR = {"id": "P1", "week": 1, "label": "Agentes a producción", "pain_point": "x"}


def _ann(pid, score):
    return {"id": pid, "resumen_propio": "r", "angulo_novedad": "n",
            "fit": {"P1": {"score": score, "justificacion": "j"}}}


def test_select_chosen_prefers_qualified_papers():
    ann = {i: _ann(i, s) for i, s in (("a", 7), ("b", 5), ("c", 8))}
    chosen, qualified = scout.select_chosen(PILLAR, ann, threshold=6, top_n=2)
    assert [a["id"] for a in chosen] == ["c", "a"]
    assert len(qualified) == 2


def test_select_chosen_falls_back_to_best_below_threshold():
    ann = {i: _ann(i, s) for i, s in (("a", 3), ("b", 5))}
    chosen, qualified = scout.select_chosen(PILLAR, ann, threshold=6, top_n=1)
    assert [a["id"] for a in chosen] == ["b"]
    assert qualified == []


def test_export_matches_pillar_papers_contract():
    ann = {"a": _ann("a", 7)}
    entries = {"a": {"id": "a", "link": "http://arxiv.org/abs/2504.1v1", "title": "T",
                     "published": "2025-04-01", "authors": ["Ana Pérez"]}}
    chosen = {"P1": [a["id"] for a in scout.select_chosen(PILLAR, ann, 6, 3)[0]]}
    doc = pillar_papers.build_pillar_papers([PILLAR], chosen, entries, ann)
    assert doc["version"] == pillar_papers.SCHEMA_VERSION
    assert doc["pillars"][0]["papers"][0]["arxiv_id"] == "2504.1v1"
