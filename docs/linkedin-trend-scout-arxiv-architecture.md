# Arquitectura: arXiv Paper Scout (extensión de B1 · `linkedin-trend-scout`)

**v2 — 2026-12-21.** Reemplaza el diseño v1 (4 queries por pilar + scoring
rule-based) tras feedback de Cris: ahora es **un solo pool compartido** + scoring
por **Gemini** en vez de regex. Implementación: `system/arxiv_scout.py` +
`system/arxiv_scout_config.json`.

Especializa `B1 · linkedin-trend-scout` (ver `linkedin-thought-leader-os-blueprint.md`)
para una fuente concreta: papers de arXiv, para que cada semana del piloto de
`first_principles.md` traiga **al menos una novedad real**, no solo lo esperado.
Nunca selecciona solo y publica — se detiene en un gate humano, igual que B1.

---

## 0. Por qué no se scrapea `arxiv.org/search` directamente

La URL que diste (`arxiv.org/search/?searchtype=all&query=ai+agent&...`) es la UI
humana de arXiv — verificado: su `robots.txt` bloquea el fetch programático de esa
ruta. **Fuente real:** la API oficial, `export.arxiv.org/api/query`, con el mismo
query semántico y el mismo tamaño/orden que pediste — ver sección 1. Devuelve
Atom/XML, no HTML: se parsea, no se scrapea.

## 1. Query (v2: uno solo, compartido por los 4 pilares)

Antes había 4 queries (uno por pilar). Ahora, por pedido explícito de Cris, es
**un solo pool** que replica tu URL:

| Parámetro de tu URL | Config (`arxiv_scout_config.json`) |
|---|---|
| `query=ai+agent` (sin comillas → AND de términos) | `"query": "all:ai AND all:agent"` |
| `size=50` | `"max_results": 150` — **Cris pidió ampliarlo** (50 es poco para que los 4 pilares, incluidos los nicho como P4, tengan candidatos reales) |
| `order=` (vacío → relevancia en la UI de arXiv) | `"sort": "relevance"` — **Cris eligió esta opción por ahora**; `"date"` (→ `sortBy=submittedDate`) queda disponible vía `--sort date` para una corrida futura |

Los 4 pilares (con su `description` para que el LLM evalúe fit, y su
`pain_point`, tomados tal cual de `first_principles.md`) viven en el mismo
config — no hay 4 queries, hay 4 *criterios de evaluación* sobre un solo pool.

## 2. Pipeline (implementado en `system/arxiv_scout.py`)

```
[Fetch — una sola vez]
    → GET export.arxiv.org/api/query?search_query=all:ai AND all:agent
      &max_results=150   (sin sortBy → relevancia; urllib.request, con reintentos)
    → Atom XML
[Parseo — xml.etree.ElementTree]
    → registros: {id, title, summary, authors[], published, link}
[Dedupe — determinístico]
    → descartar IDs ya elegidos en corridas anteriores (system/arxiv_seen.json)
[Scoring — Gemini, por lotes]
    → el pool se parte en lotes de `gemini_batch_size` (default 25) papers
    → 1 llamada a la API de Gemini por lote (NO 1 llamada por paper — más
      barato, más rápido, y mismo criterio aplicado a todo el lote a la vez)
    → cada llamada devuelve, por paper: fit score (0-8) + justificación por
      CADA uno de los 4 pilares, + resumen_propio (parafraseado, ya no es un
      TODO manual) + ángulo de novedad
[Selección — por pilar]
    → top `--top` (default 2) por pilar que superen `--threshold` (default 5/8)
    → si ninguno lo supera, se muestran los mejor puntuados marcados
      "(por debajo del umbral)" — nunca se inventa un candidato
[Output]
    → docs/research_briefs/week_<n>_candidates.md   (brief por pilar/semana)
    → docs/research_briefs/pool_raw.json            (pool completo + anotaciones
      de Gemini, para auditar o revisar a mano)
[Gate humano]
    → Cris revisa el resumen de Gemini (sugerido: no tomarlo como definitivo)
      y aprueba/descarta antes de que esto alimente B2 (hook-copywriter)
```

Ni `arxiv_seen.json` ni `docs/research_briefs/` se versionan (estado/output
generado, en `.gitignore`).

## 3. Criterios de scoring (ahora evaluados por Gemini, no por regex)

El prompt (`GEMINI_PROMPT_TMPL` en el script) le pide al modelo que puntúe cada
paper **contra cada uno de los 4 pilares**, 0-2 en los mismos 4 sub-criterios de
v1 (máx 8 por pilar):

1. **relevancia_pilar** — ¿el abstract realmente trata el tema de ESE pilar?
2. **novedad** — ¿reporta un hallazgo concreto que contrasta con trabajo previo,
   no solo "proponemos un framework"?
