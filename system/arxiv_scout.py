#!/usr/bin/env python3
"""
arxiv_scout.py — extensión de B1 (linkedin-trend-scout): arXiv paper scout.

Fetches candidatos de arXiv via la API oficial (export.arxiv.org/api/query, NO
la UI de arxiv.org/search — esa ruta bloquea fetch programático por robots.txt),
los puntúa contra 4 criterios explícitos/auditables, y escribe un research brief
en markdown por semana. 100% automático y sin n8n: todo el scoring es basado en
reglas (regex/keyword matching), no una llamada a un LLM, para que el criterio
quede siempre inspeccionable — ver docs/linkedin-trend-scout-arxiv-architecture.md.

IMPORTANTE: este script necesita salir a internet real (export.arxiv.org). El
sandbox de Claude Code donde se escribió este archivo NO tiene ese acceso (su
allowlist de red no incluye arxiv.org) — correrlo desde tu propia máquina / VM /
cron, no desde ese container.

Uso:
  python3 arxiv_scout.py --week 1
  python3 arxiv_scout.py --all
  python3 arxiv_scout.py --week 2 --days 21 --top 3
"""
import argparse
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

ATOM_NS = "{http://www.w3.org/2005/Atom}"

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(HERE, "arxiv_scout_config.json")
SEEN_PATH = os.path.join(HERE, "arxiv_seen.json")
CACHE_DIR = os.path.join(HERE, "..", "docs", "research_briefs")

# --- Criterios de scoring (ver sección 3 de la arquitectura) ---------------

NOVELTY_PHRASES = [
    "unlike prior", "unlike previous", "in contrast", "contrary to", "counter to",
    "surprisingly", "we find that", "reveals that", "challenges the",
    "for the first time", "despite", "contradicts", "overturns",
]
PRACTITIONER_PHRASES = [
    "production", "deployed", "real-world", "benchmark", "evaluation",
    "cost", "latency", "throughput", "roi", "productivity", "reliability",
]
SURVEY_MARKERS = ["survey", "a review of", "an overview of", "systematic review"]
NUMBER_RE = re.compile(r"\b\d{1,3}(\.\d+)?\s?(%|percent|x faster|x speedup|times)\b", re.I)


def load_config():
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return json.load(f)


def load_seen():
    if os.path.exists(SEEN_PATH):
        with open(SEEN_PATH, encoding="utf-8") as f:
            return set(json.load(f))
    return set()


def save_seen(seen):
    with open(SEEN_PATH, "w", encoding="utf-8") as f:
        json.dump(sorted(seen), f, indent=2, ensure_ascii=False)


def fetch_arxiv(search_query, max_results=100, retries=3, timeout=20):
    params = {
        "search_query": search_query,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
        "start": "0",
        "max_results": str(max_results),
    }
    url = "http://export.arxiv.org/api/query?" + urllib.parse.urlencode(params)
    last_err = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as resp:
                return resp.read()
        except (urllib.error.URLError, TimeoutError) as e:
            last_err = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(
        f"No se pudo contactar export.arxiv.org tras {retries} intentos: {last_err}. "
        "¿Estás corriendo esto desde un entorno con salida a internet real?"
    )


def parse_entries(xml_bytes):
    root = ET.fromstring(xml_bytes)
    entries = []
    for entry in root.findall(f"{ATOM_NS}entry"):
        arxiv_id = (entry.findtext(f"{ATOM_NS}id", default="") or "").strip()
        title = " ".join((entry.findtext(f"{ATOM_NS}title", default="") or "").split())
        summary = " ".join((entry.findtext(f"{ATOM_NS}summary", default="") or "").split())
        published = entry.findtext(f"{ATOM_NS}published", default="") or ""
        authors = [
            (a.findtext(f"{ATOM_NS}name", default="") or "").strip()
            for a in entry.findall(f"{ATOM_NS}author")
        ]
        categories = [c.get("term") for c in entry.findall(f"{ATOM_NS}category")]
        link = next(
            (l.get("href") for l in entry.findall(f"{ATOM_NS}link") if l.get("type") == "text/html"),
            arxiv_id,
        )
        entries.append({
            "id": arxiv_id, "title": title, "summary": summary,
            "published": published, "authors": authors,
            "categories": categories, "link": link,
        })
    return entries


