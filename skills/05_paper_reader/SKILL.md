---
name: 05_paper_reader
description: Baja el texto completo de los papers de un slot del calendario (arXiv HTML, con PDF de respaldo) y lo condensa en un digest estructurado (problema, propuesta, hallazgos, cifras, límites, cada uno con cita literal y sección). Es la fuente de insumos del copywriter (04), que escribe sobre el paper completo y no sobre el abstract. No escribe copy.
---

# Skill 05: Paper Reader (slot del calendario → digest del paper completo)

## 🎯 Propósito y Rol
Darle al copywriter **material de primera mano**: lo que el paper realmente dice, no lo que el abstract resume. Esta skill **no valida abstracts ni escribe copy**: lee el texto completo de los 2+ papers del slot y entrega un **digest** estructurado con citas literales. Es el paso previo a `04_post_copywriter`.

Pipeline: `calendar.json` (slot) → **`paper_fulltext.py` (descarga)** → **esta skill (lectura)** → `04_post_copywriter` → póster animado.

## 📥 Entradas Requeridas
- **Un slot `paper`** de `docs/calendar/calendar.json` (por ejemplo `w1-mon`) con 2+ papers. `pendiente_papers` o `carrusel`: parar.
- **El pilar y el `pain_point` del slot**: orientan qué extraer (qué le sirve al líder Mid/Enterprise), no qué inventar.
- **Texto completo** por paper, en `docs/research_briefs/fulltext/<arxiv_id>.json`. Se obtiene con:
  ```
  python system/paper_fulltext.py --post w1-mon
  ```
  Baja de a un paper, con espera de cortesía, y usa caché (no repite descargas; `--force` para rehacer). Prefiere el HTML de arXiv (secciones limpias) y cae al PDF si no hay HTML.

## 📤 Salidas Producidas
`docs/posts/<post_id>/paper_digest.json` (el copywriter lo consume):

```json
{
  "version": 1,
  "post_id": "w1-mon",
  "pillar": "P3",
  "pain_point": "...",
  "papers": [
    {
      "arxiv_id": "2504.08148v1",
      "title": "...",
      "source": "html | pdf",
      "problem": "qué problema ataca, en 1-2 frases",
      "proposal": "qué propone o mide, en 1-2 frases",
      "method_steps": ["paso 1", "paso 2"],
      "findings": [
        {"id": "f1", "text": "...", "kind": "resultado_medido | propuesta | argumento",
         "quote": "frase literal del paper", "section": "V Results"}
      ],
      "numbers": [
        {"value": "12% → 4%", "context": "qué mide", "quote": "frase literal con la cifra",
         "section": "..."}
      ],
      "limits": [
        {"text": "...", "quote": "frase literal", "section": "7 Threats to Validity"}
      ],
      "for_the_leader": "qué decisión o pregunta de negocio ilumina, ligada al pain_point"
    }
  ],
  "cross_paper": {
    "agree": "en qué coinciden los papers",
    "tension": "dónde se contradicen o se complementan (o 'ninguna')",
    "gap": "qué pregunta del líder ninguno responde"
  },
  "warnings": ["..."]
}
```

## 🛡️ Reglas inquebrantables
1. **Cada hallazgo, cifra y límite lleva `quote` literal** copiada del texto completo (de `fulltext/<id>.json`, no de memoria) y su `section`. Sin cita literal, el ítem no entra.
2. **Verificar antes de entregar:**
   ```
   python system/paper_fulltext.py --verify docs/posts/<post_id>/paper_digest.json
   ```
   Falla si alguna cita no aparece en el texto del paper. Corregir las citas y repetir hasta que pase. **No entregar un digest sin verificar.**
3. **`kind` honesto:** `resultado_medido` solo si el paper reporta una medición (experimento, caso con datos); `propuesta` si plantea una arquitectura o método sin demostrarlo; `argumento` si es razonamiento o posición. Un caso de estudio exploratorio no es evidencia general.
4. **Los límites no son opcionales.** Cada paper debe traer al menos un `limits` (amenazas a la validez, alcance, dominio probado). Si el paper no declara ninguno, registrarlo en `warnings` ("sin límites declarados") en lugar de inventarlos.
5. **Cifras tal cual.** No redondear, convertir ni combinar números de papers distintos. El contexto de la cifra (qué se midió, sobre qué) va junto a ella.
6. **No escribir copy, hooks ni títulos.** Ese trabajo es de `04_post_copywriter`. Aquí solo hay análisis con evidencia.
7. **El abstract no es fuente de verdad.** Puede usarse para orientarse, pero lo que se cita sale de las secciones del cuerpo; si el abstract promete algo que el cuerpo no sostiene, anotarlo en `warnings`.

## ⚙️ Protocolo de Ejecución
1. **Cargar el slot** (`calendar.json`) y listar sus papers, pilar y `pain_point`.
2. **Descargar:** `python system/paper_fulltext.py --post <post_id>`. Revisar los avisos: `texto_corto` o `pdf_sin_secciones` indican texto incompleto o mal partido; en ese caso decirlo antes de seguir.
3. **Leer cada paper por secciones** (un paper a la vez; son ~10 mil tokens cada uno). Orden de lectura: Introducción → método/arquitectura → evaluación/resultados → discusión → amenazas a la validez/límites → conclusión.
4. **Extraer** problema, propuesta, pasos del método, 3-6 hallazgos, cifras y límites, siempre con cita literal.
5. **`for_the_leader`:** conectar cada paper con el `pain_point` del pilar en lenguaje de decisión (qué preguntaría un líder a su equipo o proveedor), sin exagerar lo que el paper demuestra.
6. **`cross_paper`:** contrastar los papers del slot (coincidencias, tensión, vacío). La tensión suele ser la mejor materia prima para un hook.
7. **Escribir** `paper_digest.json`, **verificar** con `--verify` y corregir hasta que pase.
8. **Entregar** un resumen corto a Cris: papers leídos, fuente (html/pdf), nº de hallazgos/cifras/límites, avisos y `cross_paper`. Luego `04_post_copywriter` toma el digest.

## 🔒 Límites
- **Las citas se verifican contra el texto extraído, no contra el PDF original.** El HTML de arXiv reemplaza las fórmulas por su texto LaTeX y omite las celdas de las tablas (se conservan los pies de figura/tabla): las cifras que solo viven en una tabla no se pueden citar desde este texto. Si hace falta, decirlo en `warnings` y que Cris consulte la tabla en el paper.
- **Un resumen de LLM sigue siendo interpretación.** `problem`, `proposal`, `for_the_leader` y `cross_paper` son síntesis; la evidencia son las citas. Cris revisa el digest antes de que alimente el post.
- Solo slots `paper`. El carrusel aún no tiene fuente definida.
- No modifica `calendar.json`.

## 📂 Archivos Asociados
- `system/paper_fulltext.py` — descarga, caché y verificación de citas (`--post`, `--ids`, `--force`, `--verify`).
- `system/test_paper_fulltext.py` — tests (`python -m pytest system/test_paper_fulltext.py`).
- `docs/research_briefs/fulltext/<arxiv_id>.json` — texto completo estructurado (caché).
- `docs/posts/<post_id>/paper_digest.json` — salida de esta skill.
- `skills/04_post_copywriter/SKILL.md` — siguiente paso.
