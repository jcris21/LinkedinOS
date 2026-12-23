"""
pillar_papers.py — contrato de datos entre el arXiv scout y todo lo que va
río abajo (generación del post final, calendario).

`docs/research_briefs/pillar_papers.json` lista, por pilar, TODOS los papers
pre-elegidos por el scout (top_n_per_pillar). Es la única fuente de papers para
el post de cada pilar y para el calendario: nada río abajo debe releer los
briefs en markdown ni elegir papers por su cuenta.

Cada pilar lleva `confirmed` (false por defecto): la revisión humana de que
esos papers sirven de verdad para el pilar. Se conserva entre corridas del
scout solo si los papers del pilar no cambiaron.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PATH = os.path.join(HERE, "..", "docs", "research_briefs", "pillar_papers.json")

SCHEMA_VERSION = 1
_ARXIV_ID_RE = re.compile(r"abs/(.+)$")


def arxiv_short_id(link):
    m = _ARXIV_ID_RE.search(link or "")
    return m.group(1) if m else (link or "")


def _paper_record(entry, annotation, pillar_id):
    fit = annotation["fit"][pillar_id]
    return {
        "id": entry["id"],
        "arxiv_id": arxiv_short_id(entry.get("link") or entry["id"]),
        "title": entry["title"],
        "link": entry.get("link") or entry["id"],
        "published": entry.get("published", ""),
        "authors": list(entry.get("authors", [])),
        "score": fit["score"],
        "resumen_propio": annotation.get("resumen_propio", ""),
    }


def _find_warnings(pillars):
    warnings = []
    pillars_by_paper = {}
    for p in pillars:
        if not p["papers"]:
            warnings.append({"type": "pilar_sin_papers", "pillar": p["id"]})
        for paper in p["papers"]:
            pillars_by_paper.setdefault(paper["id"], []).append(p["id"])
    for paper_id, pids in pillars_by_paper.items():
        if len(pids) > 1:
            warnings.append(
                {"type": "paper_en_varios_pilares", "paper_id": paper_id, "pillars": pids}
            )
    return warnings


def build_pillar_papers(pillars, chosen_by_pillar, entries_by_id, annotations, previous=None):
    """Arma el documento nuevo (sin mutar nada). `previous` es el documento
    anterior: sirve para conservar `confirmed` de los pilares sin cambios."""
    prev_by_id = {p["id"]: p for p in (previous or {}).get("pillars", [])}
    out = []
    for pillar in pillars:
        ids = chosen_by_pillar.get(pillar["id"], [])
        papers = [_paper_record(entries_by_id[i], annotations[i], pillar["id"]) for i in ids]
        prev = prev_by_id.get(pillar["id"])
        unchanged = bool(prev) and [p["id"] for p in prev["papers"]] == ids
        out.append({
            "id": pillar["id"],
            "week": pillar["week"],
            "label": pillar["label"],
            "pain_point": pillar["pain_point"],
            "confirmed": bool(unchanged and prev.get("confirmed")),
            "papers": papers,
        })
    return {"version": SCHEMA_VERSION, "pillars": out, "warnings": _find_warnings(out)}


def save_pillar_papers(data, path=DEFAULT_PATH):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_pillar_papers(path=DEFAULT_PATH, missing_ok=False):
    if not os.path.exists(path):
        if missing_ok:
            return None
        raise RuntimeError(
            f"No existe {path}: corré system/arxiv_scout.py (o --rerank-only) para generarlo."
        )
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if data.get("version") != SCHEMA_VERSION:
        raise RuntimeError(
            f"{path} tiene version {data.get('version')!r}; se esperaba {SCHEMA_VERSION}."
        )
    return data


def format_refs(pillar):
    """Referencias de TODOS los papers de un pilar, listas para el pie del post."""
    refs = []
    for p in pillar["papers"]:
        authors = p["authors"]
        who = authors[0] + (" et al." if len(authors) > 1 else "") if authors else "s/a"
        year = (p.get("published") or "")[:4] or "s/f"
        refs.append(f"{who} ({year}). {p['title']}. arXiv:{p['arxiv_id']}")
    return refs
