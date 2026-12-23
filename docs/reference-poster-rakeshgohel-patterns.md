# Reverse engineering: pósters de referencia (@rakeshgohel01)

**Qué es este doc:** ingeniería inversa de dos pósters de LinkedIn que Cris compartió como
referencia visual — (A) "The Architecture of Self-Correcting Memory" y (B) "JEV vs LLM —
When to use which, in 60 seconds" —, más el cruce contra lo que
`B3 · linkedin-animated-post-builder` (`system/*.py`) puede producir hoy. Objetivo: decidir
qué patrones nuevos vale la pena incorporar al sistema de pósters y cuáles no.

No es una crítica a los pósters — es una lista de piezas de diseño reutilizables, igual
que se hizo antes con los dos "pósters maestro" ADLC/"What Is an AI Harness?" (ver
`system/palette.py`, que nació de ese mismo ejercicio).

---

## 1. Póster A — "The Architecture of Self-Correcting Memory"

### 1.1 Composición / grid
- Formato aprox. 4:5 (más cuadrado que el 1080×1350 actual, pero compatible).
- Marco único: un borde fino redondeado envuelve **todo** el cuerpo del póster (título
  incluido), no solo el diagrama — a diferencia del sistema actual, donde el título vive
  fuera de cualquier caja.
- Dentro del marco, de arriba a abajo: título + subtítulo centrados → diagrama de flujo
  vertical con ramificaciones → fila de iconos de fuentes de datos → dos paneles de
  comparación/métricas en fila → banner de marca de ancho completo.
- El diagrama central es **rectilíneo y vertical** (arriba→abajo, con quiebres), no radial.

### 1.2 Tipografía
- Título: sans serif muy bold (peso ~800-900), azul marino oscuro saturado, letras
  grandes, interlineado apretado. Subtítulo: mismo tono, peso medio, una talla más chica.
- Texto de nodos/cajas: bold corto (título) + línea secundaria más clara — igual que
  `gnode`/`pill_card` ya existentes.
- Etiquetas laterales rotadas 90°: bold, naranja, mayúsculas/versalitas.

### 1.3 Paleta de color
- Azul marino saturado para texto, cajas de nodo y el banner — equivalente al
  `INK`/`DEEP` ya medido en `palette.py` (índigo saturado, no navy plano).
- **Un solo acento** naranja/ámbar para todo lo demás (rombos, conectores, puntos,
  etiquetas). No hay segundo/tercer acento como en el sistema actual (`ACCENTS` tiene 6
  tonos); la densidad viene de repetir un acento, no de rotarlos por sección.
- Fondo del diagrama blanco/gris muy claro, cajas blancas con borde fino — igual que el
  tema "balanced" actual.

### 1.4 Iconografía y chips
- Fila de "fuentes de entrada" (Source Code, Wiki Documents, API Schema, Database State,
  External Services): chips pequeños, icono + una línea de texto, en fila horizontal —
  más livianos que una `cards_grid` completa (sin claim/body, solo icono+label).
- Iconos dentro de cada nodo del flujo, mismo rol que `gicon` en `graph.py`.

### 1.5 Estilo de conectores
- Línea de puntos naranjas densos ("trail de cuentas") entre nodos, no una línea sólida
  con una sola flecha — distinto del arco SVG + pulso viajero de `ring_flow()` (ahí el
  trail *es* la animación; acá el trail es parte del diseño estático, con o sin ella).
- **Dos** rombos de decisión en puntos distintos del flujo (no uno solo), cada uno con
  dos salidas Sí/No — mismo concepto que `gate_block()` pero **encadenado en serie**.

### 1.6 Paneles de cierre (comparación + stats)
- **"Traditional vs Self-correcting Memory"**: no son dos columnas de bullets (como
  `compare2()`) — son dos mini-diagramas de flujo, uno por lado. Comparación *de forma*,
  no de lista.
- **"Evaluation Result"**: dos anillos/donuts de proporción (Stale Claims, Hallucinated
  Claims), leyenda "Without claims ↔ With claims". No existe ningún primitivo de gráfico
  radial hoy — `metrics_row()` solo imprime un número grande.
- **"Self-correction in One Run"**: pares "antes → después" con flecha (17%→77%,
  0%→98%), distinto de una celda de `metrics_row` (un solo valor).

