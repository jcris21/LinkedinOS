"""Puente copy.json -> póster. Convierte el bloque `poster` de un copy aprobado en
el caso {signals, content} que ya consume el motor (matcher / composer / theme)
y renderiza el póster en ES y EN.

Uso:
  python system/poster_from_copy.py w1-mon [--layout auto|custom|<ARQUETIPO>]
                                           [--theme dark|balanced] [--log]

La decisión humana de layout es `--layout`: `auto` sigue la propuesta del matcher
y solo se registra en el registry con `--log` (así las pruebas de borrador no lo
ensucian).
"""
import argparse
import copy
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
import composer  # noqa: E402
import palette as P  # noqa: E402
import matcher  # noqa: E402
import registry  # noqa: E402
import theme  # noqa: E402
from archetypes import ARCHETYPES  # noqa: E402
from browser_util import launch_browser  # noqa: E402
from cases import AUTHOR  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LANGS = ("es", "en")
APPROVED_STATUS = "aprobado_copy"
PILLAR_NAMES = {"P1": "AGENTES A PRODUCCIÓN", "P2": "MULTIAGENTE CON CRITERIO",
                "P3": "GROUNDING REAL", "P4": "ROI Y GOBERNANZA"}
STEP_STYLE = (("✅", "#3EE08C"), ("🔎", "#2EE6F0"), ("❓", "#FFC53D"), ("🧑", "#D9661E"))
METRIC_COLORS = ("#3EE08C", "#2EE6F0", "#FFC53D")
LAYER_COLORS = ("#3EE08C", "#FFC53D", "#2EE6F0")
LABELS = {
    "es": {"cards": "Del código a la decisión", "metrics": "El caso de prueba",
           "layers": "Tres capas, en orden", "layer": "CAPA",
           "cta": "Lee el análisis completo →"},
    "en": {"cards": "From code to decision", "metrics": "The test case",
           "layers": "Three layers, in order", "layer": "LAYER",
           "cta": "Read the full analysis →"},
}


def split_step(text):
    """'Título: descripción' -> (título, descripción); sin ':' todo es título."""
    head, sep, tail = text.partition(":")
    return (head.strip(), tail.strip()) if sep else (text.strip(), "")


def short_ref(ref):
    """'Eser Kandogan et al. (2025). ... arXiv:2504.08148v1' -> 'Kandogan et al. (2025). arXiv:2504.08148'."""
    who = re.match(r"^(.*?)\s+et al\.\s+\((\d{4})\)", ref)
    arxiv = re.search(r"arXiv:(\d{4}\.\d{4,5})", ref)
    if not (who and arxiv):
        return ref
    last_name = who.group(1).split()[-1]
    return f"{last_name} et al. ({who.group(2)}). arXiv:{arxiv.group(1)}"


def _text(field, lang):
    return field[lang] if isinstance(field, dict) else field


JOURNEY_ACCENTS = ("orange", "purple", "teal", "blue")
BAR_COLORS = ("#3EE08C", "#2EE6F0", "#FFC53D")
DOT_STYLES = ("background:#FF5C7A;border:2px solid #FF5C7A", "background:#FFC53D;border:2px solid #FFC53D",
              "background:#8FA3B8;border:2px solid #8FA3B8", "background:transparent;border:2px dashed #8FA3B8")


def _legend(items, colors, lang):
    return "".join(f'<span style="margin:0 10px"><b style="color:{colors[i % len(colors)]}">{s["n"]}</b> '
                   f'{s["label"][lang]}</span>' for i, s in enumerate(items))


def _bar_html(segments, lang):
    """Barra segmentada A ESCALA: el ancho de cada tramo es proporcional a su cantidad."""
    segs = "".join(f'<div style="flex:{s["n"]} 1 0;min-width:0;background:{BAR_COLORS[i % 3]}"></div>'
                   for i, s in enumerate(segments))
    return (f'<div style="display:flex;gap:2px;height:16px;border-radius:8px;overflow:hidden;'
            f'margin-top:12px">{segs}</div>'
            f'<div style="font-size:13px;margin-top:8px;color:var(--mut)">{_legend(segments, BAR_COLORS, lang)}</div>')


