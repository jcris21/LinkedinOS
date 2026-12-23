# Reverse engineering: póster de referencia (@rakeshgohel01 — "The Architecture of Self-Correcting Memory")

**Qué es este doc:** ingeniería inversa del póster de LinkedIn que Cris compartió como
referencia visual, más el cruce contra lo que `B3 · linkedin-animated-post-builder`
(`system/*.py`) puede producir hoy. Objetivo: decidir qué patrones nuevos vale la pena
incorporar al sistema de pósters y cuáles no.

No es una crítica al póster — es una lista de piezas de diseño reutilizables, igual que
se hizo antes con los dos "pósters maestro" ADLC/"What Is an AI Harness?" (ver
`system/palette.py`, que nació de ese mismo ejercicio).

---

## 1. Atributos extraídos (reverse engineering)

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
- Título: sans serif muy bold (peso ~800-900), color azul marino oscuro saturado, letras
  grandes, interlineado apretado.
- Subtítulo: mismo azul marino pero peso medio, una talla más chica.
- Texto de nodos/cajas: bold corto (título) + línea secundaria más clara, igual que el
  patrón `gnode`/`pill_card` ya existente.
- Etiquetas laterales rotadas 90°: bold, naranja, todo en mayúsculas o versalitas.

### 1.3 Paleta de color
- Azul marino saturado para texto, cajas de nodo y el banner de marca — concepto
  equivalente al `INK`/`DEEP` ya medido en `palette.py` (índigo saturado, no navy plano).
- **Un solo acento**: naranja/ámbar para TODO lo demás — rombos de decisión, conectores,
  puntos del trail, etiquetas laterales, marcadores de progreso. No hay segundo ni tercer
  acento como en el sistema actual (`ACCENTS` tiene 6 tonos); aquí la densidad visual viene
  de repetir un acento, no de rotarlos por sección.
- Fondo del diagrama: blanco/gris muy claro, cajas blancas con borde gris fino — igual
  que el tema "balanced" actual.

### 1.4 Iconografía y chips
- Fila de "fuentes de entrada" (Source Code, Wiki Documents, API Schema, Database State,
  External Services): chips pequeños, un icono + una línea de texto cada uno, en fila
  horizontal — más livianos que una `cards_grid` completa (sin claim/body, solo
  icono+label).
- Iconos dentro de cada nodo del flujo (persona, engranaje, base de datos, etc.), mismo
  rol que `gicon` en `graph.py`.

### 1.5 Estilo de conectores
- Línea de puntos naranjas densos ("trail de cuentas") entre nodos, no una línea sólida
  con una sola flecha — un motivo distinto del arco SVG + pulso viajero que ya existe en
  `ring_flow()` (ahí el trail *es* la animación; acá el trail es parte del diseño estático,
  con o sin animación).
- Dos rombos de decisión en puntos distintos del flujo (no uno solo), cada uno con dos
  salidas etiquetadas Sí/No, mismo concepto que `gate_block()` pero el póster de referencia
  **encadena dos** en serie, no uno.

### 1.6 Paneles de cierre (comparación + stats)
- **Panel "Traditional vs Self-correcting Memory"**: no son dos columnas de bullets (como
  `compare2()`) — son dos mini-diagramas de flujo, uno por lado, cada uno con su propio
  título. Es una comparación *de forma*, no de lista.
- **Panel "Evaluation Result"**: dos anillos/donuts de proporción (Stale Claims,
  Hallucinated Claims) con leyenda "Without claims ↔ With claims". No existe ningún
  primitivo de gráfico radial/donut hoy — `metrics_row()` solo imprime un número grande.
- **Panel "Self-correction in One Run"**: pares "antes → después" con flecha
  (17%→77%, 0%→98%), distinto de una celda de `metrics_row` (que muestra un solo valor).

### 1.7 Footer de marca
- Banner de ancho completo, azul marino sólido, DOS elementos nada más: texto de CTA a la
  izquierda ("Follow... | Join my newsletter...") y avatar+handle a la derecha. Más
  minimalista que el `footer()` actual (3 columnas: refs | avatar+nombre+rol | CTA).

