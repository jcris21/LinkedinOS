# LinkedinOS

Sistema de contenido automatizado de LinkedIn para posicionamiento como experto en IA
(Mid/Enterprise leaders): pipeline de skills + motor propio de pósters-diagrama animados.

## `skills/` y `brands/` — capa compartida con `Content-agentic-system` y `seo-aeo-agent`

Este repo reutiliza, sin reescribir, los mismos dos skills transversales que ya corren en
[`jcris21/Content-agentic-system`](https://github.com/jcris21/Content-agentic-system) y en
[`jcris21/seo-aeo-agent`](https://github.com/jcris21/seo-aeo-agent):

- **`skills/00_brand_icp_core`** — contexto de marca/voz/ICP, lee `brands/<brand_id>/brand_icp.json`.
- **`skills/01_content_researcher`** — research de tendencias/competidores/VoC filtrado por el ICP del brand activo.

`brands/` trae los perfiles de `creanovas` (voz/ICP completos) y `aileverest` (solo datos
estructurales confirmados; voz y psicografía marcados `[TODO]` — no generar copy real para
ese brand todavía). Útil si algún post de LinkedIn termina promocionando/anunciando CreaNovas
o AI Leverest Academy.

**Importante — esto no reemplaza A1/A2/B1 del blueprint:** `ai-positioning-foundation` (A1) y
`linkedin-brand-kit` (A2) siguen pendientes de construir, y son sobre el posicionamiento
**personal** de Cris (ICP: Mid/Enterprise leaders) — un brand distinto a creanovas/aileverest,
que todavía no tiene su propia carpeta en `brands/`. `linkedin-trend-scout` (B1) puede
apoyarse en `01_content_researcher` como base, pero el blueprint lo describe específicamente
como subagente con guardrails propios (nunca inventa datos/cifras, cita fuente, se detiene a
pedir aprobación de pilar) — revisar la spec corta en el blueprint antes de darlo por construido.

## Documentación

- [`docs/linkedin-thought-leader-os-blueprint.md`](docs/linkedin-thought-leader-os-blueprint.md) —
  blueprint general del pipeline (A1→B7), qué es agente/skill/workflow y por qué.
- [`docs/linkedin-animated-post-builder-SKILL.md`](docs/linkedin-animated-post-builder-SKILL.md) —
  spec completa del componente B3: arquetipos de diagrama, matching determinístico
  copy↔arquetipo, motor de animación (`offset-path` + captura frame-exacta), y el
  flujo de extracción de paleta/componentes desde imágenes de referencia "maestras".
- [`docs/first_principles.md`](docs/first_principles.md) — primera instancia de A1:
  descomposición del dominio en 4 pilares, pain points del ICP y mapa semanal de un
  piloto de 1 mes (sin copy/calendario todavía — eso es trabajo de B1→B5).
- [`docs/linkedin-trend-scout-arxiv-architecture.md`](docs/linkedin-trend-scout-arxiv-architecture.md) —
  extensión de B1: `system/arxiv_scout.py` trae un pool de papers de arXiv y usa
  Gemini para puntuar el fit de cada uno contra los 4 pilares de `first_principles.md`,
  una selección por pilar/semana (implementado y validado contra mocks; pendiente
  de correr con red real).
- [`docs/reference-poster-rakeshgohel-patterns.md`](docs/reference-poster-rakeshgohel-patterns.md) —
  ingeniería inversa de dos pósters de referencia (@rakeshgohel01) para B3: atributos
  visuales extraídos y los gaps concretos frente al sistema de pósters actual (flujo
  vertical con gates, swimlanes rotadas, donuts de proporción, mini-diagramas de
  comparación, barras de confianza, doble flujo con puente). El tratamiento de esos
  gaps **no** es una librería de componentes nueva — es criterio explícito, ver
  `linkedin-animated-post-builder-SKILL.md` §1.4. El gap #10 (el grafo en anillo vivía
  en un script suelto, `build_ring.py`) ya se cerró: es el arquetipo de catálogo
  `G_ciclo_retroalimentado`, ver tabla de abajo.

## `system/` — motor de render (código real, no las imágenes/videos generados)

| Archivo | Rol |
|---|---|
| `matcher.py` / `archetypes.py` / `registry.py` | Scoring determinístico copy↔arquetipo y registro de gaps/promociones |
| `composer.py` | Compone un layout desde módulos cuando ningún arquetipo califica; numera secciones y arma la barra de hitos |
| `modules.py` | Librería de bloques visuales reusables (header, hub, funnel, timeline, cards_grid, footer, etc.) |
| `graph.py` | Motor v3: layout de grafo en anillo con rutas SVG reales y pulsos animados vía CSS `offset-path` |
| `palette.py` | Vocabulario visual muestreado de referencias maestras: acentos, `pill_card`, `side_panel`, `journey` |
| `theme.py` | Temas `dark` / `balanced` / `master` (índigo-naranja, para el arquetipo `G_ciclo_retroalimentado`) |
| `cases.py` / `run_case.py` | Casos de prueba end-to-end por arquetipo (incl. `ciclo_agentico_ring`, el grafo en anillo ya integrado al catálogo) |
| `build_ring.py` | Script original del grafo en anillo — referencia histórica; el layout ya vive en `composer.py::_assemble_ring` |
| `render_anim.py` | Captura frame-exacta (Playwright + Web Animations API) → Ken Burns (ffmpeg) |

Los outputs generados (`out_*.html/png`, `*_kenburns.mp4`) no se versionan — son
reproducibles corriendo `run_case.py` / `build_ring.py` + `render_anim.py`.

## Por qué `offset-path` y no SMIL

`render_anim.py` pausa todas las animaciones con `document.getAnimations()` para capturar
frames exactos antes de aplicar el Ken Burns. SMIL (`<animateMotion>`) no aparece en esa
API y por lo tanto no se puede pausar ni posicionar en un frame específico — por eso los
pulsos que viajan por los conectores usan CSS `offset-path`, que sí es controlable por
WAAPI.