def _dots_html(groups, lang):
    """Un cuadro por vacío, agrupado por severidad."""
    dots = "".join(f'<div style="width:22px;height:22px;border-radius:5px;{DOT_STYLES[i % 4]}"></div>'
                   for i, g in enumerate(groups) for _ in range(g["n"]))
    colors = ("#FF5C7A", "#FFC53D", "#8FA3B8", "#8FA3B8")
    return (f'<div style="display:flex;gap:6px;justify-content:center;margin-top:12px">{dots}</div>'
            f'<div style="font-size:13px;margin-top:8px;color:var(--mut)">{_legend(groups, colors, lang)}</div>')


def _layer_extra(layer, lang):
    if layer.get("bar"):
        return _bar_html(layer["bar"], lang)
    if layer.get("dots"):
        return _dots_html(layer["dots"], lang)
    return ""


def _build_layers_case(copy_doc, poster, lang):
    """Variante jerarquía de capas (bloque `poster_layers`): una capa por etapa del argumento."""
    layers = [{"tag": f"{LABELS[lang]['layer']} {i + 1}", "name": layer["name"][lang],
               "desc": layer["desc"][lang], "color": LAYER_COLORS[i % len(LAYER_COLORS)],
               "future": layer.get("future", False), "extra": _layer_extra(layer, lang)}
              for i, layer in enumerate(poster["layers"])]
    metrics = [{"value": m["value"], "label": m["label"][lang],
                "color": METRIC_COLORS[i % len(METRIC_COLORS)]}
               for i, m in enumerate(poster.get("metrics", []))]
    content = {
        **copy.deepcopy(AUTHOR),
        "kicker": PILLAR_NAMES.get(copy_doc["pillar"], copy_doc["pillar"]),
        "title": poster["title"][lang], "subtitle": poster["subtitle"][lang],
        "titles": {"funnel": LABELS[lang]["layers"], "metrics_row": LABELS[lang]["metrics"]},
        "layers": layers, "layers_fill": True, "metrics_row": metrics,
        "refs": [short_ref(r) for r in copy_doc["references"]],
        "cta": LABELS[lang]["cta"],
    }
    if poster.get("footnote"):
        content.update({"annotation": poster["footnote"][lang], "annotation_last": True})
    signals = {
        "structure_type": "hierarchy", "n_items": len(layers), "has_before_after": False,
        "has_metrics": False, "has_roles_evolution": False, "has_dates": False,
        "has_hub_center": False, "n_satellite_categories": 0, "has_recap_chain": False,
        "has_named_alternatives": False, "has_cycle": False,
    }
    return {"signals": signals, "content": content}


def _build_ring_case(copy_doc, poster, lang):
    """Variante anillo (bloque `poster_ring`): los 4 estados del bloque `poster` como ciclo
    con compuerta, y los límites del paper como panel lateral."""
    base = build_case(copy_doc, lang)["content"]
    subs = [x[lang] for x in poster.get("nodes_sub", [])]
    nodes = [{"name": c["title"], "icon": c["icon"], "edge": "",
              "sub": _two_lines(subs[i] if i < len(subs) else c["desc"])}
             for i, c in enumerate(base["steps_flow"])]
    gate = poster["gate"]
    items = [P.ok_pill(x["text"][lang], "blue") for x in poster["panel"]]
    strip = poster["strip"]
    journey = [(x[lang], accent) for x, accent in zip(poster["journey"], JOURNEY_ACCENTS)]
    content = {
        **copy.deepcopy(AUTHOR),
        "kicker": base["kicker"], "title": poster["title"][lang], "subtitle": poster["subtitle"][lang],
        "nodes": nodes,
        "center": {"title": poster["center"]["title"][lang], "sub": poster["center"]["sub"][lang]},
        "loop_label": poster["loop_label"][lang], "accent": "orange", "close_accent": "blue",
        "gate": (gate["question"][lang], gate["yes"][lang], gate["no"][lang]), "gate_edge": 2,
        "contrast": (strip["label"][lang], strip["before"][lang], strip["after"][lang]),
        "side_panel": ("💡", poster["panel_title"][lang], items, "blue"),
        "side_panel2": ("⚙️", poster["journey_title"][lang],
                        [P.ok_pill(t, acc) for t, acc in journey], "purple"),
        "cards": [(str(i + 1), c["icon"], c["title"][lang], c["claim"][lang], c["body"][lang],
                   "💡", ("Clave" if lang == "es" else "Key"), c["take"][lang], c["accent"])
                  for i, c in enumerate(poster.get("cards", []))],
        "metrics_row": [{"value": m["value"], "label": m["label"][lang],
                         "color": P.a(("green", "blue", "orange")[i % 3])}
                        for i, m in enumerate(poster.get("metrics", []))],
        "refs": [short_ref(r) for r in copy_doc["references"]], "cta": LABELS[lang]["cta"],
    }
    signals = {"structure_type": "cyclic_ring", "has_feedback_loop": True, "n_items": len(nodes),
               "has_gate": True, "has_metrics": True, "has_side_panel_warnings": True}
    return {"signals": signals, "content": content}


