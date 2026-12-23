"""Evaluador determinista de pósters: mide el HTML renderizado y comprueba que las
cifras del póster salgan de la evidencia citada. NO usa juez de visión.

Lo que NO mide (y lo dice en el informe, no lo finge):
  - claridad visual / jerarquía -> `revision_humana`
  - originalidad               -> `pendiente_memoria` (requiere el registro de pósters publicados)
  - fidelidad semántica        -> `pendiente_juez` (hueco para un juez de texto, p. ej. Jev,
                                  solo tras aprobación explícita de enviar texto a una API externa)

Uso:  python system/poster_eval.py w1-mon [--lang es|en|both]
Salida: docs/posts/<id>/poster/eval_<lang>.json
"""
import argparse
import io
import json
import os
import re
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PAGE_W, PAGE_H = 1220, 1520
MIN_FONT_HARD_PX = 10.0
MIN_FONT_WARN_PX = 12.0
CONTRAST_FAIL = 3.0
CONTRAST_WARN = 4.5
WORDS_WARN = 220
WORDS_FAIL = 300
OVERLAP_MIN_AREA_PX2 = 4.0

MEASURE_JS = """() => {
  const els = [], nodes = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const el = walker.currentNode.parentElement;
    if (!walker.currentNode.textContent.trim() || nodes.includes(el)) continue;
    if (['STYLE', 'SCRIPT'].includes(el.tagName)) continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    nodes.push(el);
  }
  nodes.forEach((el, idx) => {
    const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    els.push({idx, tag: el.tagName.toLowerCase(), text: el.innerText.trim(),
      font_px: parseFloat(cs.fontSize), color: cs.color,
      rect: {x: r.x, y: r.y, w: r.width, h: r.height},
      clipped: el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + 1,
      ancestors: nodes.map((o, j) => (o !== el && o.contains(el)) ? j : -1).filter(j => j >= 0)});
  });
  return els;
}"""


def finding(check, severity, detail, element, fix):
    return {"check": check, "severity": severity, "detail": detail, "element": element, "fix": fix}


def _label(e):
    return f"{e['tag']}: {e['text'][:40]!r}"


