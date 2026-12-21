# Arquitectura: arXiv Paper Scout (extensión de B1 · `linkedin-trend-scout`)

**Qué es:** arquitectura + implementación de referencia (`system/arxiv_scout.py` +
`system/arxiv_scout_config.json`). Especializa `B1 · linkedin-trend-scout` (ver
`linkedin-thought-leader-os-blueprint.md`) para una fuente concreta: papers de
arXiv, filtrados para que cada semana del piloto de `first_principles.md` traiga
**al menos una novedad real**, no solo el contenido esperado/de libro de texto.

**Decisión (Cris, 2026-12-21): sin n8n.** Todo el pipeline — fetch, parseo,
dedupe, filtro de frescura y scoring — corre como **un solo script Python**
(`system/arxiv_scout.py`), sin dependencia de una instancia n8n. El scoring es
rule-based (regex/keyword matching), no una llamada a un LLM, así el criterio
queda 100% auditable en el propio código — ver sección 5.

Input: el mapa semanal de `first_principles.md` (4 pilares). Output: 1-3 papers
candidatos por semana, cada uno con un resumen propio (nunca el abstract copiado
verbatim) y el ángulo de novedad detectado. Nunca selecciona solo y publica — se
detiene en un gate humano, igual que B1.

---

## 0. Por qué no se scrapea `arxiv.org/search` directamente

La URL que diste (`arxiv.org/search/?searchtype=all&query=ai+agent&...`) es la UI
humana de arXiv — la verifiqué y su `robots.txt` bloquea el fetch programático de
esa ruta. Scrapearla igual (headless browser, etc.) sería frágil y va contra las
reglas de uso del sitio.

**Fuente real a usar:** la API oficial de arXiv, `export.arxiv.org/api/query` —
diseñada exactamente para este caso de uso, con el mismo query semántico (`all:"ai
agent"`), más filtros por categoría (`cat:cs.AI`, `cat:cs.MA`, `cat:cs.CL`) y orden
por fecha (`sortBy=submittedDate`). Devuelve Atom/XML, no HTML — se parsea, no se
scrapea.

## 1. Mapeo de query por pilar (de `first_principles.md`)

| Semana | Pilar | Query arXiv (equivalente a `search_query=`) |
|---|---|---|
| 1 | P1 — Agentes a producción | `all:"agent" AND (all:"evaluation" OR all:"reliability" OR all:"production")` |
| 2 | P2 — Multiagente con criterio | `all:"multi-agent" AND (all:"orchestration" OR all:"planning" OR all:"coordination")` |
| 3 | P3 — Grounding real | `all:"agent" AND (all:"retrieval augmented" OR all:"tool use" OR all:"MCP")` |
| 4 | P4 — ROI y gobernanza | `all:"agent" AND (all:"productivity" OR all:"governance" OR all:"human-in-the-loop")` |

Estas combinaciones son un punto de partida razonable, no una verdad fija — se
ajustan según qué tan ruidosos/escasos sean los resultados reales de cada semana.

## 2. Pipeline (implementado en `system/arxiv_scout.py`)

```
[Fetch, por semana o --all]
    → GET export.arxiv.org/api/query?search_query=<de la tabla>&sortBy=submittedDate
      &sortOrder=descending&max_results=100   (urllib.request, con reintentos)
    → Atom XML
[Parseo — xml.etree.ElementTree]
    → registros: {id, title, summary, authors[], categories[], published, link}
[Filtro — determinístico]
    → descartar IDs ya usados en semanas/corridas anteriores
      (system/arxiv_seen.json, persiste entre corridas)
    → descartar más viejos que --days (default 14), con fallback a todo el set
      si nada fresco/no-visto calificó
[Scoring — 4 criterios rule-based, ver sección 3]
[Selección]
    → top --top (default 2) por semana que superen el umbral
[Output]
    → docs/research_briefs/week_<n>_candidates.md  (brief legible)
    → docs/research_briefs/week_<n>_raw.json       (abstract completo, para
      escribir a mano el resumen propio — nunca se publica el abstract crudo)
[Gate humano]
    → Cris revisa el .md y aprueba/descarta antes de que esto alimente
      B2 (hook-copywriter) — el script nunca hace ese paso por sí solo
```

Ni `arxiv_seen.json` ni `docs/research_briefs/` se versionan (son estado/output
generado, agregado a `.gitignore` igual que el resto de los outputs del repo).

## 3. Criterios de filtrado (rule-based, implementados en `score_candidate()` —
auditable leyendo el código, no una caja negra ni una llamada a un LLM)

Cada candidato se puntúa 0-2 en cuatro criterios (máximo 8):

1. **Relevancia al pilar de la semana** — cuenta cuántas `pillar_keywords` (en
   `arxiv_scout_config.json`, una lista por semana) aparecen en título+abstract:
   0 hits → 0, 1-2 → 1, 3+ → 2. El query de la tabla 1 ya pre-filtra por tema;
   esto desempata entre varios resultados.