### 1.7 Footer de marca
- Banner de ancho completo, azul marino sólido, DOS elementos: CTA a la izquierda
  ("Follow... | Join my newsletter...") y avatar+handle a la derecha — más minimalista
  que el `footer()` actual (3 columnas: refs | avatar+nombre+rol | CTA).

---

## 2. Póster B — "JEV vs LLM"

### 2.1 Composición / grid
- Título gigante centrado ("JEV vs LLM"), subtítulo naranja debajo ("When to use which,
  in 60 seconds") — mismo lenguaje tipográfico que el póster A (misma cuenta, mismo
  sistema de marca).
- Estructura en 3 filas de paneles, no un solo diagrama central:
  1. **Dos columnas de flujo completas** (JEV y LLM), cada una su propio diagrama desde
     el input hasta la decisión, conectadas por un puente central horizontal.
  2. Dos paneles de apoyo: "JEV's three decision primitives" (3 sub-cards) y "Real agent
     use cases" (lista icono+pregunta).
  3. Dos paneles de checklist con fondo tintado sólido: "Use JEV When" (verde) / "Use LLM
     When" (azul).
  4. Footer de marca, mismo banner que el póster A.

### 2.2 Patrón nuevo: doble flujo independiente + puente
- A diferencia de A (un solo flujo central), B pone **dos arquitecturas completas lado a
  lado** desde el arranque del póster, no un panel de comparación al final. Un conector
  horizontal central ("Same Context", icono ⇄ + documento) las une, con la leyenda "Same
  input. Different interface. Different outcomes."
- Cada columna es su propio mini-flujo vertical con nodos propios (Input/Context →
  pasos → decisión), badge de categoría arriba a la derecha ("Bounded" / "Open-Ended"), y
  su propio renglón de "Cost Model" al pie.

### 2.3 Patrón nuevo: abanico de N ramas (no solo binario)
- El nodo "JEV: Evaluate multiple questions (in parallel)" se abre en **4 preguntas en
  paralelo** (Urgent? / Owner? / Risk? / Complete?), no una cadena secuencial de 2
  salidas. Cada hoja trae su propio valor con una **barra de confianza lineal**
  (0.91, 0.06, "High", 0.04) — un progress-bar horizontal, no un donut.

### 2.4 Patrón nuevo: bloque de código/JSON embebido
- El nodo "Text / JSON output" del lado LLM muestra un recuadro monoespaciado con un
  ejemplo de salida JSON real (`{"urgent": true, "owner": "engineering", ...}`).

### 2.5 Patrón nuevo: callout anclado ("You still need to: ...")
- Caja chica de 4 líneas con icono de alerta, pegada al costado de un nodo específico del
  flujo LLM (no un panel lateral de ancho completo, sino una nota corta anclada a una
  posición puntual del diagrama).

### 2.6 Patrón nuevo: card de definición + mini-visualización variable
- "Choice" / "Score" / "Bool": misma estructura (icono+título+definición+ejemplo), pero
  cada una con un tipo de visualización **distinto** embebido — una lista con barras
  (Choice), un slider sobre escala (Score), una sola barra binaria (Bool).

### 2.7 Patrón ya conocido: lista icono+pregunta
- "Real agent use cases" (Route / Gate / Rerank / Verify / Judge, cada uno con su
  pregunta) es el mismo patrón que `modules.insights()` ya resuelve bien.

### 2.8 Patrón con variante de estilo: checklist tintado sólido
- "Use JEV When" / "Use LLM When": líneas con check verde/azul sobre fondo **sólido**
  tintado (no blanco con borde fino como las cards actuales), más saturado que el
  `_tint()` actual (7-10% opacidad).

---

## 3. Qué ya cubre el sistema actual

| Patrón | Lo más parecido que existe hoy | Qué tan completo |
|---|---|---|
| Nodo icono+título+sub | `graph.gnode` / `palette.pill_card` | ✅ cubierto, mismo lenguaje |
| Un rombo de decisión, 2 salidas | `graph.gate_block()` | ✅ cubierto para **un** rombo binario |
| Número grande como evidencia | `modules.metrics_row()` | ⚠️ parcial — solo valor único, no antes→después ni donut ni barra |
| Panel punteado + píldora de leyenda | `palette.side_panel()` | ✅ cubierto |
| Journey bar | `palette.journey()` / `modules.journey_bar()` | ✅ cubierto |
| Footer con avatar real | `modules.footer()` / `.foot` de `build_ring.py` | ✅ cubierto, más denso que ambos referentes |
| Conector animado (pulso viajero) | `graph.ring_flow()` (`offset-path`) | ✅ cubierto, solo en layout radial |
| Comparación de dos listas (bullets) | `modules.compare2()` | ✅ cubierto; no sirve para mini-diagramas ni para 2 flujos completos |
| Lista icono+pregunta | `modules.insights()` | ✅ cubierto, mismo lenguaje que "Real agent use cases" |
| Checklist con check + fondo de color | `modules.compare2()` (items + icon) | ⚠️ parcial — bullet "—" no "✓", tinte más sutil que el referente |