---

## 2. Qué ya cubre el sistema actual

| Patrón del referente | Lo más parecido que existe hoy | Qué tan completo |
|---|---|---|
| Nodo de flujo con icono + título + sub | `graph.gnode` / `palette.pill_card` | ✅ cubierto, mismo lenguaje |
| Un rombo de decisión con 2 salidas | `graph.gate_block()` | ✅ cubierto para **un** rombo |
| Fila de números grandes como evidencia | `modules.metrics_row()` | ⚠️ parcial — solo valor único, no antes→después ni donut |
| Panel con borde punteado + píldora de leyenda | `palette.side_panel()` | ✅ cubierto (de los pósters maestro anteriores) |
| Barra de hitos / journey | `palette.journey()` / `modules.journey_bar()` | ✅ cubierto |
| Footer con avatar real como marca de agua | `modules.footer()` / el `.foot` de `build_ring.py` | ✅ cubierto, aunque más denso que el referente |
| Conector animado tipo pulso viajero | `graph.ring_flow()` (`offset-path`) | ✅ cubierto, pero solo en layout radial |
| Comparación de dos listas (bullets) | `modules.compare2()` | ✅ cubierto, pero no sirve para "dos mini-diagramas" |

---

## 3. Gaps concretos

Ordenados por qué tanto cambia el resultado visual si se cierran, no por dificultad.

1. **No existe un layout de flujo vertical/rectilíneo.** Todo lo que compone grafos hoy
   (`graph.ring_flow`) es radial — nodos en una elipse. El referente es top-to-bottom con
   quiebres. Para replicar este patrón de póster hace falta una función hermana,
   `graph.vertical_flow()`, con su propia geometría de rutas (no una variante del ring).

2. **`gate_block()` soporta un solo rombo por póster.** El referente encadena dos
   decisiones en la misma rama. Hoy habría que llamar `gate_block()` dos veces a mano y
   posicionarlas por `top` (ya es parametrizable), pero `ring_flow()` solo acepta un
   `gate`/`gate_edge` — necesitaría aceptar una lista de gates.

3. **Sin primitivo de etiqueta lateral rotada (swimlane).** Las etiquetas verticales
   ("Claim Grounding", "Remember", "Think") que dividen el lienzo en zonas no tienen
   ningún equivalente — ni en `palette.py` ni en `modules.py`. Es un primitivo chico
   (`zone_label(text, side, color)`, `writing-mode:vertical-rl` + `position:absolute`) que
   hoy no existe en absoluto.

4. **Sin fila de "chips" ligeros (icono+label, sin claim/body).** `cards_grid()` es
   demasiado pesado para una fila de 5 fuentes de datos — trae claim, body y grid 2D. Hace
   falta un primitivo más liviano, `icon_chip_row(items)`, que hoy no existe.

5. **Sin "mini-diagrama" embebido en un panel de comparación.** `compare2()` compara
   listas de texto, no dos diagramas de flujo en miniatura uno al lado del otro. Replicar
   el panel "Traditional vs Self-correcting Memory" tal cual necesita una variante nueva,
   algo como `mini_flow_pair(left_flow, right_flow)`, reusando `gnode`/pulso a escala
   reducida — no existe hoy.

6. **Sin primitivo de donut/anillo de proporción.** Ni `graph.py` ni `modules.py` dibujan
   un arco de porcentaje — `graph.arc_path()` dibuja arcos de elipse para conectores, no
   arcos proporcionales a un valor. El panel "Evaluation Result" necesitaría un
   `donut_stat(value_pct, label)` nuevo (SVG `<circle>` con `stroke-dasharray` por
   porcentaje es la forma más simple, no hace falta una librería de charts).

7. **Sin celda "antes → después" en `metrics_row()`.** Cada celda de `metrics_row` muestra
   un solo valor; el panel "Self-correction in One Run" necesita una variante de celda con
   dos números y una flecha entre ellos (`metrics_row` podría aceptar un valor tipo
   `{"from": "17%", "to": "77%"}` en vez de solo `{"value": ...}`).

