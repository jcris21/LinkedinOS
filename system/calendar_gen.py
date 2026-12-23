"""
calendar_gen.py — generador determinista del calendario editorial del piloto
(skill `skills/03_calendar_generator`). SOLO PLANIFICA: no publica nada.

Reglas (decididas por Cris):
  - 4 posts por semana, uno por pilar (nunca dos del mismo pilar en la semana).
  - 3 posts son de fuente "paper" (en los primeros días de publicación) con
    pilar SORTEADO; el pilar restante de la semana va en un "carrusel" el
    último día de publicación (detalle por definir).
  - El sorteo es balanceado y reproducible: depende solo de la semilla guardada
    en el calendario. En 4 semanas cada pilar queda sin post de paper
    exactamente una vez (nunca "al azar libre", que dejaría pilares sin cubrir).
  - Un post de paper usa TODOS los papers disponibles de su pilar, mínimo 2. Si
    no hay 2, queda `pendiente_papers` (no falla): faltan papers por buscar.
  - Un paper se usa en UN solo post, aunque esté elegido en varios pilares: se
    lo queda el post más temprano.
  - Se puede generar solo las primeras semanas y agregar/actualizar una semana
    después (--update-week N: una existente o la siguiente) sin tocar las demás.

Uso:
  python system/calendar_gen.py --start 2027-01-04 --weeks 1    # solo la semana 1
  python system/calendar_gen.py --update-week 2                 # agrega/regenera la semana 2
  python system/calendar_gen.py --render-only                   # calendar.md desde calendar.json editado
Salida: docs/calendar/calendar.json + docs/calendar/calendar.md
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import pillar_papers  # noqa: E402

WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
DEFAULT_DAYS = ("mon", "wed", "fri", "sun")  # definidos por Cris; el último es el carrusel
DEFAULT_WEEKS = 4
PILOT_WEEKS = 4  # semanas sobre las que el sorteo balancea la cobertura
MIN_PAPERS = 2
DEFAULT_OUT_DIR = os.path.join(HERE, "..", "docs", "calendar")
SCHEMA_VERSION = 2

SOURCE_PAPER = "paper"
SOURCE_CAROUSEL = "carrusel"
STATUS_PLANNED = "planificado"
STATUS_PENDING = "pendiente_papers"
STATUS_PUBLISHED = "publicado"


# --- Fechas y días ----------------------------------------------------------

def monday_of(day):
    return day - dt.timedelta(days=day.weekday())


def parse_days(text):
    days = tuple(d.strip().lower() for d in text.split(",") if d.strip())
    unknown = [d for d in days if d not in WEEKDAYS]
    if unknown or len(set(days)) != len(days) or not days:
        raise ValueError(
            f"--days inválido {text!r}: usá días distintos de {','.join(WEEKDAYS)}."
        )
    return tuple(sorted(days, key=WEEKDAYS.index))


# --- Sorteo balanceado y reproducible ----------------------------------------

def _rank(seed, tag, pillar_id):
    # sha256 en vez de random.Random: el resultado no depende de la versión de Python.
    return hashlib.sha256(f"{seed}|{tag}|{pillar_id}".encode("utf-8")).hexdigest()


def omitted_pillar(seed, pillar_ids, week_no):
    """Pilar sin post de paper en `week_no` (va en el carrusel). Es una permutación
    fija por semilla: en `len(pillar_ids)` semanas cada pilar queda fuera una vez."""
    order = sorted(pillar_ids, key=lambda pid: _rank(seed, "omit", pid))
    return order[(week_no - 1) % len(order)]


def paper_pillar_order(seed, pillar_ids, week_no, omitted):
    """Orden (sorteado) en que los otros pilares ocupan los días de paper."""
    rest = [pid for pid in pillar_ids if pid != omitted]
    return sorted(rest, key=lambda pid: _rank(seed, f"order-w{week_no}", pid))


# --- Planificación ------------------------------------------------------------

def _paper_ref(paper):
    return {k: paper[k] for k in ("id", "arxiv_id", "title", "link")}


def _base_post(week_no, week_start, day, pillar):
    date = week_start + dt.timedelta(days=WEEKDAYS.index(day))
    return {
        "id": f"w{week_no}-{day}",
        "date": date.isoformat(),
        "weekday": day,
        "pillar": pillar["id"],
        "pillar_label": pillar["label"],
        "pain_point": pillar["pain_point"],
    }


def _paper_post(week_no, week_start, day, pillar, usable):
    enough = len(usable) >= MIN_PAPERS
    return {
        **_base_post(week_no, week_start, day, pillar),
        "source_type": SOURCE_PAPER,
        "format": "post",
        "papers": [_paper_ref(p) for p in usable],
        "papers_missing": max(0, MIN_PAPERS - len(usable)),
        "carousel_brief": None,
        "status": STATUS_PLANNED if enough else STATUS_PENDING,
    }


def _carousel_post(week_no, week_start, day, pillar):
    return {
        **_base_post(week_no, week_start, day, pillar),
        "source_type": SOURCE_CAROUSEL,
        "format": "carrusel",
        "papers": [],
        "papers_missing": 0,
        "carousel_brief": "por_definir",
        "status": STATUS_PLANNED,
    }


def plan_week(week_no, week_start, days, pillars, seed, used=None):
    """Semana `week_no` (1-based): 3 posts de paper (pilares sorteados, en los
    primeros días) + 1 carrusel (el pilar restante, el último día).

    `used` = {paper_id: semana} de papers ya usados en otro post: un paper se
    usa en UN solo post (aunque esté en varios pilares), así que se omite acá."""
    n = len(pillars)
    if len(days) != n:
        raise ValueError(
            f"Hay {n} pilares pero {len(days)} días de publicación: debe ser un post "
            "por pilar por semana (ajustá --days)."
        )
    ids = [p["id"] for p in pillars]
    by_id = {p["id"]: p for p in pillars}
    omitted = omitted_pillar(seed, ids, week_no)
    order = paper_pillar_order(seed, ids, week_no, omitted)

    taken = dict(used or {})
    posts, skipped = [], []
    for day, pid in zip(days[:-1], order):
        pillar = by_id[pid]
        usable = [p for p in pillar["papers"] if p["id"] not in taken]
        skipped += [{"pillar": pid, "id": p["id"], "title": p["title"],
                     "used_in_week": taken[p["id"]]}
                    for p in pillar["papers"] if p["id"] in taken]
        taken.update({p["id"]: week_no for p in usable})
        posts.append(_paper_post(week_no, week_start, day, pillar, usable))
    posts.append(_carousel_post(week_no, week_start, days[-1], by_id[omitted]))
    return {
        "week": week_no,
        "start": week_start.isoformat(),
        "omitted_pillar": omitted,
        "paper_pillars": order,
        "omitted_papers": skipped,
        "posts": posts,
    }


def _paper_ids_by_week(weeks):
    """{paper_id: semana} de los papers usados en los posts de paper de `weeks`."""
    return {p["id"]: w["week"] for w in weeks for post in w["posts"]
            if post["source_type"] == SOURCE_PAPER for p in post["papers"]}


def _build_warnings(pp, weeks):
    # `paper_en_varios_pilares` (aviso del scout) ya está aceptado por Cris: el
    # calendario lo resuelve usando el paper en un solo post (ver `paper_ya_usado`).
    warnings = [w for w in pp.get("warnings", []) if w["type"] != "paper_en_varios_pilares"]
    confirmed = {p["id"]: p["confirmed"] for p in pp["pillars"]}
    for week in weeks:
        for o in week.get("omitted_papers", []):
            warnings.append({"type": "paper_ya_usado", "paper_id": o["id"],
                             "pillar": o["pillar"], "week": week["week"],
                             "used_in_week": o["used_in_week"]})
        for post in week["posts"]:
            if post["source_type"] != SOURCE_PAPER:
                continue
            if not confirmed[post["pillar"]]:
                warnings.append({"type": "papers_sin_confirmar", "pillar": post["pillar"],
                                 "week": week["week"]})
            if post["status"] == STATUS_PENDING:
                warnings.append({"type": "papers_insuficientes", "pillar": post["pillar"],
                                 "week": week["week"], "have": len(post["papers"]),
                                 "need": MIN_PAPERS})
    return warnings


def generate_calendar(pp, start, weeks=DEFAULT_WEEKS, days=DEFAULT_DAYS, seed=None, today=None):
    week_start = monday_of(start)
    seed = str(seed) if seed else week_start.isoformat()
    plan, used = [], {}
    for i in range(1, weeks + 1):
        week = plan_week(i, week_start + dt.timedelta(weeks=i - 1), days, pp["pillars"],
                         seed, used)
        plan.append(week)
        used = {**used, **_paper_ids_by_week([week])}
    calendar = {
        "version": SCHEMA_VERSION,
        "generated_on": (today or dt.date.today()).isoformat(),
        "start_date": week_start.isoformat(),
        "seed": seed,
        "pilot_weeks": PILOT_WEEKS,
        "days": list(days),
        "posts_per_week": len(days),
        "warnings": _build_warnings(pp, plan),
        "weeks": plan,
    }
    validate_calendar(calendar, pp)
    return calendar


def update_week(calendar, week_no, pp, force=False, today=None):
    """Calendario nuevo con la semana `week_no` regenerada (o agregada, si es la
    siguiente a la última); las demás quedan igual. Se niega a regenerar una
    semana con posts publicados, salvo `force`."""
    current = {w["week"]: w for w in calendar["weeks"]}
    if week_no not in current and week_no != max(current, default=0) + 1:
        raise ValueError(
            f"La semana {week_no} no existe (hay {sorted(current)}): solo se puede "
            f"agregar la siguiente, la {max(current, default=0) + 1}."
        )
    if (not force and week_no in current
            and any(p["status"] == STATUS_PUBLISHED for p in current[week_no]["posts"])):
        raise ValueError(
            f"La semana {week_no} tiene posts ya publicados; usá --force para regenerarla igual."
        )
    week_start = dt.date.fromisoformat(calendar["start_date"]) + dt.timedelta(weeks=week_no - 1)
    others = [w for w in calendar["weeks"] if w["week"] != week_no]
    fresh = plan_week(week_no, week_start, tuple(calendar["days"]), pp["pillars"],
                      calendar["seed"], used=_paper_ids_by_week(others))
    weeks = sorted([*others, fresh], key=lambda w: w["week"])
    updated = {
        **calendar,
        "generated_on": (today or dt.date.today()).isoformat(),
        "warnings": _build_warnings(pp, weeks),
        "weeks": weeks,
    }
    validate_calendar(updated, pp)
    return updated


def _validate_week(week, calendar, pillar_ids):
    posts = week["posts"]
    n = week["week"]
    if len(posts) != calendar["posts_per_week"]:
        raise ValueError(f"Semana {n}: {len(posts)} posts, se esperaban "
                         f"{calendar['posts_per_week']}.")
    if sorted(p["pillar"] for p in posts) != sorted(pillar_ids):
        raise ValueError(f"Semana {n}: debe haber un post por pilar ({pillar_ids}), "
                         f"hay {[p['pillar'] for p in posts]}.")
    papers = [p for p in posts if p["source_type"] == SOURCE_PAPER]
    carousels = [p for p in posts if p["source_type"] == SOURCE_CAROUSEL]
    if len(papers) != len(pillar_ids) - 1 or len(carousels) != 1:
        raise ValueError(f"Semana {n}: debe haber {len(pillar_ids) - 1} posts de paper y "
                         "1 carrusel.")
    if carousels[0]["pillar"] != week["omitted_pillar"]:
        raise ValueError(f"Semana {n}: el carrusel debe ser del pilar sin paper "
                         f"({week['omitted_pillar']}).")
    for p in papers:
        if len(p["papers"]) < MIN_PAPERS and p["status"] != STATUS_PENDING:
            raise ValueError(f"Semana {n}, {p['pillar']}: un post de paper necesita "
                             f"{MIN_PAPERS}+ papers (o estado {STATUS_PENDING}).")
    dates = [p["date"] for p in posts]
    if dates != sorted(set(dates)):
        raise ValueError(f"Semana {n}: fechas repetidas o desordenadas.")


def validate_calendar(calendar, pp):
    """Falla fuerte si se rompe alguna regla del calendario."""
    pillar_ids = [p["id"] for p in pp["pillars"]]
    for week in calendar["weeks"]:
        _validate_week(week, calendar, pillar_ids)
    first = [w["omitted_pillar"] for w in calendar["weeks"] if w["week"] <= len(pillar_ids)]
    if len(set(first)) != len(first):
        raise ValueError(f"Un pilar queda sin paper dos veces en las primeras "
                         f"{len(pillar_ids)} semanas: {first}.")
    used_ids = [p["id"] for w in calendar["weeks"] for post in w["posts"]
                if post["source_type"] == SOURCE_PAPER for p in post["papers"]]
    repeated = sorted({i for i in used_ids if used_ids.count(i) > 1})
    if repeated:
        raise ValueError(f"Un paper se usa en un solo post; repetidos: {repeated}.")


# --- Salida -----------------------------------------------------------------------

_WEEKDAY_ES = {"mon": "Lun", "tue": "Mar", "wed": "Mié", "thu": "Jue",
               "fri": "Vie", "sat": "Sáb", "sun": "Dom"}


def _post_detail(post):
    if post["source_type"] == SOURCE_CAROUSEL:
        return post["carousel_brief"]
    titles = "<br>".join(f"{p['title']} ({p['link']})" for p in post["papers"])
    if post["status"] == STATUS_PENDING:
        return f"⚠ faltan {post['papers_missing']} paper(s)" + (f"<br>{titles}" if titles else "")
    return titles


def render_markdown(calendar):
    lines = [
        "# Calendario editorial — piloto",
        "",
        f"_Generado el {calendar['generated_on']} · inicio {calendar['start_date']} · "
        f"{calendar['posts_per_week']} posts/semana · semilla `{calendar['seed']}` · "
        "solo planificación (no publica)._",
        "",
    ]
    if calendar["warnings"]:
        lines.append("## Avisos")
        lines.extend(f"- `{w['type']}`: " + ", ".join(
            f"{k}={v}" for k, v in w.items() if k != "type") for w in calendar["warnings"])
        lines.append("")
    for week in calendar["weeks"]:
        lines += [f"## Semana {week['week']} (desde {week['start']}) — "
                  f"sin paper: {week['omitted_pillar']} (va en carrusel)",
                  "",
                  "| Fecha | Día | Pilar | Fuente | Formato | Detalle | Estado |",
                  "|---|---|---|---|---|---|---|"]
        for p in week["posts"]:
            lines.append(
                f"| {p['date']} | {_WEEKDAY_ES[p['weekday']]} | {p['pillar']} — {p['pillar_label']} "
                f"| {p['source_type']} | {p['format']} | {_post_detail(p)} | {p['status']} |"
            )
        lines.append("")
    return "\n".join(lines)


def write_calendar(calendar, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    json_path = os.path.join(out_dir, "calendar.json")
    md_path = os.path.join(out_dir, "calendar.md")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(calendar, f, indent=2, ensure_ascii=False)
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(render_markdown(calendar))
    return json_path, md_path


def load_calendar(out_dir):
    path = os.path.join(out_dir, "calendar.json")
    if not os.path.exists(path):
        raise RuntimeError(f"No existe {path}: generá primero el calendario con --start.")
    with open(path, encoding="utf-8") as f:
        calendar = json.load(f)
    if calendar.get("version") != SCHEMA_VERSION:
        raise RuntimeError(
            f"{path} es de otra versión ({calendar.get('version')!r}, se esperaba "
            f"{SCHEMA_VERSION}): regeneralo con --start ... --force."
        )
    return calendar


# --- CLI ----------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start", help="fecha ISO (YYYY-MM-DD); se usa el lunes de esa semana")
    ap.add_argument("--weeks", type=int, default=DEFAULT_WEEKS,
                    help="cuántas semanas generar ahora (el resto se agrega con --update-week)")
    ap.add_argument("--days", default=",".join(DEFAULT_DAYS),
                    help="días de publicación, uno por pilar; el último es el carrusel")
    ap.add_argument("--seed", help="semilla del sorteo (por defecto, la fecha de inicio)")
    ap.add_argument("--papers", default=pillar_papers.DEFAULT_PATH, help="pillar_papers.json")
    ap.add_argument("--out-dir", default=DEFAULT_OUT_DIR)
    ap.add_argument("--update-week", type=int,
                    help="regenera esa semana, o agrega la siguiente a la última (1-based)")
    ap.add_argument("--render-only", action="store_true",
                    help="valida calendar.json (editado a mano) y vuelve a escribir calendar.md")
    ap.add_argument("--force", action="store_true",
                    help="sobrescribe un calendario existente / una semana con posts publicados")
    args = ap.parse_args(argv)

    pp = pillar_papers.load_pillar_papers(args.papers)
    if args.render_only:
        calendar = load_calendar(args.out_dir)
        validate_calendar(calendar, pp)
    elif args.update_week:
        calendar = update_week(load_calendar(args.out_dir), args.update_week, pp,
                               force=args.force)
    else:
        if not args.start:
            ap.error("--start es obligatorio para generar el calendario (o usá --update-week)")
        if os.path.exists(os.path.join(args.out_dir, "calendar.json")) and not args.force:
            ap.error("ya existe un calendario: usá --update-week N para cambiar una semana, "
                     "o --force para regenerarlo entero (pierde estados/ediciones).")
        start = dt.date.fromisoformat(args.start)
        if start.weekday() != 0:
            print(f"  [i] {start} no es lunes: el piloto arranca el lunes {monday_of(start)}.")
        calendar = generate_calendar(pp, start, args.weeks, parse_days(args.days),
                                     seed=args.seed)

    json_path, md_path = write_calendar(calendar, args.out_dir)
    print(f"  -> {os.path.normpath(json_path)}\n  -> {os.path.normpath(md_path)}")
    for w in calendar["warnings"]:
        print(f"  [!] {w}")
    return calendar


if __name__ == "__main__":
    main()