def _two_lines(text):
    words = text.split()
    half = len(words) // 2
    return text if len(words) < 3 else " ".join(words[:half]) + "\n" + " ".join(words[half:])


def build_case(copy_doc, lang, key="poster"):
    """Caso {signals, content} para el motor. No muta `copy_doc`."""
    if lang not in LANGS:
        raise ValueError(f"idioma no soportado: {lang!r} (usa {LANGS})")
    poster = copy_doc[key]
    if "layers" in poster:
        return _build_layers_case(copy_doc, poster, lang)
    if "panel" in poster:
        return _build_ring_case(copy_doc, poster, lang)
    steps = poster["steps"]
    steps_cards = []
    for i, step in enumerate(steps):
        title, desc = split_step(step[lang])
        icon, color = STEP_STYLE[i % len(STEP_STYLE)]
        steps_cards.append({"icon": icon, "title": title, "desc": desc, "color": color})
    metrics = [{"value": m["value"], "label": m["label"][lang],
                "color": METRIC_COLORS[i % len(METRIC_COLORS)]}
               for i, m in enumerate(poster.get("metrics", []))]
    content = {
        **copy.deepcopy(AUTHOR),
        "kicker": PILLAR_NAMES.get(copy_doc["pillar"], copy_doc["pillar"]),
        "title": poster["title"][lang],
        "subtitle": poster["subtitle"][lang],
        "titles": {"steps_flow": LABELS[lang]["cards"], "metrics_row": LABELS[lang]["metrics"]},
        "steps_flow": steps_cards,
        "metrics_row": metrics,
        "annotation": poster["footnote"][lang],
        "annotation_last": True,
        "refs": [short_ref(r) for r in copy_doc["references"]],
        "cta": LABELS[lang]["cta"],
    }
    signals = {
        "structure_type": "sequence", "n_items": len(steps), "has_before_after": False,
        "has_metrics": False, "has_roles_evolution": False, "has_dates": False,
        "has_hub_center": False, "n_satellite_categories": 0, "has_recap_chain": False,
        "has_named_alternatives": False, "has_cycle": False, "n_steps": len(steps_cards),
    }
    return {"signals": signals, "content": content}


def _cited(poster):
    for i, step in enumerate(poster.get("steps", [])):
        yield f"paso {i + 1}", step.get("claim_ids", [])
    for i, layer in enumerate(poster.get("layers", [])):
        yield f"capa {i + 1}", layer.get("claim_ids", [])
    for i, item in enumerate(poster.get("panel", [])):
        yield f"panel {i + 1}", item.get("claim_ids", [])
    yield "cadena", poster.get("journey_claim_ids", [])
    for i, card in enumerate(poster.get("cards", [])):
        yield f"card {i + 1}", card.get("claim_ids", [])
    for metric in poster.get("metrics", []):
        yield f"cifra {metric['value']}", metric.get("claim_ids", [])
    yield "nota al pie", poster.get("footnote", {}).get("claim_ids", [])


