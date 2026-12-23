"""
paper_fulltext.py — ingesta del texto completo de los papers de un slot del calendario.

Alimenta a la skill 05_paper_reader (que lo resume) y de ahí al copywriter (04). No
valida abstracts: baja el texto completo y lo deja estructurado por secciones.

  1. HTML de arXiv (arxiv.org/html/<id>, LaTeXML): secciones limpias, sin bibliografía.
  2. Si no hay HTML (o sale sin secciones): PDF (arxiv.org/pdf/<id>) con pypdf, partido
     por encabezados conocidos.

Caché: docs/research_briefs/fulltext/<arxiv_id>.json (un paper se baja una sola vez).
Cortesía con arXiv: una petición a la vez, con espera entre descargas y User-Agent genérico.

Uso:
  python system/paper_fulltext.py --post w1-mon            # papers del slot del calendario
  python system/paper_fulltext.py --ids 2504.08148v1 ...   # ids sueltos
  Opciones: --calendar, --cache-dir, --force (ignora la caché)
"""
import argparse
import datetime as dt
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CALENDAR = os.path.join(HERE, "..", "docs", "calendar", "calendar.json")
DEFAULT_CACHE_DIR = os.path.join(HERE, "..", "docs", "research_briefs", "fulltext")

SCHEMA_VERSION = 1
USER_AGENT = "linkedinos-paper-reader/0.1"
HTTP_TIMEOUT_SECS = 60
POLITE_WAIT_SECS = 3
MIN_CHARS = 3000                 # menos que esto = casi seguro un texto incompleto
ARXIV_ID_RE = re.compile(r"^\d{4}\.\d{4,5}(v\d+)?$")
HEADING_RE = re.compile(
    r"^(?:(?:\d+(?:\.\d+)*|[IVX]+)\.?\s+)?"
    r"(abstract|introduction|related work|background|methods?|methodology|approach|"
    r"architecture|experiments?|evaluation|results?|discussion|limitations?|"
    r"conclusions?|references)\s*$", re.IGNORECASE)
DROP_HEADINGS = {"references"}


def check_arxiv_id(arxiv_id):
    if not isinstance(arxiv_id, str) or not ARXIV_ID_RE.match(arxiv_id):
        raise ValueError(f"arxiv_id inválido {arxiv_id!r}: se espera p. ej. 2504.08148v1.")
    return arxiv_id


# --- HTTP ----------------------------------------------------------------------------