def is_fresh(published_str, days):
    try:
        pub = datetime.strptime(published_str, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return True  # fecha no parseable -> no descartar solo por esto
    return (datetime.now(timezone.utc) - pub) <= timedelta(days=days)


def count_hits(text, phrases):
    text = text.lower()
    return sum(1 for p in phrases if p in text)


def score_candidate(entry, pillar_keywords):
    text = f"{entry['title']} {entry['summary']}".lower()

    novelty_hits = count_hits(text, NOVELTY_PHRASES)
    novelty = 2 if novelty_hits >= 2 else (1 if novelty_hits == 1 else 0)

    practitioner_hits = count_hits(text, PRACTITIONER_PHRASES) + (1 if NUMBER_RE.search(text) else 0)
    practitioner = 2 if practitioner_hits >= 2 else (1 if practitioner_hits == 1 else 0)

    is_survey = any(m in text for m in SURVEY_MARKERS)
    anti_redundancy = 0 if is_survey else 2

    pillar_hits = count_hits(text, [k.lower() for k in pillar_keywords])
    relevance = 2 if pillar_hits >= 3 else (1 if pillar_hits >= 1 else 0)

    total = novelty + practitioner + anti_redundancy + relevance
    return {
        "total": total,
        "breakdown": {
            "relevancia_pilar": relevance,
            "novedad": novelty,
            "relevancia_lider": practitioner,
            "anti_redundancia": anti_redundancy,
        },
    }


def build_brief(week_cfg, scored, threshold, top_n):
    ranked = sorted(scored, key=lambda c: c["score"]["total"], reverse=True)
    qualified = [c for c in ranked if c["score"]["total"] >= threshold]
    chosen = qualified[:top_n]

    lines = [f"# Candidatos arXiv — Semana {week_cfg['week']} ({week_cfg['pillar_label']})\n"]

    if not chosen:
        lines.append(
            f"**Sin candidato que llegue al umbral ({threshold}/8).** No se inventa "
            "uno: esto es lo mejor puntuado disponible, marcado explícitamente por "
            "debajo del umbral — revisar a mano o ampliar el query.\n"
        )
        chosen = ranked[:top_n]

    for c in chosen:
        e, s = c["entry"], c["score"]
        below = " _(por debajo del umbral)_" if s["total"] < threshold else ""
        lines.append(f"## {e['title']}{below}")
        lines.append(f"- **arXiv ID / link:** {e['link']}")
        lines.append(f"- **Publicado:** {e['published']}")
        lines.append(f"- **Autores:** {', '.join(e['authors'][:4])}"
                      f"{' et al.' if len(e['authors']) > 4 else ''}")
        preview = " ".join(e["summary"].split()[:15])
        lines.append(f"- **Extracto (<15 palabras, no es el resumen):** \"{preview}…\"")
        lines.append(
            "- **Resumen (en mis palabras, no el abstract copiado):** "
            "`[TODO: completar a mano — abstract completo en week_<n>_raw.json]`"
        )
        lines.append(f"- **Score:** {s['total']}/8 — {s['breakdown']}")
        lines.append("")

    return "\n".join(lines)


def run_week(cfg, week_num, days, top_n, threshold, max_results):
    week_cfg = next((w for w in cfg["weeks"] if w["week"] == week_num), None)
    if week_cfg is None:
        raise SystemExit(f"No hay configuración para la semana {week_num} en {CONFIG_PATH}")

    print(f"[Semana {week_num}] query: {week_cfg['query']}")
    xml_bytes = fetch_arxiv(week_cfg["query"], max_results=max_results)
    entries = parse_entries(xml_bytes)
    print(f"  -> {len(entries)} resultados crudos")

    seen = load_seen()
    fresh = [e for e in entries if e["id"] not in seen and is_fresh(e["published"], days)]
    if not fresh:
        print("  -> nada fresco/no-visto; usando el set completo (sin filtro de fecha) como fallback")
        fresh = [e for e in entries if e["id"] not in seen]

    scored = [{"entry": e, "score": score_candidate(e, week_cfg["pillar_keywords"])} for e in fresh]

    os.makedirs(CACHE_DIR, exist_ok=True)
    brief_md = build_brief(week_cfg, scored, threshold, top_n)
    out_path = os.path.join(CACHE_DIR, f"week_{week_num}_candidates.md")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(brief_md)
    print(f"  -> brief escrito en {out_path}")

    cache_path = os.path.join(CACHE_DIR, f"week_{week_num}_raw.json")
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump([c["entry"] for c in scored], f, indent=2, ensure_ascii=False)

    chosen_ids = [
        c["entry"]["id"]
        for c in sorted(scored, key=lambda c: c["score"]["total"], reverse=True)[:top_n]
    ]
    seen.update(chosen_ids)
    save_seen(seen)
    return out_path


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--week", type=int, help="1-4")
    g.add_argument("--all", action="store_true", help="corre las 4 semanas configuradas")
    ap.add_argument("--days", type=int, default=14, help="ventana de frescura en días (default 14)")
    ap.add_argument("--top", type=int, default=2, help="candidatos a seleccionar por semana (default 2)")
    ap.add_argument("--threshold", type=int, default=5, help="umbral de calificación sobre 8 (default 5)")
    ap.add_argument("--max-results", type=int, default=100, help="resultados a pedir a la API (default 100)")
    args = ap.parse_args()

    cfg = load_config()
    weeks = [args.week] if args.week else [w["week"] for w in cfg["weeks"]]
    for w in weeks:
        run_week(cfg, w, args.days, args.top, args.threshold, args.max_results)


if __name__ == "__main__":
    main()
