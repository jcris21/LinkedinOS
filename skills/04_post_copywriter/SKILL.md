---
name: 04_post_copywriter
description: Convierte un slot de paper del calendario editorial (pilar + pain point + 2+ papers) en el paquete de copy del post, en ES y EN; un hook recomendado y una alternativa (3 variantes solo si se piden), título y subtítulo del póster, 2-4 pasos que estructuran el diagrama y el texto del feed. Escribe sobre el digest del texto completo de los papers (skill 05) y cada afirmación queda trazada a una cita literal. Es el paso B2 del pipeline y la entrada del póster animado (B3). No publica ni diagrama.
---

# Skill 04: Post Copywriter (slot del calendario → paquete de copy)

## 🎯 Propósito y Rol
Tomar **un slot `paper` de `calendar.json`** y escribir el copy del post: lo que dice el hook, el póster y el texto del feed. Es el paso **B2** del pipeline (`calendar_gen.py` → **esta skill** → `linkedin-animated-post-builder` → QA). **No** diagrama, **no** renderiza, **no** publica y **no** modifica `calendar.json`.

## 📥 Entradas Requeridas
- **Un slot** de `docs/calendar/calendar.json`, por su `id` (por ejemplo `w1-mon`). Debe tener `source_type: paper`. Campos que se usan: `pillar`, `pillar_label`, `pain_point`, `papers[]`, `date`.
  - Si `status` es `pendiente_papers`: **parar y avisar**. No escribir con menos de 2 papers.
  - Si es `carrusel`: **fuera de alcance** (el brief del carrusel está "por definir").
- **Digest del texto completo** del slot: `docs/posts/<post_id>/paper_digest.json`, producido por `05_paper_reader` (que baja y lee los papers completos). Es la **única fuente de afirmaciones**: hallazgos, cifras y límites con cita literal y sección. **Sin digest verificado (`paper_fulltext.py --verify` en verde), parar** y correr primero `05_paper_reader`. `resumen_propio` y los abstracts no son fuente: no se citan.
- **Voz y posicionamiento** (ver "Voz" abajo).
- **Idiomas:** ES y EN siempre (regla del pipeline).

## 📤 Salidas Producidas
Por slot, en `docs/posts/<post_id>/` (por ejemplo `docs/posts/w1-mon/`):
- `copy.json` — contrato hacia el póster animado (esquema abajo).
- `copy.md` — vista legible para que Cris elija y edite.

```json
{
  "version": 1,
  "post_id": "w1-mon",
  "pillar": "P3",
  "pain_point": "...",
  "date": "2027-01-04",
  "status": "borrador",
  "hooks": [
    {"n": 1, "type": "contraintuitivo | dato_insight | historia_corta",
     "es": "...", "en": "..."}
  ],
  "recommended_hook": {"n": 2, "reason": "..."},
  "chosen_hook": null,
  "poster": {
    "title":    {"es": "...", "en": "..."},
    "subtitle": {"es": "...", "en": "..."},
    "steps":    [{"es": "...", "en": "...", "claim_ids": ["c1"]}],
    "diagram_hint": "secuencia | jerarquia | comparacion | decision | linea_de_tiempo"
  },
  "feed_copy": {"es": "...", "en": "..."},
  "claims": [
    {"id": "c1", "text": "...", "paper_id": "<arxiv_id>", "digest_ref": "<arxiv_id>:f1 | <arxiv_id>:numbers[0] | <arxiv_id>:limits[0]",
     "evidence": "<cita literal del digest>", "section": "<sección del paper>",
     "kind": "resultado_medido | propuesta | argumento | limite"}
  ],
  "references": ["Autor et al. (2026). Título. arXiv:..."],
  "open_questions": ["..."]
}
```

## 🛡️ Reglas inquebrantables
1. **Cada afirmación factual sale del digest.** Todo `step` o frase del póster que afirme algo del paper (resultado, método, cifra) lleva `claim_ids`, y cada claim apunta a un ítem del digest (`digest_ref`) y copia su `evidence` literal y su `section`. Sin ítem en el digest, la afirmación no entra.
2. **Cero cifras inventadas.** Un número aparece solo si está en `numbers` del digest, con su contexto (qué se midió, sobre qué); si es ilustrativo, se marca `(ilustrativo)`. Nunca redondear, combinar ni "mejorar" un resultado.
3. **Respetar el `kind` del digest.** Un hallazgo `propuesta` o `argumento` no se presenta como resultado: el copy usa "propone / plantea / argumenta", no "demuestra / prueba". Solo `resultado_medido` admite verbos de resultado, y un caso de estudio exploratorio no se generaliza.
3b. **Los límites del digest se registran, no se publican.** Quedan en la tabla de claims (control interno y revisión humana), pero el póster y el copy del feed no llevan avisos de guardrail ("lo que no prueba", "caso educativo", "sin métricas"). Ese espacio se llena con otros hallazgos, componentes o cifras citadas del digest que refuercen el mensaje central. Decisión de Cris.
4. **Cero clichés corporativos** (regla de `00_brand_icp_core`): nada de "revolucionario", "disruptivo", "el futuro de…" sin respaldo numérico o metodológico.
5. **Anclar a una decisión de negocio.** El ICP son líderes Mid/Enterprise, no ingenieros: cada post termina en una pregunta o decisión que el líder puede llevar a su equipo (especialmente P4).
6. **Los papers son evidencia, no el protagonista.** El post responde al `pain_point` del pilar; los 2+ papers lo respaldan. No hacer un resumen de paper.
7. **Original.** No copiar estructura ni frases de posts ajenos.
8. **ES + EN siempre**, mismo contenido y mismos `claim_ids`; no traducir literal si suena forzado.

