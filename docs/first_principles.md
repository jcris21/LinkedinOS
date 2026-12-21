# First Principles — Posicionamiento LinkedIn (A1)

**Qué es este documento:** la instancia inicial de `A1 · ai-positioning-foundation`
(ver `linkedin-thought-leader-os-blueprint.md`, sección 3). Es un **mapa**, no un
calendario: descompone el dominio de interés en pilares, los cruza con los pain
points reales de la audiencia objetivo, y arma el esqueleto semanal de un **piloto
de 1 mes**. Su único objetivo es servir de input para que, *más adelante*, se
formule el calendario de contenido real (B1→B5 del blueprint). Este documento
**no contiene copy, hooks ni posts** — eso es B2/B3, todavía no construidos.

Como con `brands/aileverest/brand_icp.json` en este mismo repo: lo que no está
confirmado por una fuente real queda marcado `[DRAFT]` para que Cris lo valide o
corrija, en vez de inventarse.

---

## 0. Fuentes (nada de esto es inventado)

- **Dominio real:** [lab.aileverest.online](https://lab.aileverest.online/) — el
  producto/agencia de Cris. Es una agencia de ingeniería IA B2B ("Agencia IA que
  apalanca 5x tu operación"), no un infoproducto — distinta de la Academia
  (`aileverest.online`) y del blog (`blog.aileverest.online`).
- **ICP ya confirmado** (`linkedin-content-os.md`): Mid/Enterprise leaders —
  tomadores de decisión, no practicantes técnicos de a pie.
- **Perfil de Cris** (`/profile.md`): AI Product Manager en roles de producto/growth
  B2B SaaS, foco en IA y automatización; fluidez en ICP/ECP, GTM, LTV/CAC, outbound,
  demand gen, venta consultiva y **sistemas multiagente**.
- **arXiv query de referencia del usuario:** `searchtype=all&query=ai+agent` — usada
  para acotar el "dominio de interés" al espacio de *agentic AI / AI agents* (no IA
  en general).

## 1. Principios base (síntesis, no invención)

`lab.aileverest.online` ya articula, en su propia voz, el problema central del
dominio:

> "La IA no falla por falta de ideas. Se atasca en tres lugares."
> "Menos promesas. Números de producción."

Y rechaza explícitamente: wrappers de ChatGPT, decks de estrategia de 6 meses,
vendor lock-in, pricing per-user. Esa misma disciplina — *de promesa a número
medible* — es el principio rector que este mapa usa para todo el dominio: cada
pilar de contenido existe porque corresponde a un punto real donde la IA
"se atasca" para un líder Mid/Enterprise, no porque sea un tema de moda.

## 2. Descomposición del dominio → 4 pilares

Los 3 "atascos" que `lab.aileverest.online` ya identificó, más las 3 prácticas que
ofrece, colapsan limpio en 4 pilares de contenido (uno por semana del piloto):

| # | Pilar | De dónde sale | Pregunta que responde al líder |
|---|-------|----------------|----------------------------------|
| P1 | **Agentes que sí llegan a producción** | Pain point "en el piloto" + práctica "AI-Powered Product Engineering" | "¿Por qué mi demo funciona y mi sistema en producción no?" |
| P2 | **Multiagente con criterio, no por moda** | Práctica "autonomous/multi-agent systems" | "¿De verdad necesito multiagente, o estoy sobre-diseñando?" |
| P3 | **Grounding real: RAG, MCP e integración** | Pain point "en la mitad cara" (conocimiento tácito) + práctica "RAG / LLM+MCP" | "¿Por qué mi automatización sigue dependiendo de que Juan sepa el caso especial?" |
| P4 | **De promesa a número: ROI, gobernanza, adopción** | Pain point "en el plan" (aprobado, nada en producción) | "¿Cómo mido si esto valió la pena, y cómo le explico el riesgo a mi junta?" |

P2 conecta directo con un marco que Cris ya usa (`ai-agent-blueprint` — Paso 1:
"¿de verdad necesita un agente?"): es terreno propio, no copiado de nadie.

P4 es el pilar que más habla directo al ICP (líderes, no ingenieros) — el resto
puede sonar técnico si no se ancla siempre a una decisión de negocio.

## 3. Pain points de la audiencia (Mid/Enterprise leaders), mapeados a cada pilar

| Pilar | Pain point (en palabras del líder) |
|---|---|
| P1 | "Tenemos un piloto de IA que se ve bien en la demo pero se rompe o no escala en operación diaria." |
| P2 | "No sabemos si necesitamos un sistema multiagente o si un solo agente bien diseñado resolvería esto — y tememos estar pagando complejidad que no necesitamos." |
| P3 | "El conocimiento crítico de cómo resolver excepciones vive en la cabeza de 2-3 personas; cualquier automatización nueva sigue dependiendo de ellas." |
| P4 | "Aprobamos presupuesto y estrategia de IA hace meses y seguimos sin nada en producción — y no sé qué preguntarle a mi equipo o proveedor para saber si vamos bien." |

## 4. Statement de posicionamiento — `[DRAFT, pendiente de tu validación]`

> Cris ayuda a líderes Mid/Enterprise a cruzar la brecha entre "tener un piloto de
> IA" y "tener un sistema de IA en producción que genera números reales" — con la
> misma disciplina de ingeniería y adopción que aplica en lab.aileverest: menos
> promesas, más decisiones medibles.

Esto es una síntesis directa de la voz ya existente de `lab.aileverest.online`, no
una frase nueva inventada desde cero. Confírmalo, ajústalo o reemplázalo antes de
que alimente B2 (`linkedin-hook-copywriter`, todavía no construido).

## 5. Piloto de 1 mes — mapa semanal (sin copy, sin hooks)

Objetivo del piloto: **validar qué combinación pilar↔pain-point genera más
resonancia** antes de comprometerse a un calendario recurrente — no publicar un
mes de contenido ya decidido.

| Semana | Pilar | Pain point que ataca | Slot de novedad (lo llena el arXiv scout, ver doc 2) |
|---|---|---|---|
| 1 | P1 — Agentes a producción | "demo vs. operación diaria" | 1 paper reciente sobre evaluación/confiabilidad de agentes en producción |
| 2 | P2 — Multiagente con criterio | "¿necesito multiagente de verdad?" | 1 paper reciente sobre arquitectura/orquestación multiagente |
| 3 | P3 — Grounding real | "conocimiento tácito / excepciones" | 1 paper reciente sobre RAG, tool-use o integración agente↔sistemas |
| 4 | P4 — ROI y gobernanza | "aprobado pero sin nada en producción" | 1 paper reciente sobre productividad/ROI medible o gobernanza de agentes |

Cada semana del piloto = 1 pilar + 1 pain point + 1 señal de novedad (papel). El
"qué post sale de esto" (hook, copy, arquetipo visual) es trabajo de B1→B4 — fuera
del alcance de este documento.

## 6. Qué sigue

1. Cris valida/ajusta el statement de posicionamiento (sección 4) y los 4 pilares.
2. Se corre el arXiv scout (ver `linkedin-trend-scout-arxiv-architecture.md`) para
   llenar el "slot de novedad" de cada semana con 1+ paper real.
3. Recién con (1)+(2) resueltos se arma el calendario de contenido real —
   explícitamente fuera del alcance de este documento.