8. **El trail de puntos del referente es un motivo estático**, no solo una animación.
   `ring_flow()` ya anima un punto que viaja por la ruta (`offset-path`), pero la línea
   base en reposo es sólida y tenue (`opacity:.75`, sin `stroke-dasharray` salvo en el
   borde de cierre). Para que el póster se vea "cargado de puntos" también en un frame
   estático (no solo cuando el pulso pasa), el trazo base necesitaría
   `stroke-dasharray` tipo cuentas en vez de línea continua — cambio chico en
   `arc_path()`/el `<path>` de `ring_flow()`, no estructural.

9. **El footer de marca actual es más denso que el del referente** (3 columnas vs. 2
   elementos). No es un gap funcional — el sistema actual ya cubre bien el caso de 3
   columnas (refs + identidad + CTA) — pero si se quiere exactamente la proporción del
   referente hace falta una variante `footer_minimal(cta, name, handle, avatar_b64)` sin
   la columna de referencias.

10. **Nada de esto está conectado al matcher/composer.** Igual que ya se señaló en el
    gap-analysis general del repo: `ring_flow()` vive fuera de `archetypes.py`/
    `matcher.py`/`composer.py` (es un script standalone, `build_ring.py`). Cualquier
    "flujo vertical con swimlanes + donuts" nuevo heredaría el mismo problema si se
    construye como otro script suelto — para que sea reproducible (no un one-off) necesita
    un archetype nuevo (`F_flujo_vertical_gates`) con sus señales en `matcher.py` y su rama
    en `composer.py`, igual que A/B/E/H.

---

## 4. Recomendación — cómo cerrarlos sin romper lo que hay

Orden sugerido si Cris quiere adoptar este lenguaje visual para posts cuyo contenido sea
un flujo con decisiones secuenciales (no todo post lo necesita — ver sección 5):

1. `graph.vertical_flow()` — nueva función hermana de `ring_flow()`, misma convención
   (devuelve `(html, css)`, reusa `gnode`/`gbadge`/pulso), pero con geometría de columna
   en vez de elipse, y acepta una **lista** de gates en vez de uno solo.
2. `palette.zone_label()` y `palette.icon_chip_row()` — dos primitivos nuevos, chicos,
   sin dependencias cruzadas con lo existente.
3. `palette.donut_stat()` y una variante `from/to` para `modules.metrics_row()` — para los
   dos paneles de stats.
4. `palette.mini_flow_pair()` para el panel de comparación "de forma" — puede reusar
   `gnode` a escala reducida (mismo CSS, `transform:scale(.55)` sería la ruta más barata
   antes de escribir un componente nuevo desde cero).
5. Registrar `F_flujo_vertical_gates` en `archetypes.py` + señales nuevas en `matcher.py`
   (`structure_type: "vertical_flow"`, `n_gates`, `has_zone_labels`) + rama en
   `composer.assemble_known()` — recién ahí deja de ser un script suelto como `build_ring.py`
   y pasa a ser parte del sistema auditable de arquetipos.

Nada de esto rompe lo ya construido: son adiciones a `graph.py`/`palette.py`/`modules.py`,
no reescrituras.

---

## 5. Qué NO vale la pena replicar

- El formato 4:5 exacto — 1080×1350 (4:5) ya es casi idéntico; no hay ganancia real en
  cambiar el canvas.
- Un solo acento naranja para todo el póster — el sistema actual rota 6 acentos por
  sección a propósito (ver comentario en `modules.section_title()`): ayuda a distinguir
  bloques en posts con más de 3-4 secciones. Forzar un solo acento sería un paso atrás
  salvo que el post en cuestión sea tan lineal como este referente (una sola cadena
  causa→efecto, no múltiples categorías paralelas).
- Replicar el marco único que envuelve título+diagrama+footer en una sola caja: es una
  decisión de layout del referente, no un patrón reusable per se — el sistema actual ya
  separa header/cuerpo/footer a propósito para poder recombinar módulos libremente; meterlo
  todo en un solo marco quitaría esa flexibilidad sin una ganancia visual clara.
