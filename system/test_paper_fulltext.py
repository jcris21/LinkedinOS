"""Tests de paper_fulltext (HTML sintético con estructura LaTeXML, sin red)."""
import datetime as dt
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_fulltext as pf  # noqa: E402

TODAY = dt.date(2027, 1, 4)

HTML = """
<html><body><article>
<h1 class="ltx_title ltx_title_document">Un Paper de Prueba</h1>
<div class="ltx_abstract"><h6 class="ltx_title ltx_title_abstract">Abstract</h6>
<p class="ltx_p">Proponemos un sistema que reduce errores.</p></div>
<section class="ltx_section"><h2 class="ltx_title ltx_title_section">I Introduction</h2>
<div class="ltx_para"><p class="ltx_p">Los agentes fallan en producción. Con <math alttext="n=5">x</math> agentes.</p></div>
<section class="ltx_subsection"><h3 class="ltx_title ltx_title_subsection">I-A Motivación</h3>
<div class="ltx_para"><p class="ltx_p">Texto de la subsección.</p></div></section>
</section>
<section class="ltx_section"><h2 class="ltx_title ltx_title_section">II Results</h2>
<div class="ltx_para"><p class="ltx_p">La tasa de error baja de 12% a 4%.</p></div>
<figure><table class="ltx_tabular"><tr><td><p class="ltx_p">CELDA-RUIDO</p></td></tr></table>
<figcaption>Table 1: Error por método.</figcaption></figure>
</section>
<section class="ltx_section"><h2 class="ltx_title ltx_title_section">III Limitations</h2>
<div class="ltx_para"><p class="ltx_p">Solo probamos con un dominio.</p></div></section>
<section class="ltx_bibliography"><h2 class="ltx_title">References</h2>
<p class="ltx_p">REFERENCIA-RUIDO</p></section>
</article></body></html>
"""


def http_ok(html=HTML, ctype="text/html; charset=utf-8"):
    calls = []

    def get(url):
        calls.append(url)
        return 200, ctype, html.encode("utf-8")
    get.calls = calls
    return get


# --- parseo HTML ------------------------------------------------------------------

def test_parse_html_extracts_title_abstract_and_ordered_sections():
    doc = pf.parse_html(HTML)
    assert doc["title"] == "Un Paper de Prueba"
    assert doc["abstract"] == "Proponemos un sistema que reduce errores."
    assert [s["heading"] for s in doc["sections"]] == [
        "I Introduction", "II Results", "III Limitations"]


def test_parse_html_keeps_subsections_math_and_captions_but_drops_noise():
    text = "\n".join(s["text"] for s in pf.parse_html(HTML)["sections"])
    assert "I-A Motivación" in text and "Texto de la subsección." in text
    assert "n=5" in text                                   # math -> alttext
    assert "Table 1: Error por método." in text            # pie de tabla/figura
    assert "CELDA-RUIDO" not in text and "REFERENCIA-RUIDO" not in text


# --- texto plano (PDF) --------------------------------------------------------------

def test_split_plain_text_finds_headings_and_drops_references():
    raw = ("Titulo\nAbstract\nResumen aquí\n1 Introduction\nTexto uno\n"
           "2 Results\nTexto dos\nReferences\n[1] Alguien\n")
    secs = pf.split_plain_text(raw)
    assert [s["heading"] for s in secs] == ["Abstract", "1 Introduction", "2 Results"]
    assert "Alguien" not in " ".join(s["text"] for s in secs)


def test_split_plain_text_without_headings_returns_one_section():
    secs = pf.split_plain_text("solo un bloque de texto sin encabezados")
    assert len(secs) == 1 and secs[0]["heading"] == "Texto completo"


# --- fetch + caché --------------------------------------------------------------------

def test_fetch_uses_html_writes_cache_and_second_call_hits_cache(tmp_path):
    get = http_ok()
    rec = pf.fetch("2504.08148v1", str(tmp_path), http_get=get, sleep_fn=lambda s: None,
                   today=TODAY)
    assert rec["source"] == "html" and rec["arxiv_id"] == "2504.08148v1"
    assert rec["fetched_on"] == "2027-01-04" and rec["chars"] > 0
    assert len(get.calls) == 1 and get.calls[0].endswith("/html/2504.08148v1")
    assert os.path.exists(tmp_path / "2504.08148v1.json")
    again = pf.fetch("2504.08148v1", str(tmp_path), http_get=get, sleep_fn=lambda s: None)
    assert again == rec and len(get.calls) == 1            # no volvió a la red


def test_fetch_falls_back_to_pdf_when_html_is_missing(tmp_path):
    seen = []

    def get(url):
        seen.append(url)
        return (404, "text/html", b"") if "/html/" in url else (200, "application/pdf", b"%PDF")

    rec = pf.fetch("2504.08148v1", str(tmp_path), http_get=get, sleep_fn=lambda s: None,
                   pdf_text_fn=lambda data: "Abstract\nr\n1 Introduction\n" + "texto " * 800)
    assert rec["source"] == "pdf" and any("/pdf/" in u for u in seen)
    assert rec["sections"][0]["heading"] == "Abstract"


def test_fetch_flags_short_text(tmp_path):
    rec = pf.fetch("2504.08148v1", str(tmp_path), http_get=http_ok(), sleep_fn=lambda s: None)
    assert "texto_corto" in rec["warnings"]               # el HTML de prueba es mínimo