2. **Señal de novedad** — cuenta frases de contraste ("unlike prior", "in
   contrast", "surprisingly", "we find that", "for the first time", etc.):
   0 → 0, 1 → 1, 2+ → 2. Esto es lo que evita cubrir solo lo esperado.
3. **Relevancia para el líder, no solo para el ingeniero** — cuenta términos de
   producción/costo/beneficio ("production", "deployed", "benchmark", "cost",
   "latency", "roi", "productivity"...) + 1 punto extra si hay una cifra con
   `%`/"x faster"/"times" (regex): 0 → 0, 1 → 1, 2+ → 2. Alineado con la propia
   voz de lab.aileverest ("números de producción", no promesas).
4. **Anti-redundancia** — si título o abstract contiene "survey", "a review of",
   "an overview of", "systematic review" → 0 (es un survey, no una novedad);
   si no → 2. Validado contra el fixture de prueba: un survey de orquestación
   multiagente cayó de 6/8 a 2/8 solo por este criterio, y quedó correctamente
   fuera del top-2.

Umbral de calificación: `--threshold` (default 5/8). Si ningún candidato de una
semana llega al umbral, el script **no inventa uno igual** — el `.md` generado
dice explícitamente "sin candidato que llegue al umbral" y muestra los mejor
puntuados marcados `(por debajo del umbral)`, para revisión manual o para ampliar
el query (misma guardrail que ya tiene B1: nunca inventa datos/cifras).

## 4. Formato de salida (lo que realmente escribe el script)

`docs/research_briefs/week_<n>_candidates.md` — un bloque por candidato:

```md
## <título del paper> [_(por debajo del umbral)_ si aplica]
- **arXiv ID / link:** <url>
- **Publicado:** <fecha>
- **Autores:** <hasta 4, + "et al." si hay más>
- **Extracto (<15 palabras, no es el resumen):** "<primeras 15 palabras>…"
- **Resumen (en mis palabras, no el abstract copiado):** `[TODO: completar a mano]`
- **Score:** <n>/8 — {desglose por criterio}
```

Por copyright, el script **nunca** escribe el abstract completo en el `.md` — solo
un extracto de <15 palabras. El abstract completo sí queda disponible en
`week_<n>_raw.json` (no versionado) para que la persona que escriba el resumen
("en mis palabras") lo tenga a mano, sin que ese texto termine publicado tal cual.

## 5. Modalidad de implementación

**Un solo script Python** (`system/arxiv_scout.py`), sin n8n: fetch, parseo,
dedupe, filtro de frescura y scoring corren en el mismo proceso. El scoring sigue
siendo determinístico/auditable — no delega el "criterio" a un LLM — por eso no
hace falta separarlo en un paso de skill aparte; ver sección 3.

Requiere solo la librería estándar de Python (sin `pip install`): `urllib`,
`xml.etree.ElementTree`, `argparse`, `json`, `re`.

**Importante — red:** el script necesita salida real a `export.arxiv.org`. Se
probó la lógica de parseo/scoring contra un fixture local (ver sección 7) porque
el sandbox donde se escribió este código no tiene esa salida de red — correrlo
desde tu propia máquina, un VM, o un cron real.

## 6. Condición de parada

El scout entrega los candidatos de la semana (aprobados o marcados "sin novedad
calificada") y termina — no decide el copy, no arma el post, no publica. Igual que
B1 en el blueprint original.

## 7. Estado y siguiente paso concreto

**Hecho:** `system/arxiv_scout.py` + `system/arxiv_scout_config.json` escritos y
probados — parseo del Atom XML y las 4 reglas de scoring validados contra un
fixture local de 3 entradas (una con lenguaje de contraste/cifra, una marcada
como survey, una con cifra pero sin lenguaje de contraste). El survey cayó
correctamente de 6/8 a 2/8 solo por el criterio de anti-redundancia y quedó
fuera del top-2 — el fixture no se versiona, era solo para la prueba.

**No hecho — requiere tu máquina/entorno con internet real:**

1. Correr `python3 system/arxiv_scout.py --week 1` (o `--all`) desde un entorno
   que sí llegue a `export.arxiv.org`, y revisar si el volumen/ruido de cada
   query de la tabla 1 es manejable con resultados reales (no solo el fixture).
2. Si el ruido es alto o hay pocos resultados, ajustar `query` o
   `pillar_keywords` en `arxiv_scout_config.json` — no requiere tocar el script.
3. Completar a mano el campo "Resumen (en mis palabras)" de cada candidato
   elegido antes de que pase a B2 (hook-copywriter) — ese paso sigue siendo
   humano, no automático.
4. Opcional: envolver `python3 system/arxiv_scout.py --all` en un cron local o
   en una Task programada de tu propia máquina si querés que corra solo, en vez
   de ejecutarlo a mano cada semana del piloto.
