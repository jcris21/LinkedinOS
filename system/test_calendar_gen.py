"""Tests de calendar_gen y pillar_papers (datos sintéticos, sin red)."""
import copy
import datetime as dt
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calendar_gen as cg  # noqa: E402
import pillar_papers as pp_mod  # noqa: E402

START = dt.date(2027, 1, 4)  # lunes
TODAY = dt.date(2026, 12, 22)
PILLAR_IDS = ["P1", "P2", "P3", "P4"]


def _paper(pid):
    return {"id": pid, "arxiv_id": pid, "title": f"Paper {pid}", "link": f"http://arxiv.org/abs/{pid}",
            "published": "2026-05-01T00:00:00Z", "authors": ["Ana Pérez", "Luis Gómez"],
            "score": 8, "resumen_propio": "r"}


def make_pp(confirmed=True):
    return {
        "version": 1,
        "warnings": [],
        "pillars": [
            {"id": f"P{i}", "week": i, "label": f"Pilar {i}", "pain_point": f"dolor {i}",
             "confirmed": confirmed, "papers": [_paper(f"{i}a"), _paper(f"{i}b")]}
            for i in range(1, 5)
        ],
    }


def gen(pp=None, weeks=1, **kw):
    return cg.generate_calendar(pp or make_pp(), START, weeks=weeks, today=TODAY, **kw)


def paper_posts(cal):
    return [p for w in cal["weeks"] for p in w["posts"] if p["source_type"] == "paper"]


def ids(post):
    return [p["id"] for p in post["papers"]]


# --- estructura de la semana -----------------------------------------------------

def test_week_is_three_paper_posts_then_one_carousel_on_the_last_day():
    week = gen()["weeks"][0]
    posts = week["posts"]
    assert [p["weekday"] for p in posts] == ["mon", "wed", "fri", "sun"]
    assert [p["source_type"] for p in posts] == ["paper", "paper", "paper", "carrusel"]
    assert sorted(p["pillar"] for p in posts) == PILLAR_IDS
    assert posts[3]["pillar"] == week["omitted_pillar"]
    assert [p["pillar"] for p in posts[:3]] == week["paper_pillars"]
    assert posts[3]["carousel_brief"] == "por_definir" and posts[3]["papers"] == []


def test_dates_follow_weekdays_and_weeks():
    cal = gen(weeks=2)
    assert [p["date"] for p in cal["weeks"][0]["posts"]] == [
        "2027-01-04", "2027-01-06", "2027-01-08", "2027-01-10"]
    assert cal["weeks"][1]["start"] == "2027-01-11"


def test_start_is_normalized_to_monday_and_seed_defaults_to_it():
    cal = cg.generate_calendar(make_pp(), dt.date(2027, 1, 6), weeks=1, today=TODAY)
    assert cal["start_date"] == "2027-01-04" and cal["seed"] == "2027-01-04"
    assert cal["pilot_weeks"] == 4


def test_days_must_match_pillar_count():
    with pytest.raises(ValueError, match="un post por pilar"):
        gen(days=("mon", "tue", "wed"))


def test_parse_days_validates_and_sorts():
    assert cg.parse_days("fri, mon,wed,sun") == ("mon", "wed", "fri", "sun")
    for bad in ("mon,mon,tue,wed", "lunes,tue", ""):
        with pytest.raises(ValueError):
            cg.parse_days(bad)


# --- sorteo balanceado y reproducible ---------------------------------------------

def test_each_pillar_misses_paper_exactly_once_in_four_weeks():
    cal = gen(weeks=4)
    assert sorted(w["omitted_pillar"] for w in cal["weeks"]) == PILLAR_IDS
    counts = {pid: sum(p["pillar"] == pid for p in paper_posts(cal)) for pid in PILLAR_IDS}
    assert counts == {pid: 3 for pid in PILLAR_IDS}


def test_draw_is_reproducible_by_seed_and_varies_across_seeds():
    assert gen(weeks=4, seed="x") == gen(weeks=4, seed="x")
    sequences = {tuple(w["omitted_pillar"] for w in gen(weeks=4, seed=s)["weeks"])
                 for s in "abcdefgh"}
    assert len(sequences) > 1
    assert all(sorted(seq) == PILLAR_IDS for seq in sequences)


