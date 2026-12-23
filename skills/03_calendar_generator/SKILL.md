---
name: 03_calendar_generator
description: Genera el calendario editorial del piloto (4 posts por semana, uno por pilar) a partir de los papers pre-elegidos por pilar; 3 posts salen de paper (pilar sorteado, balanceado y reproducible) y el último día va un carrusel del pilar restante. Salida en markdown y JSON. Solo planifica, no publica. Se genera por semanas y se puede actualizar o agregar una semana a voluntad.
---

# Skill 03: Calendar Generator (calendario editorial del piloto)

## 🎯 Propósito y Rol
Convertir los papers ya elegidos por pilar en un **calendario editorial** que cubra los 4 pilares cada semana. **Solo planifica**: no agenda en LinkedIn, no publica y no escribe el copy de los posts.

## 📥 Entradas Requeridas
- `docs/research_briefs/pillar_papers.json` — generado por `system/arxiv_scout.py`. Lista **todos** los papers pre-elegidos por pilar, con `confirmed` por pilar y `warnings`. Es la única fuente de papers: no releer los briefs en markdown ni elegir papers por cuenta propia.
- **Fecha de inicio** (`--start`, se usa el lunes de esa semana). **Preguntarla si el usuario no la dio**: no inventarla. Para el piloto se acordó **lunes 2027-01-04** (supuesto a confirmar).
- Días de publicación (`--days`, uno por pilar, hoy 4). Por defecto `mon,wed,fri,sun`; **el último día es el carrusel**.

## 📤 Salidas Producidas
- `docs/calendar/calendar.json` (versión 2) — fuente de verdad, editable a mano. Guarda la `seed` del sorteo y, por semana, `omitted_pillar`, `paper_pillars` y `omitted_papers`.
- `docs/calendar/calendar.md` — vista legible: una tabla por semana, con avisos arriba.

Cada post lleva sus etiquetas para medir qué resuena: `pillar`, `pain_point`, `source_type` (`paper` | `carrusel`), `format`, `weekday`/`date`, `status` (`planificado` | `pendiente_papers` | `publicado`).

## ⚙️ Reglas del calendario
1. **4 posts por semana, uno por pilar.** Nunca dos del mismo pilar en la misma semana; los 4 pilares aparecen cada semana.
2. **3 posts de `paper` (lun, mié, vie) con pilar sorteado.** Cada semana un pilar queda sin post de paper: el sorteo es **balanceado** (en 4 semanas cada pilar queda fuera exactamente una vez) y **reproducible** (depende solo de la semilla guardada; por defecto, la fecha de inicio; `--seed` la cambia). El orden de los 3 pilares sobre los días también se sortea. No hay rotación P1→P4 ni día fijo por pilar.
3. **1 `carrusel` el último día (dom)**, del pilar que esa semana quedó sin paper, con `carousel_brief: "por_definir"`. No inventar fuentes ni contenido para los carruseles.
4. **Un post de paper usa todos los papers disponibles de su pilar, mínimo 2.** Con menos de 2 el post queda `pendiente_papers` (+ aviso `papers_insuficientes`); no falla: faltan papers por buscar.
5. **Un paper se usa en un solo post.** Si está elegido en varios pilares, se lo queda el post más temprano; los demás usan sus otros papers y queda un aviso `paper_ya_usado` (puede dejar a ese post en `pendiente_papers`).
6. **Se genera por semanas.** El piloto dura 4, pero se puede generar solo la semana 1 y agregar las demás cuando haya papers. El calendario **complementa** al piloto de `first_principles.md`, no lo reemplaza.
7. **Medición:** pilar, día y formato quedan parcialmente confundidos (el carrusel siempre cae el domingo). Al comparar resonancia, no atribuir al pilar lo que puede ser el día o el formato.

## ⚙️ Protocolo de Ejecución
1. **Revisar `pillar_papers.json`**: si algún pilar tiene `confirmed: false` o hay `warnings`, **decírselo al usuario antes de generar**. No bloquea la planificación, pero esos papers no están validados para publicarse.
2. **Generar** (solo la primera semana por ahora):
   ```
   python system/calendar_gen.py --start 2027-01-04 --weeks 1 [--seed X] [--days mon,wed,fri,sun]
   ```
   Se niega a pisar un calendario existente (usar `--update-week` o `--force`).
3. **Mostrar `calendar.md`** y listar los avisos.
4. **Definir los carruseles cuando el usuario aporte las fuentes**: editar `carousel_brief` en `calendar.json` y correr `python system/calendar_gen.py --render-only` (valida las reglas y regenera el markdown).
5. **Agregar o actualizar una semana:**
   ```
   python system/calendar_gen.py --update-week N
   ```
   `N` puede ser una semana existente (la regenera) o **la siguiente a la última** (la agrega, con los papers actuales de `pillar_papers.json`). No se puede saltar semanas. Las demás quedan intactas. **Pisa lo editado en esa semana**. Se niega si la semana tiene posts `publicado`, salvo `--force`.

## 🔒 Límites
- **No publica ni agenda.** `status: publicado` lo marca una persona.
- **Papers pendientes:** hoy hay 2 papers por pilar, y un paper no se reutiliza. Alcanzan para la **semana 1**; las semanas 2–4 quedarían `pendiente_papers` hasta buscar papers nuevos con el scout (decisión de Cris: se hace después).
- **Los papers del post salen de abstracts**: las paráfrasis (`resumen_propio`) son de un LLM y no están verificadas contra el paper completo. Antes de afirmar un resultado en un post, contrastarlo con el paper.
- `papers_sin_confirmar` se resuelve en `pillar_papers.json` (`confirmed: true` en el pilar revisado) o re-corriendo el scout; el calendario no lo corrige.

## 📂 Archivos Asociados
- `system/calendar_gen.py` — generador determinista (reglas y validación en código).
- `system/pillar_papers.py` — contrato `pillar_papers.json` (`format_refs()` arma las referencias de un pilar para el pie del post).
- `system/test_calendar_gen.py` — tests (`python -m pytest system/test_calendar_gen.py`).