def _luminance(rgb):
    def lin(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg, bg):
    hi, lo = sorted((_luminance(fg), _luminance(bg)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def dominant_color(img):
    """Color de fondo = el más frecuente del recorte (el texto ocupa menos área)."""
    rgb = img.convert("RGB")
    quant = rgb.quantize(colors=8).convert("RGB")
    count, color = max(quant.getcolors(maxcolors=quant.width * quant.height))
    return color


def check_font_size(elements):
    out = []
    for e in elements:
        if e["font_px"] < MIN_FONT_HARD_PX:
            out.append(finding("tamano_fuente", "fail", f"{e['font_px']:.1f}px < {MIN_FONT_HARD_PX}px",
                               _label(e), "subir el tamaño o quitar el texto"))
        elif e["font_px"] < MIN_FONT_WARN_PX:
            out.append(finding("tamano_fuente", "warn", f"{e['font_px']:.1f}px < {MIN_FONT_WARN_PX}px "
                               "(ilegible en móvil al reducir el póster)", _label(e),
                               "subir a 12px o más"))
    return out


def check_contrast(elements):
    out = []
    for e in elements:
        ratio = contrast_ratio(e["color"], e["bg"])
        if ratio < CONTRAST_FAIL:
            out.append(finding("contraste", "fail", f"ratio {ratio:.2f} < {CONTRAST_FAIL}", _label(e),
                               "aclarar el texto u oscurecer el fondo"))
        elif ratio < CONTRAST_WARN:
            out.append(finding("contraste", "warn", f"ratio {ratio:.2f} < {CONTRAST_WARN}", _label(e),
                               "subir el contraste"))
    return out


def check_clipping(elements, page_w, page_h):
    out = []
    for e in elements:
        r = e["rect"]
        outside = r["x"] < -1 or r["y"] < -1 or r["x"] + r["w"] > page_w + 1 or r["y"] + r["h"] > page_h + 1
        if e["clipped"] or outside:
            why = "texto cortado por su contenedor" if e["clipped"] else "fuera del lienzo"
            out.append(finding("recorte", "fail", why, _label(e), "acortar el texto o ampliar el contenedor"))
    return out


def _intersection_area(a, b):
    w = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
    h = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
    return w * h if w > 0 and h > 0 else 0.0


def check_overlap(elements):
    out = []
    for i, a in enumerate(elements):
        for b in elements[i + 1:]:
            if a["idx"] in b["ancestors"] or b["idx"] in a["ancestors"]:
                continue
            if _intersection_area(a["rect"], b["rect"]) > OVERLAP_MIN_AREA_PX2:
                out.append(finding("solape", "fail", f"se solapa con {_label(b)}", _label(a),
                                   "separar los elementos o reducir el texto"))
    return out


def check_simplicity(elements):
    words = sum(len(e["text"].split()) for e in elements)
    if words > WORDS_FAIL:
        return [finding("simpleza", "fail", f"{words} palabras > {WORDS_FAIL}", "póster",
                        "recortar el texto: el detalle va al copy del feed")]
    if words > WORDS_WARN:
        return [finding("simpleza", "warn", f"{words} palabras > {WORDS_WARN}", "póster",
                        "recortar texto secundario")]
    return []


def _poster_texts(poster, lang):
    texts = [poster["title"][lang], poster["subtitle"][lang]]
    if "footnote" in poster:
        texts.append(poster["footnote"][lang])
    texts += [s[lang] for s in poster.get("steps", [])]
    texts += [i["text"][lang] for i in poster.get("panel", [])]
    texts += [j[lang] for j in poster.get("journey", [])]
    if poster.get("journey_title"):
        texts.append(poster["journey_title"][lang])
    for c in poster.get("cards", []):
        texts += [c[k][lang] for k in ("title", "claim", "body", "take")]
    for layer in poster.get("layers", []):
        texts += [layer["name"][lang], layer["desc"][lang]]
        for seg in layer.get("bar", []) + layer.get("dots", []):
            texts += [str(seg["n"]), seg["label"][lang]]
    for m in poster.get("metrics", []):
        texts += [m["value"], m["label"][lang]]
    return texts


def check_numbers_traceable(copy_doc, lang, key="poster"):
    """Toda cifra del póster debe aparecer en la evidencia de los claims que cita."""
    poster = copy_doc[key]
    cited = {c for s in poster.get("steps", []) + poster.get("layers", []) + poster.get("panel", [])
             for c in s.get("claim_ids", [])}
    cited |= {c for m in poster.get("metrics", []) for c in m.get("claim_ids", [])}
    cited |= set(poster.get("footnote", {}).get("claim_ids", []))
    cited |= set(poster.get("journey_claim_ids", []))
    cited |= {c for k in poster.get("cards", []) for c in k.get("claim_ids", [])}
    evidence = " ".join(c["evidence"] for c in copy_doc["claims"] if c["id"] in cited)
    out = []
    for text in _poster_texts(poster, lang):
        for token in re.findall(r"\d+(?:[.,]\d+)?", text):
            if not re.search(rf"(?<![\d.,]){re.escape(token)}(?!\d)", evidence):
                out.append(finding("cifra_sin_fuente", "fail",
                                   f"la cifra {token} no aparece en la evidencia citada", text[:50],
                                   "citar el claim correcto o quitar la cifra"))
    return out


def verdict(findings):
    severities = {f["severity"] for f in findings}
    if "fail" in severities:
        return "reprobado"
    return "revisar" if "warn" in severities else "aprobado_reglas"


def _dimension(findings, checks):
    mine = [f for f in findings if f["check"] in checks]
    return {"status": {"reprobado": "fail", "revisar": "warn", "aprobado_reglas": "pass"}[verdict(mine)],
            "findings": len(mine)}


def build_report(post_id, lang, elements, copy_doc, key="poster"):
    findings = (check_font_size(elements) + check_contrast(elements)
                + check_clipping(elements, PAGE_W, PAGE_H) + check_overlap(elements)
                + check_simplicity(elements) + check_numbers_traceable(copy_doc, lang, key))
    return {
        "post_id": post_id, "lang": lang, "verdict": verdict(findings),
        "dimensions": {
            "legibilidad": _dimension(findings, {"tamano_fuente", "contraste", "recorte", "solape"}),
            "simpleza": _dimension(findings, {"simpleza"}),
            "fidelidad_fuente": _dimension(findings, {"cifra_sin_fuente"}),
            "claridad_visual": {"status": "revision_humana",
                                "detail": "sin juez de visión: la revisa una persona sobre el PNG"},
            "originalidad": {"status": "pendiente_memoria",
                             "detail": "requiere el registro de pósters publicados"},
            "fidelidad_semantica": {"status": "pendiente_juez",
                                    "detail": "paráfrasis que cambian el sentido: pendiente de un juez de texto"},
        },
        "stats": {"elements": len(elements), "words": sum(len(e["text"].split()) for e in elements)},
        "findings": findings,
    }


def _parse_rgb(css):
    nums = re.findall(r"[\d.]+", css)[:3]
    return tuple(int(float(n)) for n in nums)


def measure_html(html_str):
    """Renderiza en estado final (animaciones terminadas) y devuelve los elementos medidos."""
    from playwright.sync_api import sync_playwright
    from browser_util import launch_browser
    with sync_playwright() as p:
        browser = launch_browser(p)
        page = browser.new_page(viewport={"width": PAGE_W, "height": PAGE_H}, device_scale_factor=1)
        page.set_content(html_str)
        page.wait_for_timeout(300)
        page.evaluate("document.getAnimations().forEach(a => { try { a.finish(); } catch (e) {} })")
        raw = page.evaluate(MEASURE_JS)
        shot = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
        browser.close()
    elements = []
    for e in raw:
        r = e["rect"]
        box = (max(0, int(r["x"])), max(0, int(r["y"])),
               min(PAGE_W, int(r["x"] + r["w"])), min(PAGE_H, int(r["y"] + r["h"])))
        bg = dominant_color(shot.crop(box)) if box[2] > box[0] and box[3] > box[1] else (0, 0, 0)
        elements.append({**e, "color": _parse_rgb(e["color"]), "bg": bg})
    return elements


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("post_id")
    ap.add_argument("--lang", default="both", choices=("es", "en", "both"))
    ap.add_argument("--poster-key", default="poster",
                    help="bloque de copy.json y carpeta de salida (poster | poster_layers)")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    post_dir = os.path.join(ROOT, "docs", "posts", args.post_id)
    with open(os.path.join(post_dir, "copy.json"), encoding="utf-8") as f:
        copy_doc = json.load(f)
    langs = ("es", "en") if args.lang == "both" else (args.lang,)
    exit_code = 0
    for lang in langs:
        html_path = os.path.join(post_dir, args.poster_key, f"poster_{lang}.html")
        with open(html_path, encoding="utf-8") as f:
            report = build_report(args.post_id, lang, measure_html(f.read()), copy_doc, args.poster_key)
        out = os.path.join(post_dir, args.poster_key, f"eval_{lang}.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f"[{lang}] {report['verdict']} · {report['stats']['words']} palabras · "
              f"{len(report['findings'])} hallazgos -> {out}")
        for item in report["findings"]:
            print(f"   {item['severity'].upper():4} {item['check']}: {item['detail']} ({item['element']})")
        exit_code = max(exit_code, 1 if report["verdict"] == "reprobado" else 0)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