def test_draw_does_not_depend_on_how_many_weeks_are_generated():
    full = gen(weeks=4, seed="s")
    only_first = gen(weeks=1, seed="s")
    assert only_first["weeks"][0]["omitted_pillar"] == full["weeks"][0]["omitted_pillar"]
    assert only_first["weeks"][0]["paper_pillars"] == full["weeks"][0]["paper_pillars"]


# --- papers por post -----------------------------------------------------------------

def test_paper_post_uses_all_available_papers_of_its_pillar():
    pp = make_pp()
    pp["pillars"][0]["papers"].append(_paper("1c"))
    first_p1 = next(p for p in paper_posts(gen(pp, weeks=4)) if p["pillar"] == "P1")
    assert ids(first_p1) == ["1a", "1b", "1c"] and first_p1["status"] == "planificado"


def test_posts_without_enough_papers_are_pending_not_errors():
    cal = gen(weeks=4)
    posts = paper_posts(cal)
    planned = [p for p in posts if p["status"] == "planificado"]
    pending = [p for p in posts if p["status"] == "pendiente_papers"]
    assert len(planned) == 4 and len(pending) == 8
    assert all(p["papers"] == [] and p["papers_missing"] == 2 for p in pending)
    assert sum(w["type"] == "papers_insuficientes" for w in cal["warnings"]) == 8


def test_a_paper_is_used_in_only_one_post_even_if_in_two_pillars():
    pp = make_pp()
    pp["pillars"][2]["papers"] = [_paper("2b"), _paper("3b")]  # P3 comparte "2b" con P2
    seed = next(s for s in map(str, range(200))
                if cg.omitted_pillar(s, PILLAR_IDS, 1) in ("P1", "P4"))
    cal = gen(pp, seed=seed)
    week = cal["weeks"][0]
    by_pillar = {p["pillar"]: p for p in week["posts"]}
    first = next(pid for pid in week["paper_pillars"] if pid in ("P2", "P3"))
    second = "P3" if first == "P2" else "P2"
    assert "2b" in ids(by_pillar[first]) and "2b" not in ids(by_pillar[second])
    assert by_pillar[first]["status"] == "planificado"
    assert by_pillar[second]["status"] == "pendiente_papers" and by_pillar[second]["papers_missing"] == 1
    assert any(w["type"] == "paper_ya_usado" and w["paper_id"] == "2b" and w["pillar"] == second
               for w in cal["warnings"])
    all_ids = [i for p in paper_posts(cal) for i in ids(p)]
    assert len(all_ids) == len(set(all_ids))


# --- avisos --------------------------------------------------------------------------

def test_unconfirmed_warnings_are_per_paper_post_not_for_the_carousel():
    cal = gen(make_pp(confirmed=False))
    flagged = sorted(w["pillar"] for w in cal["warnings"] if w["type"] == "papers_sin_confirmar")
    assert flagged == sorted(cal["weeks"][0]["paper_pillars"])
    assert cal["weeks"][0]["omitted_pillar"] not in flagged


def test_scout_warnings_are_carried_over_except_the_accepted_shared_paper_one():
    pp = make_pp()
    pp["warnings"] = [{"type": "otro_aviso", "x": 1},
                      {"type": "paper_en_varios_pilares", "paper_id": "x", "pillars": ["P2", "P3"]}]
    types = [w["type"] for w in gen(pp)["warnings"]]
    assert "otro_aviso" in types and "paper_en_varios_pilares" not in types


# --- actualizar / agregar semanas ------------------------------------------------------

def test_update_week_changes_only_that_week_and_does_not_mutate_the_input():
    pp = make_pp()
    cal = gen(pp, weeks=2)
    cal["weeks"][0]["posts"][3]["status"] = "aprobado"
    snapshot = copy.deepcopy(cal)
    updated = cg.update_week(cal, 2, pp, today=dt.date(2027, 1, 10))
    assert updated["weeks"][0] == snapshot["weeks"][0]
    assert cal == snapshot