def test_fetch_raises_when_html_and_pdf_both_fail(tmp_path):
    def get(url):
        return 503, "text/html", b""
    with pytest.raises(RuntimeError, match="No se pudo obtener"):
        pf.fetch("2504.08148v1", str(tmp_path), http_get=get, sleep_fn=lambda s: None,
                 pdf_text_fn=lambda d: "")


def test_fetch_waits_only_before_a_network_call(tmp_path):
    waits = []
    pf.fetch("2504.08148v1", str(tmp_path), http_get=http_ok(), sleep_fn=waits.append)
    pf.fetch("2504.08148v1", str(tmp_path), http_get=http_ok(), sleep_fn=waits.append)
    assert len(waits) == 1                                 # la 2.ª salió de caché


@pytest.mark.parametrize("bad", ["../etc/passwd", "2504.08148v1/../x", "abc", "", "2504.08148 v1"])
def test_invalid_arxiv_ids_are_rejected(tmp_path, bad):
    with pytest.raises(ValueError, match="arxiv_id"):
        pf.fetch(bad, str(tmp_path), http_get=http_ok(), sleep_fn=lambda s: None)


def test_load_cache_rejects_wrong_version(tmp_path):
    (tmp_path / "2504.08148v1.json").write_text(json.dumps({"version": 99}), encoding="utf-8")
    with pytest.raises(RuntimeError, match="versión"):
        pf.load_cached("2504.08148v1", str(tmp_path))


# --- slots del calendario ----------------------------------------------------------------

def _calendar():
    paper = {"id": "http://arxiv.org/abs/2504.08148v1", "arxiv_id": "2504.08148v1",
             "title": "T", "link": "L"}
    return {"weeks": [{"week": 1, "posts": [
        {"id": "w1-mon", "source_type": "paper", "status": "planificado", "papers": [paper, paper]},
        {"id": "w1-wed", "source_type": "paper", "status": "pendiente_papers", "papers": [paper]},
        {"id": "w1-sun", "source_type": "carrusel", "status": "planificado", "papers": []},
    ]}]}


def test_slot_papers_returns_arxiv_ids_of_a_paper_slot():
    assert pf.slot_papers(_calendar(), "w1-mon") == ["2504.08148v1"]  # sin duplicados


@pytest.mark.parametrize("post_id,msg", [("w1-wed", "pendiente_papers"),
                                         ("w1-sun", "paper"), ("w9-mon", "No existe")])
def test_slot_papers_rejects_non_paper_pending_and_unknown(post_id, msg):
    with pytest.raises(ValueError, match=msg):
        pf.slot_papers(_calendar(), post_id)


# --- verificación de citas del digest -------------------------------------------------------

def _cached(tmp_path):
    pf.fetch("2504.08148v1", str(tmp_path), http_get=http_ok(), sleep_fn=lambda s: None)


def _digest(**over):
    item = {"text": "baja el error", "quote": "La tasa de error baja de 12% a 4%.",
            "section": "II Results"}
    item.update(over)
    return {"papers": [{"arxiv_id": "2504.08148v1", "findings": [item],
                        "numbers": [], "limits": []}]}


def test_verify_digest_accepts_literal_quotes_ignoring_whitespace_and_case(tmp_path):
    _cached(tmp_path)
    assert pf.verify_digest(_digest(quote="la tasa de  ERROR baja de 12% a 4%."),
                            str(tmp_path)) == []


def test_verify_digest_flags_invented_empty_and_uncached(tmp_path):
    _cached(tmp_path)
    invented = pf.verify_digest(_digest(quote="El error baja de 12% a 1%."), str(tmp_path))
    assert len(invented) == 1 and "no aparece" in invented[0]
    assert "sin cita" in pf.verify_digest(_digest(quote=""), str(tmp_path))[0]
    other = _digest()
    other["papers"][0]["arxiv_id"] = "2605.18684v1"
    assert "sin texto completo" in pf.verify_digest(other, str(tmp_path))[0]


def test_cli_verify_exits_nonzero_on_problems(tmp_path):
    _cached(tmp_path)
    good, bad = tmp_path / "good.json", tmp_path / "bad.json"
    good.write_text(json.dumps(_digest()), encoding="utf-8")
    bad.write_text(json.dumps(_digest(quote="inventado")), encoding="utf-8")
    assert pf.main(["--verify", str(good), "--cache-dir", str(tmp_path)]) == []
    with pytest.raises(SystemExit) as exc:
        pf.main(["--verify", str(bad), "--cache-dir", str(tmp_path)])
    assert exc.value.code == 1


# --- CLI ------------------------------------------------------------------------------------

def test_cli_post_fetches_all_papers_of_the_slot(tmp_path):
    cal = tmp_path / "calendar.json"
    cal.write_text(json.dumps(_calendar()), encoding="utf-8")
    cache = tmp_path / "ft"
    recs = pf.main(["--post", "w1-mon", "--calendar", str(cal), "--cache-dir", str(cache)],
                   http_get=http_ok(), sleep_fn=lambda s: None)
    assert [r["arxiv_id"] for r in recs] == ["2504.08148v1"]
    assert (cache / "2504.08148v1.json").exists()


def test_cli_requires_post_or_ids(tmp_path):
    with pytest.raises(SystemExit):
        pf.main(["--cache-dir", str(tmp_path)], http_get=http_ok(), sleep_fn=lambda s: None)