3. **relevancia_lider** — ¿conecta con una decisión de negocio o costo/beneficio
   medible, no solo interés técnico? (misma voz que lab.aileverest: "números de
   producción", no promesas)
4. **anti_redundancia** — 0 si es un survey/review genérico, 2 si no.

Diferencia clave respecto a v1: antes esto era rule-based (keyword matching,
100% determinístico y gratis). Ahora es juicio semántico real de un LLM — gana
en calidad de criterio (puede distinguir fit real de simple coincidencia de
palabras, y evaluar los 4 pilares a la vez sobre un pool genérico), pierde el
determinismo total: el prompt exige que el modelo devuelva una `justificacion`
corta junto a cada score (no solo el número), para que siga siendo auditable —
revisable leyendo el brief, aunque ya no sea "leyendo una función de Python".

Umbral: `--threshold` (default 5/8), igual que v1 — si nada califica para un
pilar, el `.md` lo dice explícitamente y muestra lo mejor disponible marcado
por debajo del umbral, nunca inventa un fit.

## 4. Formato de salida

`docs/research_briefs/week_<n>_candidates.md` — un bloque por candidato:

```md
## <título del paper> [_(por debajo del umbral)_ si aplica]
- **arXiv ID / link:** <url>
- **Publicado:** <fecha>
- **Autores:** <hasta 4, + "et al." si hay más>
- **Resumen (parafraseado por Gemini, revisar antes de usar):** <2-3 líneas>
- **Ángulo de novedad:** <1 línea>
- **Score:** <n>/8 — <justificación de Gemini>
```

El resumen ya **no** es un `[TODO: completar a mano]` como en v1 — lo escribe
Gemini, parafraseado (nunca el abstract copiado verbatim, instrucción explícita
del prompt). Aun así, es un resumen generado, no verificado línea por línea —
revisarlo antes de que alimente B2, mismo gate humano de siempre.

## 5. Modalidad de implementación

**Un solo script Python**, sin n8n (se mantiene esa decisión). Nueva dependencia
respecto a v1: el paquete `google-genai` y una `GEMINI_API_KEY` propia (hay
costo por corrida — una llamada por cada ~25 papers del pool, no por paper
individual). Librería estándar para todo lo demás (`urllib`, `xml.etree`,
`argparse`, `json`).

```
pip install google-genai
export GEMINI_API_KEY=...   # https://aistudio.google.com/apikey
python3 system/arxiv_scout.py
```

**Importante — red:** el script necesita salida real a `export.arxiv.org` Y a
`generativelanguage.googleapis.com`. Confirmado que **ninguna de las dos** es
alcanzable desde el sandbox donde se escribió este código (la primera falla por
DNS, la segunda devuelve `403 request blocked` del proxy del sandbox) — correrlo
desde tu propia máquina, VM o cron con internet real.

## 6. Condición de parada

El scout entrega los candidatos por pilar (calificados o marcados "sin novedad
calificada") y termina — no decide el copy, no arma el post, no publica. Igual
que B1 en el blueprint original.

## 7. Estado y siguiente paso concreto

**Hecho — validado sin red real, con mocks:**
- Fetch/parseo del Atom XML: probado contra un fixture local de 5 papers
  (uno por pilar + un survey) — sin cambios de fondo respecto a v1, ya
  validado antes.
- Chunking + merge de resultados por lotes: probado forzando `batch_size=2`
  sobre 5 papers (3 lotes) con una función de Gemini simulada — los resultados
  de los 3 lotes se combinan correctamente.
- Ranking + selección por pilar + umbral: probado con dos escenarios — (a) cada
  paper con un pilar claramente ganador → cada semana mostró exactamente ese
  candidato; (b) ningún paper superando el umbral en un pilar → el brief mostró
  correctamente "sin candidato que llegue al umbral" + los 2 mejor puntuados
  marcados "(por debajo del umbral)".
- El survey de prueba quedó con scores bajos en los 4 pilares (anti-redundancia)
  y nunca apareció en ningún brief, en ningún escenario.

**No hecho — requiere tu máquina/entorno con internet real y tu API key:**

1. Instalar `google-genai` y configurar `GEMINI_API_KEY`, correr
   `python3 system/arxiv_scout.py` una vez y revisar si el pool de 150
   (ordenado por relevancia) trae candidatos razonables para los 4 pilares, o
   si algún pilar nicho (P3/P4) queda corto.
2. Si algún pilar queda sin candidatos reales, hay dos palancas sin tocar
   código: subir `max_results`, o pasar a `"sort": "date"` para traer papers
   más recientes en vez de los más "relevantes" (que pueden ser viejos y muy
   citados).
3. Revisar el resumen/ángulo de novedad que escribe Gemini antes de que pase a
   B2 — sigue siendo un paso humano.
4. Confirmar que `gemini-2.5-flash` (el modelo default en el config) sigue
   disponible en tu cuenta de Gemini — los nombres de modelo cambian con el
   tiempo; si falla, `--model <otro>` lo reemplaza sin tocar el script.