def test_update_week_appends_the_next_week_only():
    pp = make_pp()
    cal = gen(pp, weeks=1, seed="s")
    two = cg.update_week(cal, 2, pp, today=TODAY)
    assert [w["week"] for w in two["weeks"]] == [1, 2]
    assert two["weeks"][0] == cal["weeks"][0]
    assert two["weeks"][1]["omitted_pillar"] != two["weeks"][0]["omitted_pillar"]
    assert two["weeks"][1]["start"] == "2027-01-11"
    with pytest.raises(ValueError, match="solo se puede agregar la siguiente"):
        cg.update_week(cal, 3, pp)


def test_update_week_keeps_papers_unique_across_weeks():
    pp = make_pp()
    cal = cg.update_week(gen(pp, weeks=2), 1, pp, today=TODAY)
    all_ids = [i for p in paper_posts(cal) for i in ids(p)]
    assert len(all_ids) == len(set(all_ids))


def test_update_week_refuses_published_weeks_unless_forced():
    pp = make_pp()
    cal = gen(pp)
    next(p for p in cal["weeks"][0]["posts"] if p["source_type"] == "paper")["status"] = "publicado"
    with pytest.raises(ValueError, match="ya publicados"):
        cg.update_week(cal, 1, pp)
    forced = cg.update_week(cal, 1, pp, force=True)
    assert all(p["status"] != "publicado" for p in forced["weeks"][0]["posts"])


# --- validación ----------------------------------------------------------------------------

def test_validate_rejects_a_paper_in_two_posts():
    pp = make_pp()
    cal = gen(pp, weeks=2)
    first, second = paper_posts(cal)[0], paper_posts(cal)[3]
    second["papers"] = second["papers"] + [first["papers"][0]]
    with pytest.raises(ValueError, match="repetidos"):
        cg.validate_calendar(cal, pp)


def test_validate_rejects_carousel_not_matching_the_omitted_pillar():
    pp = make_pp()
    cal = gen(pp)
    cal["weeks"][0]["omitted_pillar"] = next(
        pid for pid in PILLAR_IDS if pid != cal["weeks"][0]["omitted_pillar"])
    with pytest.raises(ValueError, match="carrusel debe ser del pilar sin paper"):
        cg.validate_calendar(cal, pp)


def test_validate_rejects_a_planned_paper_post_with_fewer_than_two_papers():
    pp = make_pp()
    cal = gen(pp)
    post = paper_posts(cal)[0]
    post["papers"] = post["papers"][:1]
    with pytest.raises(ValueError, match="necesita 2\\+ papers"):
        cg.validate_calendar(cal, pp)


# --- salida y CLI ----------------------------------------------------------------------------

def test_markdown_shows_seed_pending_and_the_carousel_pillar():
    md = cg.render_markdown(gen(weeks=4, seed="semilla-x"))
    assert "semilla `semilla-x`" in md and "(va en carrusel)" in md
    assert "⚠ faltan 2 paper(s)" in md and "por_definir" in md and "solo planificación" in md


def _write_pp(tmp_path, pp):
    path = tmp_path / "pillar_papers.json"
    path.write_text(json.dumps(pp), encoding="utf-8")
    return str(path)


def test_cli_generate_one_week_then_append_the_next(tmp_path):
    papers = _write_pp(tmp_path, make_pp())
    out = str(tmp_path / "cal")
    cal = cg.main(["--start", "2027-01-04", "--weeks", "1", "--papers", papers, "--out-dir", out])
    assert len(cal["weeks"]) == 1
    assert os.path.exists(os.path.join(out, "calendar.json"))
    assert os.path.exists(os.path.join(out, "calendar.md"))
    with pytest.raises(SystemExit):
        cg.main(["--start", "2027-01-04", "--papers", papers, "--out-dir", out])
    cal = cg.main(["--update-week", "2", "--papers", papers, "--out-dir", out])
    assert [w["week"] for w in cal["weeks"]] == [1, 2]


