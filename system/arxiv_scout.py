#!/usr/bin/env python3
"""
arxiv_scout.py (v2) — extensión de B1 (linkedin-trend-scout): arXiv paper scout.

v2 (2026-12-21), por decisión de Cris:
  - Un solo pool compartido de arXiv (ya no 4 queries por pilar) — replica el
    query/orden/tamaño de https://arxiv.org/search/?searchtype=all&query=ai+agent
    (vía la API oficial, NO esa URL — robots.txt la bloquea para fetch
    programático; ver docs/linkedin-trend-scout-arxiv-architecture.md sección 0).
  - El scoring ya no es rule-based: una llamada a la API de Gemini evalúa cada
    paper del pool contra los 4 pilares en una sola pasada (por lote, no 1
    llamada por paper), devuelve un fit score + justificación por pilar, y
    escribe el "resumen en mis palabras" directamente (ya no queda como TODO
    manual).
  - Sigue sin n8n: un solo script Python (+ el paquete `google-genai`).

Requiere:
  pip install google-genai
  export GEMINI_API_KEY=...   (https://aistudio.google.com/apikey)

IMPORTANTE — red: este script necesita salida real a export.arxiv.org Y a
generativelanguage.googleapis.com. El sandbox donde se escribió no tiene
ninguna de las dos (allowlist de red restringida) — se probó la lógica de
parseo/ranking/output contra un fixture local + una respuesta de Gemini
simulada. Correr esto desde tu propia máquina/VM con internet real.

Uso:
  python3 arxiv_scout.py                    # usa todo lo de arxiv_scout_config.json
  python3 arxiv_scout.py --max-results 100 --top 3
  python3 arxiv_scout.py --sort date        # en vez de relevance
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pillar_papers  # noqa: E402  (contrato scout -> post/calendario)

ATOM_NS = "{http://www.w3.org/2005/Atom}"

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(HERE, "arxiv_scout_config.json")
SEEN_PATH = os.path.join(HERE, "arxiv_seen.json")
OUT_DIR = os.path.join(HERE, "..", "docs", "research_briefs")

SORT_MAP = {"relevance": "relevance", "date": "submittedDate"}


# --- Config / estado ---------------------------------------------------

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


# --- arXiv: fetch + parseo (sin cambios de fondo respecto a v1) --------

def fetch_arxiv(search_query, sort_by, max_results, retries=3, timeout=25):
    params = {
        "search_query": search_query,
        "start": "0",
        "max_results": str(max_results),
    }
    if sort_by == "submittedDate":
        params["sortBy"] = "submittedDate"
        params["sortOrder"] = "descending"
    # sort_by == "relevance" -> no se manda sortBy, la API ordena por
    # relevancia por defecto (equivalente al order= vacío de arxiv.org/search).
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
        link = next(
            (l.get("href") for l in entry.findall(f"{ATOM_NS}link") if l.get("type") == "text/html"),
            arxiv_id,
        )
        entries.append({
            "id": arxiv_id, "title": title, "summary": summary,
            "published": published, "authors": authors, "link": link,
        })
    return entries


# --- Gemini: prompt + llamada + parseo de salida ------------------------

GEMINI_PROMPT_TMPL = """Sos un analista que evalúa papers de arXiv para un \
content scout de LinkedIn. Para cada paper de la lista, evaluá su fit contra \
CADA uno de los 4 pilares de contenido, usando SOLO lo que dice el abstract \
(nunca inventes datos que el abstract no respalda).

PILARES:
{pillars_block}

Para cada pilar, puntuá 0-8 en estos 4 criterios (2 puntos c/u, máx 8):
- relevancia_pilar: ¿el abstract realmente trata el tema del pilar?
- novedad: ¿el abstract reporta un hallazgo/resultado concreto que contrasta \
con trabajo previo, no solo "proponemos un framework"?
- relevancia_lider: ¿conecta con una decisión de negocio o un costo/beneficio \
medible, no solo interés puramente técnico?
- anti_redundancia: 0 si es un survey/review genérico, 2 si no lo es.

