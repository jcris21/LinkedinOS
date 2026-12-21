# Arquitectura: arXiv Paper Scout (extensión de B1 · `linkedin-trend-scout`)

**Qué es:** un plan/diseño de arquitectura — no el scraper implementado todavía.
Especializa `B1 · linkedin-trend-scout` (ver `linkedin-thought-leader-os-blueprint.md`)
para una fuente concreta: papers de arXiv, filtrados para que cada semana del
piloto de `first_principles.md` traiga **al menos una novedad real**, no solo el
contenido esperado/de libro de texto.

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

## 2. Pipeline

```
[Fetch semanal, programado]
    → GET export.arxiv.org/api/query?search_query=<de la tabla>&sortBy=submittedDate
      &sortOrder=descending&max_results=100
    → Atom XML
[Parseo]
    → registros: {id, title, summary, authors[], categories[], published, updated, link}
[Filtro barato — determinístico]
    → descartar IDs ya usados en semanas anteriores (lista "ya vistos", evita
      repetir el mismo paper dos veces en el piloto)
    → descartar más viejos que ~14 días, salvo que nada fresco califique
[Scoring por criterios — requiere criterio, no es puramente determinístico]
    → ver sección 3
[Selección]
    → top 1-3 por semana, con resumen propio + ángulo de novedad
[Gate humano]
    → Cris aprueba/descarta antes de que esto alimente B2 (hook-copywriter)
```

## 3. Criterios de filtrado (definidos explícitamente, para que el "criterio" sea
auditable y no una caja negra)

Cada candidato se puntúa 0-2 en cuatro criterios (máximo 8):

1. **Relevancia al pilar de la semana** — ya filtrado en gran parte por el query
   de la tabla 1; el scoring aquí es para desempatar entre varios resultados.
2. **Señal de novedad** — el abstract reporta un resultado concreto, un hallazgo
   que contrasta con trabajo previo, o una métrica/cifra — no solo "proponemos un
   framework para X" sin evidencia. Esto es lo que evita cubrir solo lo esperado.
3. **Relevancia para el líder, no solo para el ingeniero** — el abstract conecta
   con una decisión o un costo/beneficio medible (alineado con la propia voz de
   lab.aileverest: "números de producción", no promesas) — más puntaje que un
   paper puramente teórico.
4. **Anti-redundancia** — no es un resumen más de algo ya ampliamente cubierto
   (ej. "qué es RAG"); prioriza lo que un líder Mid/Enterprise probablemente no
   haya visto ya en su feed.

Umbral de calificación: ≥5/8. Si ningún candidato de una semana llega al umbral,
el scout **no inventa uno igual** — reporta que esa semana no tiene novedad
calificada y pide ampliar el query o aceptar un paper por debajo del umbral,
marcado como tal (misma guardrail que ya tiene B1: nunca inventa datos/cifras).

## 4. Formato de salida

Reutiliza el template ya existente en este repo
(`skills/01_content_researcher/templates/research_brief.md`), con una sección
añadida por candidato:

```md
## Candidato arXiv — Semana <n> (Pilar <P#>)
- **Título:** <título del paper>
- **arXiv ID / link:** <id> — <url>
- **Resumen (en mis palabras, no el abstract copiado):** <2-3 líneas>
- **Ángulo de novedad:** <qué contradice/añade a lo ya esperado>
- **Por qué le importa a un líder Mid/Enterprise:** <conexión a decisión/costo>
- **Score:** <n>/8 — <criterio más fuerte>
```

Importante por copyright: nunca se reproduce el abstract textual más allá de una
cita corta (<15 palabras) — se parafrasea, igual que se exige en cualquier research
hecho con WebSearch.

## 5. Modalidad de implementación (aplicando el mismo criterio agente-vs-workflow
del blueprint, sección 1)

| Paso | Naturaleza | Modalidad recomendada |
|---|---|---|
| Fetch + parseo Atom→JSON | Secuencia fija, sin ambigüedad | **n8n** (HTTP Request + XML/Code node), programado semanal — mismo stack que ya usás para B5/B6 |
| Dedupe + filtro de fecha | Regla fija | **n8n** (Filter node sobre una lista "ya vistos" en Airtable) |
| Scoring por los 4 criterios + resumen propio | Requiere juicio real sobre texto (no hay regla fija que distinga "novedad" de "no novedad") | **Skill de Claude** — extensión de `linkedin-trend-scout`, no n8n puro |
| Gate humano | — | Igual que B6: 1-click, nunca automático |

Esto es consistente con cómo el blueprint ya decidió B1 (subagente de research,
no workflow puro) — aquí la única diferencia es que la *fuente* (arXiv) sí tiene
una parte 100% determinística (fetch/parseo/dedupe) que conviene sacar del agente
y dejar en n8n, para no gastar criterio de Claude en tareas mecánicas.

## 6. Condición de parada

El scout entrega los candidatos de la semana (aprobados o marcados "sin novedad
calificada") y termina — no decide el copy, no arma el post, no publica. Igual que
B1 en el blueprint original.

## 7. Siguiente paso concreto

1. Validar las 4 queries de la tabla 1 contra resultados reales de la API (correr
   un fetch de prueba por pilar, revisar a mano si el ruido es manejable).
2. Si el ruido es alto, ajustar query o agregar categoría (`cat:cs.MA`, etc.).
3. Construir el nodo n8n de fetch+parseo+dedupe para la Semana 1 primero, antes de
   automatizar las 4.
4. Recién ahí formalizar el scoring como extensión de la skill `linkedin-trend-scout`
   en `/mnt/skills`, siguiendo el mismo flujo de testeo que ya usás (sección 7 del
   blueprint).