---

## 4. Gaps concretos

Ordenados por qué tanto cambia el resultado visual si se cierran, no por dificultad.
(1-10 vienen del póster A, 11-17 del póster B.)

1. **No existe un layout de flujo vertical/rectilíneo.** Todo lo que compone grafos hoy
   (`graph.ring_flow`) es radial. Hace falta una función hermana, `graph.vertical_flow()`.
2. **`gate_block()` soporta un solo rombo por póster**, y el póster A encadena dos en
   serie — necesitaría aceptar una lista de gates.
3. **Sin primitivo de etiqueta lateral rotada (swimlane)** — ni en `palette.py` ni en
   `modules.py` (`zone_label(text, side, color)`, `writing-mode:vertical-rl`).
4. **Sin fila de chips ligeros (icono+label, sin claim/body)** — `cards_grid()` es
   demasiado pesado para 5 chips de fuentes de datos; falta `icon_chip_row(items)`.
5. **Sin "mini-diagrama" embebido en un panel de comparación** — `compare2()` compara
   texto, no dos diagramas en miniatura; falta `mini_flow_pair(left, right)`.
6. **Sin primitivo de donut/anillo de proporción** — ni `arc_path()` (arcos de elipse
   para conectores) sirve para esto; falta `donut_stat(value_pct, label)`.
7. **Sin celda "antes → después" en `metrics_row()`** — cada celda muestra un solo valor;
   falta una variante `{"from": ..., "to": ...}`.
8. **El trail de puntos del póster A es un motivo estático**, no solo animación —
   `ring_flow()` solo dibuja la línea base sólida (`opacity:.75`, sin `stroke-dasharray`
   salvo en el borde de cierre); cambio chico en `arc_path()`, no estructural.
9. **El footer actual es más denso que ambos referentes** (3 columnas vs. 2 elementos) —
   no es un gap funcional, pero si se quiere la proporción exacta hace falta
   `footer_minimal(cta, name, handle, avatar_b64)`.
10. **Nada de esto está conectado al matcher/composer.** `ring_flow()` vive fuera de
    `archetypes.py`/`matcher.py`/`composer.py` (script suelto, `build_ring.py`). Cualquier
    patrón nuevo heredaría el mismo problema si se construye igual.
11. **Sin abanico de N ramas desde un nodo (árbol, no binario).** El nodo "Evaluate
    multiple questions" del póster B se abre en 4 preguntas en paralelo —
    `gate_block()` asume exactamente 2 salidas; no hay un primitivo de fan-out N-ario.
12. **Sin barra de confianza/probabilidad lineal.** Las hojas del árbol en B traen un
    valor con barra horizontal (0.91, 0.06, "High") — más simple que el donut del gap 6
    (es lineal, tipo `<meter>`), y probablemente el primitivo más reusable de los dos
    porque sirve para cualquier score/confidence en cualquier post, no solo para este par
    de referentes.
13. **Sin patrón de "dos flujos independientes + puente".** El póster B compara JEV vs
    LLM como **dos arquitecturas completas** lado a lado desde el arranque (no un panel de
    cierre ni una lista) unidas por un conector horizontal con icono y leyenda. Ningún
    archetype actual (A-H) cubre "dos estructuras centrales en paralelo" — los 8
    arquetipos existentes asumen una sola estructura central.
14. **Sin bloque de código/JSON embebido en un nodo.** El nodo "Text/JSON output" trae un
    recuadro monoespaciado con un ejemplo real — no existe ningún primitivo de snippet de
    código en `modules.py`/`palette.py` (todo el texto es sans-serif).
15. **Sin callout anclado a una posición del grafo.** "You still need to: ..." es una
    nota corta pegada al costado de un nodo específico, no un panel de ancho completo
    como `side_panel()` ni una nota centrada como `annotation()` — falta una versión
    posicionable de esta última.