Para cada paper devolvé también:
- resumen_propio: 2-3 líneas EN ESPAÑOL, parafraseado en tus propias palabras \
(nunca copies frases del abstract tal cual, por derechos de autor).
- angulo_novedad: 1 línea sobre qué aporta de nuevo/distinto a lo esperado.

PAPERS:
{papers_block}

Devolvé SOLO un JSON (sin texto antes ni después, sin markdown) con esta forma \
exacta:
[
  {{
    "id": "<id del paper, igual al dado>",
    "resumen_propio": "...",
    "angulo_novedad": "...",
    "fit": {{
      "P1": {{"score": 0, "relevancia_pilar": 0, "novedad": 0, "relevancia_lider": 0, "anti_redundancia": 0, "justificacion": "..."}},
      "P2": {{...}}, "P3": {{...}}, "P4": {{...}}
    }}
  }}
]
"score" = suma de los 4 sub-criterios de ese pilar (0-8). Un paper puede tener \
buen fit con más de un pilar o con ninguno (en ese caso, score bajo en todos)."""


def build_pillars_block(pillars):
    return "\n".join(
        f"- {p['id']} ({p['label']}): {p['description']}" for p in pillars
    )


def build_papers_block(entries):
    lines = []
    for e in entries:
        lines.append(f"### id: {e['id']}\nTítulo: {e['title']}\nAbstract: {e['summary']}\n")
    return "\n".join(lines)


def call_gemini(prompt, model):
    """Aislada en su propia función para poder mockearla en tests sin red."""
    try:
        from google import genai
    except ImportError as e:
        raise RuntimeError(
            "Falta el paquete google-genai. Instalalo con: pip install google-genai"
        ) from e
    if not os.environ.get("GEMINI_API_KEY"):
        raise RuntimeError("Falta la variable de entorno GEMINI_API_KEY.")
    client = genai.Client()
    resp = client.models.generate_content(
        model=model,
        contents=prompt,
        config={"response_mime_type": "application/json"},
    )
    return resp.text


def parse_gemini_json(raw_text):
    text = raw_text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise RuntimeError(
            f"La respuesta de Gemini no fue JSON válido ({e}). Primeros 300 "
            f"caracteres: {raw_text[:300]!r}"
        ) from e


def chunked(seq, size):
    for i in range(0, len(seq), size):
        yield seq[i:i + size]


def score_pool(entries, pillars, model, batch_size, gemini_fn=call_gemini):
    annotations = {}
    for batch in chunked(entries, batch_size):
        prompt = GEMINI_PROMPT_TMPL.format(
            pillars_block=build_pillars_block(pillars),
            papers_block=build_papers_block(batch),
        )
        raw = gemini_fn(prompt, model)
        parsed = parse_gemini_json(raw)
        for item in parsed:
            annotations[item["id"]] = item
    return annotations


# --- Selección + output --------------------------------------------------

def select_chosen(pillar, annotations, threshold, top_n):
    """(elegidos, calificados): los que llegan al umbral; si ninguno, los mejor puntuados."""
    ranked = sorted(
        (a for a in annotations.values() if pillar["id"] in a.get("fit", {})),
        key=lambda a: a["fit"][pillar["id"]]["score"],
        reverse=True,
    )
    qualified = [a for a in ranked if a["fit"][pillar["id"]]["score"] >= threshold]
    return (qualified[:top_n] if qualified else ranked[:top_n]), qualified


def build_brief(pillar, entries_by_id, annotations, threshold, top_n):
    chosen, qualified = select_chosen(pillar, annotations, threshold, top_n)

    lines = [f"# Candidatos arXiv — Semana {pillar['week']} ({pillar['id']} — {pillar['label']})\n"]
    if not qualified:
        lines.append(
            f"**Sin candidato que llegue al umbral ({threshold}/8).** No se "
            "inventa uno: esto es lo mejor puntuado disponible, marcado "
            "explícitamente por debajo del umbral.\n"
        )

    for a in chosen:
        e = entries_by_id[a["id"]]
        fit = a["fit"][pillar["id"]]
        below = " _(por debajo del umbral)_" if fit["score"] < threshold else ""
        lines.append(f"## {e['title']}{below}")
        lines.append(f"- **arXiv ID / link:** {e['link']}")
        lines.append(f"- **Publicado:** {e['published']}")
        lines.append(f"- **Autores:** {', '.join(e['authors'][:4])}"
                      f"{' et al.' if len(e['authors']) > 4 else ''}")
        lines.append(f"- **Resumen (parafraseado por Gemini, revisar antes de usar):** {a['resumen_propio']}")
        lines.append(f"- **Ángulo de novedad:** {a['angulo_novedad']}")
        lines.append(f"- **Score:** {fit['score']}/8 — {fit['justificacion']}")
        lines.append("")
    return "\n".join(lines)


def run(cfg, max_results, sort_key, model, batch_size, top_n, threshold, query_override,
        gemini_fn=call_gemini):
    query = query_override or cfg["query"]
    sort_by = SORT_MAP[sort_key]

    print(f"[arXiv] query: {query} | sort: {sort_key} | max_results: {max_results}")
    xml_bytes = fetch_arxiv(query, sort_by, max_results)
    entries = parse_entries(xml_bytes)
    print(f"  -> {len(entries)} resultados crudos")

    seen = load_seen()
    pool = [e for e in entries if e["id"] not in seen]
    print(f"  -> {len(pool)} nuevos (no vistos en corridas anteriores)")
    if not pool:
        print("  -> nada nuevo; usando el pool completo igual (todo ya fue visto antes)")
        pool = entries

    print(f"[Gemini] scoring {len(pool)} papers contra {len(cfg['pillars'])} pilares, "
          f"en lotes de {batch_size}...")
    annotations = score_pool(pool, cfg["pillars"], model, batch_size, gemini_fn=gemini_fn)
    entries_by_id = {e["id"]: e for e in pool}

    os.makedirs(OUT_DIR, exist_ok=True)
    all_chosen_ids = set()
    for pillar in cfg["pillars"]:
        brief = build_brief(pillar, entries_by_id, annotations, threshold, top_n)
        out_path = os.path.join(OUT_DIR, f"week_{pillar['week']}_candidates.md")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(brief)
        print(f"  -> {out_path}")

        ranked_ids = sorted(
            (a["id"] for a in annotations.values() if pillar["id"] in a.get("fit", {})),
            key=lambda pid: annotations[pid]["fit"][pillar["id"]]["score"],
            reverse=True,
        )[:top_n]
        all_chosen_ids.update(ranked_ids)

    chosen_by_pillar = {p["id"]: [a["id"] for a in select_chosen(p, annotations, threshold, top_n)[0]]
                        for p in cfg["pillars"]}
    export = pillar_papers.build_pillar_papers(
        cfg["pillars"], chosen_by_pillar, entries_by_id, annotations,
        previous=pillar_papers.load_pillar_papers(missing_ok=True),
    )
    pillar_papers.save_pillar_papers(export)
    print(f"  -> {os.path.normpath(pillar_papers.DEFAULT_PATH)}")

    raw_cache = os.path.join(OUT_DIR, "pool_raw.json")
    with open(raw_cache, "w", encoding="utf-8") as f:
        json.dump(
            {"entries": entries_by_id, "annotations": annotations},
            f, indent=2, ensure_ascii=False,
        )

    seen.update(all_chosen_ids)
    save_seen(seen)
    return all_chosen_ids


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--max-results", type=int, help="override de max_results del config")
    ap.add_argument("--sort", choices=["relevance", "date"], help="override de sort del config")
    ap.add_argument("--model", help="override del modelo de Gemini")
    ap.add_argument("--batch-size", type=int, help="papers por llamada a Gemini")
    ap.add_argument("--top", type=int, help="candidatos a elegir por pilar")
    ap.add_argument("--threshold", type=int, help="umbral de calificación sobre 8")
    ap.add_argument("--query", help="override del query de arXiv")
    args = ap.parse_args()

    cfg = load_config()
    run(
        cfg,
        max_results=args.max_results or cfg["max_results"],
        sort_key=args.sort or cfg["sort"],
        model=args.model or cfg["gemini_model"],
        batch_size=args.batch_size or cfg["gemini_batch_size"],
        top_n=args.top or cfg["top_n_per_pillar"],
        threshold=args.threshold or cfg["threshold"],
        query_override=args.query,
    )


if __name__ == "__main__":
    main()