def validate(copy_doc, key="poster"):
    """Problemas que impiden renderizar (lista vacía = OK)."""
    problems = []
    if copy_doc.get("status") != APPROVED_STATUS:
        problems.append(f"el copy no está aprobado (status={copy_doc.get('status')!r}, "
                        f"se requiere {APPROVED_STATUS!r})")
    claims = {c["id"]: c for c in copy_doc.get("claims", [])}
    poster = copy_doc[key]
    for where, ids in _cited(poster):
        for cid in ids:
            if cid not in claims:
                problems.append(f"{where}: el claim {cid} no existe")
    for metric in poster.get("metrics", []):
        evidence = " ".join(claims[c]["evidence"] for c in metric.get("claim_ids", []) if c in claims)
        if not re.search(rf"(?<!\d){re.escape(metric['value'])}(?!\d)", evidence):
            problems.append(f"cifra {metric['value']}: no aparece en la evidencia de {metric.get('claim_ids')}")
    for lang in LANGS:
        for key in ("title", "subtitle") + (("footnote",) if "steps" in poster else ()):
            if not _text(poster.get(key, {}), lang):
                problems.append(f"falta poster.{key}.{lang}")
        for i, step in enumerate(poster.get("steps", [])):
            if not step.get(lang):
                problems.append(f"falta poster.steps[{i}].{lang}")
        for i, layer in enumerate(poster.get("layers", [])):
            for field in ("name", "desc"):
                if not layer.get(field, {}).get(lang):
                    problems.append(f"falta {key}.layers[{i}].{field}.{lang}")
    return problems


def propose_layout(case):
    return matcher.propose(case["signals"])


def render_html(case, theme_name="dark", layout="auto"):
    """HTML del póster. layout: 'auto' (propuesta del matcher), 'custom' o clave de arquetipo."""
    signals, content = case["signals"], case["content"]
    result = propose_layout(case)
    if layout == "auto":
        layout = "custom" if result["needs_composition"] else result["best"]["archetype"]
    extra_css = ""
    if layout == "custom":
        parts, _notes = composer.compose_custom(signals, content, registry.recurring_gaps())
    elif layout in ARCHETYPES:
        try:
            parts, extra_css = composer.assemble_known(layout, content)
        except KeyError as exc:
            raise ValueError(f"el contenido no alcanza para {layout}: falta {exc}") from exc
    else:
        raise ValueError(f"layout desconocido: {layout!r}")
    return theme.wrap("".join(parts), theme=theme_name, extra_css=extra_css)


def render_png(html_str, out_path):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = launch_browser(p)
        page = browser.new_page(viewport={"width": 1220, "height": 1520}, device_scale_factor=1.6)
        page.set_content(html_str)
        page.wait_for_timeout(300)
        # PNG estático = estado final: las animaciones finitas (entrada escalonada) se
        # terminan; las infinitas (pulsos) lanzan al terminar y se dejan correr.
        page.evaluate("document.getAnimations().forEach(a => { try { a.finish(); } catch (e) {} })")
        page.screenshot(path=out_path)
        browser.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("post_id")
    ap.add_argument("--layout", default="auto")
    ap.add_argument("--poster-key", default="poster",
                    help="bloque de copy.json a renderizar (poster | poster_layers); "
                         "la salida va a docs/posts/<id>/<poster-key>/")
    ap.add_argument("--theme", default=None, choices=("dark", "balanced", "master"),
                    help="por defecto: master para el anillo, dark para el resto")
    ap.add_argument("--log", action="store_true", help="registrar la decisión en registry.json")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):  # consola de Windows (cp1252) no imprime ▸ ni emojis
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    post_dir = os.path.join(ROOT, "docs", "posts", args.post_id)
    with open(os.path.join(post_dir, "copy.json"), encoding="utf-8") as f:
        copy_doc = json.load(f)
    problems = validate(copy_doc, args.poster_key)
    if problems:
        print("No se puede renderizar:\n- " + "\n- ".join(problems))
        return 2

    out_dir = os.path.join(post_dir, args.poster_key)
    os.makedirs(out_dir, exist_ok=True)
    for lang in LANGS:
        case = build_case(copy_doc, lang, args.poster_key)
        if lang == LANGS[0]:
            print(matcher.explain(propose_layout(case)))
        theme_name = args.theme or ("master" if "panel" in copy_doc[args.poster_key] else "dark")
        html_str = render_html(case, theme_name, args.layout)
        base = os.path.join(out_dir, f"poster_{lang}")
        with open(base + ".html", "w", encoding="utf-8") as f:
            f.write(html_str)
        render_png(html_str, base + ".png")
        print(f"-> {base}.png")
    if args.log:
        result = propose_layout(build_case(copy_doc, LANGS[0], args.poster_key))
        registry.log_decision(args.post_id, result, None, human_confirmed=False,
                              gaps=[f"{args.post_id}:sin_arquetipo_de_catalogo"])
        print("decisión registrada en registry.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