def test_cli_render_only_picks_up_hand_edited_json(tmp_path):
    papers = _write_pp(tmp_path, make_pp())
    out = str(tmp_path / "cal")
    cg.main(["--start", "2027-01-04", "--weeks", "1", "--papers", papers, "--out-dir", out])
    json_path = os.path.join(out, "calendar.json")
    with open(json_path, encoding="utf-8") as f:
        cal = json.load(f)
    cal["weeks"][0]["posts"][3]["carousel_brief"] = "Carrusel: 5 señales de un piloto que no escala"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(cal, f, ensure_ascii=False)
    cg.main(["--render-only", "--papers", papers, "--out-dir", out])
    with open(os.path.join(out, "calendar.md"), encoding="utf-8") as f:
        assert "5 señales de un piloto" in f.read()
    cal["weeks"][0]["posts"][3]["pillar"] = cal["weeks"][0]["posts"][0]["pillar"]
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(cal, f, ensure_ascii=False)
    with pytest.raises(ValueError, match="un post por pilar"):
        cg.main(["--render-only", "--papers", papers, "--out-dir", out])


def test_cli_requires_start_when_generating(tmp_path):
    with pytest.raises(SystemExit):
        cg.main(["--papers", _write_pp(tmp_path, make_pp()), "--out-dir", str(tmp_path / "c")])


def test_load_calendar_rejects_an_older_schema_version(tmp_path):
    (tmp_path / "calendar.json").write_text(json.dumps({"version": 1}), encoding="utf-8")
    with pytest.raises(RuntimeError, match="otra versión"):
        cg.load_calendar(str(tmp_path))


# --- pillar_papers -------------------------------------------------------------------------

def _entries_and_annotations():
    entries = {f"http://arxiv.org/abs/{i}v1": {
        "id": f"http://arxiv.org/abs/{i}v1", "title": f"T{i}", "link": f"http://arxiv.org/abs/{i}v1",
        "published": "2026-03-02T10:00:00Z", "authors": ["A", "B"], "summary": "s"} for i in "abc"}
    ann = {pid: {"id": pid, "resumen_propio": "r",
                 "fit": {"P1": {"score": 8}, "P2": {"score": 7}}} for pid in entries}
    return entries, ann


PILLARS = [{"id": "P1", "week": 1, "label": "L1", "pain_point": "d1"},
           {"id": "P2", "week": 2, "label": "L2", "pain_point": "d2"}]


def test_build_pillar_papers_flags_shared_and_empty_pillars():
    entries, ann = _entries_and_annotations()
    ids_ = list(entries)
    data = pp_mod.build_pillar_papers(PILLARS, {"P1": ids_[:2], "P2": [ids_[1]]}, entries, ann)
    assert [p["arxiv_id"] for p in data["pillars"][0]["papers"]] == ["av1", "bv1"]
    assert {"type": "paper_en_varios_pilares", "paper_id": ids_[1], "pillars": ["P1", "P2"]} in data["warnings"]
    empty = pp_mod.build_pillar_papers(PILLARS, {"P1": ids_[:1]}, entries, ann)
    assert {"type": "pilar_sin_papers", "pillar": "P2"} in empty["warnings"]


def test_confirmed_survives_only_if_pillar_papers_unchanged():
    entries, ann = _entries_and_annotations()
    ids_ = list(entries)
    first = pp_mod.build_pillar_papers(PILLARS, {"P1": ids_[:2], "P2": [ids_[2]]}, entries, ann)
    assert not first["pillars"][0]["confirmed"]
    confirmed = copy.deepcopy(first)
    for p in confirmed["pillars"]:
        p["confirmed"] = True
    again = pp_mod.build_pillar_papers(PILLARS, {"P1": ids_[:2], "P2": [ids_[0]]}, entries, ann,
                                       previous=confirmed)
    assert again["pillars"][0]["confirmed"] is True
    assert again["pillars"][1]["confirmed"] is False


def test_load_rejects_missing_and_wrong_version(tmp_path):
    with pytest.raises(RuntimeError, match="No existe"):
        pp_mod.load_pillar_papers(str(tmp_path / "nope.json"))
    assert pp_mod.load_pillar_papers(str(tmp_path / "nope.json"), missing_ok=True) is None
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"version": 99}), encoding="utf-8")
    with pytest.raises(RuntimeError, match="version"):
        pp_mod.load_pillar_papers(str(bad))