16. **Sin card de definición con mini-visualización variable.** "Choice"/"Score"/"Bool"
    comparten estructura pero cada una trae un tipo de gráfico chico distinto adentro —
    ningún módulo actual soporta "la misma card, con una visualización que cambia según
    el contenido" (todos son monomorfos: `cards_grid` siempre es texto).
17. **Checklist tintado sólido es un ajuste de estilo, no un módulo nuevo.** `compare2()`
    ya acepta color + icono por lado; solo necesitaría un bullet "✓" opcional y un
    `tint_strength` más alto que el `_tint()` actual (7-10% → algo como 18-22%).

---

## 5. Recomendación — cómo cerrarlos sin romper lo que hay

Construir en este orden si Cris quiere adoptar estos lenguajes para posts cuyo contenido
encaje con cada uno (no todo post los necesita — ver sección 6):

**Primitivos chicos y reusables en cualquier post (hacer primero, bajo costo/alto reuso):**
1. `palette.prob_bar(value, label)` — barra de confianza lineal (gap 12). El más
   reusable de todos: sirve para scores, confidence, probabilidades en cualquier post,
   no solo para replicar estos dos referentes.
2. `palette.zone_label()` + `palette.icon_chip_row()` (gaps 3, 4) — sin dependencias
   cruzadas con lo existente.
3. `palette.code_snippet(text)` (gap 14) — bloque monoespaciado embebido.
4. Ajuste de parámetro en `compare2()`: bullet opcional `✓`/`—` y `tint_strength`
   configurable (gap 17) — no es un módulo nuevo, es un retoque.

**Piezas de tamaño medio, atadas a un solo módulo existente:**
5. `palette.donut_stat()` + variante `from/to` en `metrics_row()` (gaps 6, 7).
6. `palette.mini_flow_pair()` reusando `gnode` a escala reducida (`transform:scale()`)
   antes de escribir algo desde cero (gap 5).
7. Versión posicionable de `annotation()` → `palette.pinned_note(text, icon, anchor)`
   (gap 15).

**Piezas estructurales (requieren tocar `graph.py` y el matcher/composer):**
8. `graph.vertical_flow()` — hermana de `ring_flow()`, geometría de columna, acepta
   **lista** de gates (gaps 1, 2) y fan-out N-ario en vez de solo binario (gap 11).
9. `graph.dual_flow(left_flow, right_flow, bridge_label)` — el patrón más grande de
   construir (gap 13); candidato a ser su **propio archetype** (p. ej.
   `G_comparacion_de_sistemas`) en vez de una variante de `vertical_flow`, porque compara
   dos estructuras centrales completas, no una estructura con un panel de apoyo.
10. Recién con 8 y/o 9 construidos: registrar el/los archetype(s) nuevos en
    `archetypes.py` + señales en `matcher.py` (`structure_type: "vertical_flow"` /
    `"dual_flow"`, `n_gates`, `has_zone_labels`) + rama en `composer.assemble_known()` —
    ahí dejan de ser scripts sueltos como `build_ring.py` y pasan al sistema auditable.

Nada de esto rompe lo ya construido: son adiciones a `graph.py`/`palette.py`/`modules.py`,
no reescrituras.

---

## 6. Qué NO vale la pena replicar

- El formato 4:5 exacto — 1080×1350 (4:5) ya es casi idéntico; no hay ganancia real en
  cambiar el canvas.
- Un solo acento naranja para todo el póster (patrón de A) — el sistema actual rota 6
  acentos por sección a propósito: ayuda a distinguir bloques en posts con más de 3-4
  secciones. Forzar un solo acento sería un paso atrás salvo que el post sea tan lineal
  como el referente A (una sola cadena causa→efecto, no categorías paralelas).
- El marco único que envuelve título+diagrama+footer en una sola caja (patrón de A) — es
  una decisión de layout del referente, no un patrón reusable per se; el sistema actual
  separa header/cuerpo/footer a propósito para recombinar módulos libremente.
- Construir `dual_flow()` (gap 13 / recomendación 9) **antes** de tener un segundo caso
  real de contenido tipo "comparar dos sistemas/arquitecturas completas" en el roadmap de
  `first_principles.md` — es la pieza más cara de las dos referencias y, si no hay un
  segundo post que la necesite pronto, construirla ahora es especular sobre reuso futuro
  en vez de resolver un gap con demanda confirmada.