def default_http_get(url):
    """(status, content_type, bytes). Un error HTTP devuelve su código, no lanza."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_SECS) as resp:
            return resp.status, resp.headers.get("Content-Type", ""), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, "", b""
    except (urllib.error.URLError, TimeoutError):
        return 0, "", b""


# --- Parseo HTML (LaTeXML) --------------------------------------------------------------

def _clean(text):
    return re.sub(r"\s+", " ", text).strip()


def _section_text(section, own_title):
    """Párrafos y pies de figura/tabla de una sección, en orden, con los títulos de
    sus subsecciones intercalados. Ignora el texto de las celdas de las tablas."""
    parts = []
    for el in section.select("p.ltx_p, figcaption, h3.ltx_title, h4.ltx_title, h5.ltx_title"):
        if el is own_title or el.find_parent("table") is not None:
            continue
        text = _clean(el.get_text(" ", strip=True))
        if text:
            parts.append(text)
    return "\n\n".join(parts)


def parse_html(html):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "lxml")
    for math in soup.select("math"):
        math.replace_with(math.get("alttext", ""))
    title_el = soup.select_one("h1.ltx_title")
    abstract = ""
    abs_el = soup.select_one("div.ltx_abstract")
    if abs_el is not None:
        for t in abs_el.select(".ltx_title"):
            t.decompose()
        abstract = _clean(abs_el.get_text(" ", strip=True))
    sections = []
    for sec in soup.select("section.ltx_section"):
        own = sec.find(class_="ltx_title")
        heading = _clean(own.get_text(" ", strip=True)) if own else ""
        if not heading or heading.lower() in DROP_HEADINGS:
            continue
        sections.append({"heading": heading, "text": _section_text(sec, own)})
    return {"title": _clean(title_el.get_text(" ", strip=True)) if title_el else "",
            "abstract": abstract, "sections": sections}


# --- Parseo PDF ---------------------------------------------------------------------------

def extract_pdf_text(data):
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def split_plain_text(raw):
    """Parte texto plano por encabezados conocidos; descarta desde 'References'."""
    sections, current = [], None
    for line in raw.splitlines():
        m = HEADING_RE.match(line.strip())
        if m:
            if m.group(1).lower() in DROP_HEADINGS:
                break
            current = {"heading": line.strip(), "lines": []}
            sections.append(current)
        elif current is not None:
            current["lines"].append(line)
    if not sections:
        return [{"heading": "Texto completo", "text": _clean(raw)}]
    return [{"heading": s["heading"], "text": "\n".join(s["lines"]).strip()} for s in sections]


# --- Caché y descarga ------------------------------------------------------------------------

def _cache_path(arxiv_id, cache_dir):
    return os.path.join(cache_dir, f"{check_arxiv_id(arxiv_id)}.json")


def load_cached(arxiv_id, cache_dir):
    """Registro cacheado, o None si no existe. Falla si es de otra versión."""
    path = _cache_path(arxiv_id, cache_dir)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        rec = json.load(f)
    if rec.get("version") != SCHEMA_VERSION:
        raise RuntimeError(f"{path} es de otra versión ({rec.get('version')!r}, "
                           f"se esperaba {SCHEMA_VERSION}): bajalo de nuevo con --force.")
    return rec


def _try_html(arxiv_id, http_get):
    status, ctype, body = http_get(f"https://arxiv.org/html/{arxiv_id}")
    if status != 200 or "html" not in ctype.lower():
        return None
    doc = parse_html(body.decode("utf-8", "replace"))
    return doc if len(doc["sections"]) >= 2 else None


def _try_pdf(arxiv_id, http_get, pdf_text_fn):
    status, _, body = http_get(f"https://arxiv.org/pdf/{arxiv_id}")
    if status != 200 or not body:
        return None
    raw = pdf_text_fn(body)
    if not raw.strip():
        return None
    return {"title": "", "abstract": "", "sections": split_plain_text(raw)}


def fetch(arxiv_id, cache_dir, http_get=default_http_get, pdf_text_fn=extract_pdf_text,
          sleep_fn=time.sleep, force=False, today=None):
    """Texto completo estructurado de un paper (de caché si ya se bajó)."""
    check_arxiv_id(arxiv_id)
    if not force:
        cached = load_cached(arxiv_id, cache_dir)
        if cached is not None:
            return cached
    sleep_fn(POLITE_WAIT_SECS)
    source, doc = "html", _try_html(arxiv_id, http_get)
    if doc is None:
        sleep_fn(POLITE_WAIT_SECS)
        source, doc = "pdf", _try_pdf(arxiv_id, http_get, pdf_text_fn)
    if doc is None:
        raise RuntimeError(f"No se pudo obtener el texto completo de {arxiv_id} "
                           "(ni HTML ni PDF).")
    chars = sum(len(s["text"]) for s in doc["sections"])
    warnings = (["texto_corto"] if chars < MIN_CHARS else []) + (
        ["pdf_sin_secciones"] if source == "pdf" and len(doc["sections"]) == 1 else [])
    rec = {"version": SCHEMA_VERSION, "arxiv_id": arxiv_id, "source": source,
           "fetched_on": (today or dt.date.today()).isoformat(), "title": doc["title"],
           "abstract": doc["abstract"], "sections": doc["sections"], "chars": chars,
           "warnings": warnings}
    os.makedirs(cache_dir, exist_ok=True)
    with open(_cache_path(arxiv_id, cache_dir), "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=2, ensure_ascii=False)
    return rec


# --- Slots del calendario ----------------------------------------------------------------------

def slot_papers(calendar, post_id):
    """arxiv_id (sin duplicados, en orden) de los papers de un slot `paper`."""
    for week in calendar["weeks"]:
        for post in week["posts"]:
            if post["id"] != post_id:
                continue
            if post["source_type"] != "paper":
                raise ValueError(f"{post_id} no es un post de paper ({post['source_type']}).")
            if post["status"] == "pendiente_papers":
                raise ValueError(f"{post_id} está pendiente_papers: faltan papers por elegir.")
            return list(dict.fromkeys(p["arxiv_id"] for p in post["papers"]))
    raise ValueError(f"No existe el post {post_id} en el calendario.")


# --- Verificación de citas del digest ---------------------------------------------------------------

def _norm(text):
    return re.sub(r"\s+", " ", text).strip().lower()


def verify_digest(digest, cache_dir):
    """Problemas (lista de textos) de un digest: cada `quote` de findings/numbers/limits
    debe aparecer literal (sin importar espacios ni mayúsculas) en el texto completo."""
    problems = []
    for paper in digest["papers"]:
        arxiv_id = paper["arxiv_id"]
        rec = load_cached(arxiv_id, cache_dir)
        if rec is None:
            problems.append(f"{arxiv_id}: sin texto completo en caché (corré --ids {arxiv_id}).")
            continue
        haystack = _norm(" ".join(s["text"] for s in rec["sections"]) + " " + rec["abstract"])
        for kind in ("findings", "numbers", "limits"):
            for item in paper.get(kind, []):
                quote = _norm(item.get("quote", ""))
                if not quote:
                    problems.append(f"{arxiv_id} {kind}: ítem sin cita ({item.get('text', '')[:50]!r}).")
                elif quote not in haystack:
                    problems.append(f"{arxiv_id} {kind}: la cita no aparece en el texto: "
                                    f"{item['quote'][:70]!r}.")
    return problems


# --- CLI ---------------------------------------------------------------------------------------

def main(argv=None, http_get=default_http_get, sleep_fn=time.sleep):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--post", help="id del slot del calendario, p. ej. w1-mon")
    ap.add_argument("--ids", nargs="+", help="arxiv_id sueltos, p. ej. 2504.08148v1")
    ap.add_argument("--calendar", default=DEFAULT_CALENDAR)
    ap.add_argument("--cache-dir", default=DEFAULT_CACHE_DIR)
    ap.add_argument("--force", action="store_true", help="ignora la caché y vuelve a bajar")
    ap.add_argument("--verify", help="digest.json: comprueba que cada cita esté en el texto")
    args = ap.parse_args(argv)
    if args.verify:
        with open(args.verify, encoding="utf-8") as f:
            problems = verify_digest(json.load(f), args.cache_dir)
        for p in problems:
            print(f"  [x] {p}")
        if problems:
            sys.exit(1)
        print("  citas verificadas: todas aparecen en el texto completo")
        return problems
    if not args.post and not args.ids:
        ap.error("indicá --post <slot>, --ids <arxiv_id ...> o --verify <digest.json>")

    if args.post:
        with open(args.calendar, encoding="utf-8") as f:
            ids = slot_papers(json.load(f), args.post)
    else:
        ids = list(dict.fromkeys(args.ids))
    records = []
    for arxiv_id in ids:
        rec = fetch(arxiv_id, args.cache_dir, http_get=http_get, sleep_fn=sleep_fn,
                    force=args.force)
        records.append(rec)
        flag = f"  [!] {', '.join(rec['warnings'])}" if rec["warnings"] else ""
        print(f"  {arxiv_id}: {rec['source']}, {len(rec['sections'])} secciones, "
              f"{rec['chars']} caracteres{flag}")
    return records


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