## 🗣️ Voz (qué hay y qué no hay documentado)
- **Hay:** el posicionamiento aprobado de Cris (`docs/first_principles.md` §4: "menos promesas, más decisiones medibles") y la disciplina de `lab.aileverest.online` ("de promesa a número medible"). Usar eso.
- **Referencia de tono (Cris, aún no definitiva):** el estilo de `/justinwelsh`: líneas cortas, una idea por línea, lenguaje simple, números concretos, sin jerga. Es una referencia general de estilo, **no se copia contenido ni frases**, y no se ha leído su perfil: si se quiere fidelidad, Cris aporta 2-3 posts de ejemplo. Anotar en `tone_reference` y `open_questions` que la voz sigue sin cerrarse.
- **No hay:** una guía de voz de LinkedIn de Cris. `brands/aileverest/brand_voice_guide.md` tiene voz y tono en **PENDIENTE**, y es para la marca B2C de la academia (no para el perfil de Cris). **No inventar** personalidad, frases ancla ni palabras prohibidas. Si el usuario no las dio, escribir con tono directo y técnico y listar en `open_questions` que la voz de LinkedIn de Cris está sin definir.

## ⚙️ Protocolo de Ejecución
1. **Cargar el slot** y validar (`paper`, no `pendiente_papers`, 2+ papers). Mostrar pilar, `pain_point` y los títulos de los papers.
2. **Cargar `paper_digest.json`.** Si no existe o no pasó `--verify`, parar y pedir correr `05_paper_reader`. Revisar sus `warnings` y `cross_paper`.
3. **Tabla de claims:** elegir 3-6 ítems del digest (hallazgos, cifras, límites) como claims, cada uno con su `digest_ref`, `evidence` literal y `section`. Registrar al menos un límite (solo en la tabla; no se renderiza).
4. **Elegir el ángulo:** la tensión entre el `pain_point` del líder y lo que dicen los papers; partir de `cross_paper.tension` y `gap` (la contradicción suele ser el mejor hook).
5. **Escribir 1 hook recomendado y 1 alternativa de otro tipo** (contraintuitivo, dato + insight o historia corta/escenario). Cada uno ≤ 2 líneas, fuerte **antes del "ver más"** (primeras ~2 líneas), y es lo que abre el `feed_copy`. Decir por qué se recomienda. Solo se entregan 3 si Cris lo pide (por ejemplo, para comparar tipos de hook): en el piloto cada slot sale una vez y más variantes mezclan lo que se quiere medir.
6. **Escribir el paquete del póster:** `title` corto y afirmativo; `subtitle` que reformula el argumento (frecuentemente "A → B → C"); 2-4 `steps` que estructuran el diagrama; `diagram_hint` según la forma de la información (secuencia, jerarquía, comparación, decisión, línea de tiempo).
7. **Escribir `feed_copy`** (el texto fuera del video): hook elegido, 2-4 líneas de desarrollo, pregunta final para el líder, referencias de todos los papers del slot (`pillar_papers.format_refs`).
8. **Autochequeo** antes de entregar: ¿cada `claim_id` apunta a un `digest_ref` con evidencia? ¿hay cifras que no estén en `numbers` del digest? ¿hay "demuestra" donde el `kind` es propuesta o argumento? ¿el post reconoce un límite? ¿ES y EN dicen lo mismo? Corregir antes de mostrar.
9. **Escribir `copy.json` y `copy.md`** y mostrar a Cris los 3 hooks + la recomendación + `open_questions`.
10. **Compuerta humana:** Cris elige el hook (`chosen_hook`) y edita. **Hasta que lo haga, `status` queda `borrador`.** Solo con `chosen_hook` definido el paquete pasa al póster animado.

## 🔒 Límites
- **Las citas están verificadas contra el texto extraído, no contra el PDF original.** Las cifras que solo viven en una tabla del paper pueden no estar en el digest (ver límites de `05_paper_reader`). Antes de publicar, Cris (o `linkedin-post-qa-brand-check`) contrasta los resultados clave con el paper.
- **No avanza `calendar.json`.** Marcar un post como `aprobado` o `publicado` lo hace una persona. Queda pendiente decidir si `calendar.json` incorpora los estados `borrador`/`aprobado`.
- **Reflexión acotada:** si QA devuelve el copy con feedback, máximo 2 ciclos antes de escalar a revisión humana (blueprint, B4).
- Solo slots `paper`. El carrusel espera su propio brief.

## 📂 Archivos Asociados
- `docs/calendar/calendar.json` — entrada (un slot).
- `docs/posts/<post_id>/paper_digest.json` — digest del texto completo (salida de `skills/05_paper_reader`).
- `docs/research_briefs/pillar_papers.json` — papers por pilar, referencias.
- `docs/posts/<post_id>/copy.json` + `copy.md` — salida de esta skill.
- `docs/linkedin-animated-post-builder-SKILL.md` — siguiente paso (consume `poster.*` y `feed_copy`).
- `skills/00_brand_icp_core/SKILL.md` — reglas de marca y cero clichés.
