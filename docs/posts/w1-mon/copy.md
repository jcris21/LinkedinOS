# Post w1-mon — P3 Grounding real (lunes 2027-01-04)

**Estado:** aprobado_copy (hook, tono, tuteo, sección "NO prueba" y título aprobados por Cris el 2026-12-22) · **Hook elegido:** 3 (historia_corta) · **Tono:** líneas cortas, referencia general de /justinwelsh (sin leer su perfil)

**Pain point:** El conocimiento crítico de cómo resolver excepciones vive en la cabeza de 2-3 personas; la automatización sigue dependiendo de ellas.

## Hooks (el elegido va en negrita)
1. *La documentación incorrecta puede dañar a un agente de IA. La incompleta, no necesariamente. / El problema no es lo que falta: es lo que se presenta como cierto.* (contraintuitivo)
2. *517 afirmaciones sobre un sistema heredado: 490 confirmadas, 24 inferidas, 3 sin respuesta. / Esas 3 son las que importan: son las que necesitan a una persona.* (dato_insight)
3. **Tu automatización de IA funciona hasta que Juan se va de vacaciones. / Un paper reciente propone que la IA marque lo que no sabe como 'vacío', y que lo decida una persona.** (historia_corta)

## Póster (animado)
- **Título:** Lo que solo sabe Juan · *What only Juan knows*
- **Subtítulo:** Confirmada → Inferida → Vacío: la IA marca lo que no sabe y una persona lo decide
- **Pasos del diagrama** (sugerencia: decision):
  1. Confirmada: evidencia directa en el código (490 en el caso)
  2. Inferida: se apoya en patrones, pero no se presenta como certeza (24)
  3. Vacío: no se pudo determinar con seguridad (3)
  4. Decisión humana: se resuelve y queda documentada
- **Nota al pie:** Caso educativo (cajero COBOL a Go). Clasificación interna del sistema, sin auditoría externa.

## Texto del feed (ES)

Tu automatización de IA funciona hasta que Juan se va de vacaciones.

Un paper reciente propone que la IA marque lo que no sabe como "vacío", y que lo decida una persona.

Juan es el que sabe qué hacer cuando el caso no sigue la regla.

El paper se llama Reversa. Usa agentes de IA para leer código viejo y escribir qué hace el sistema.

Lo interesante: separa tres cosas.

→ Confirmada: tiene evidencia directa en el código.
→ Inferida: se apoya en patrones, pero no se presenta como cierta.
→ Vacío: no se pudo determinar con seguridad. Decide una persona.

En su caso de prueba, 5 vacíos críticos o moderados se resolvieron con una decisión humana documentada.

La diferencia: la decisión queda por escrito, no en la cabeza de alguien.

Para los autores, una especificación honesta sobre lo que no sabe sirve más para mantener un sistema que una documentación fluida que presenta supuestos como hechos.

Ojo con lo que NO prueba:

Es un caso educativo (un cajero en COBOL, un solo sistema). Y la clasificación la hizo el propio sistema, sin auditoría externa.

Es evidencia temprana, no una prueba.

Otro paper plantea el paso previo para agentes en la empresa: un registro de los datos de la empresa como punto de contacto con lo que ya existe. Es una propuesta de arquitectura, sin métricas.

Si en tu empresa las excepciones viven en la cabeza de 2 o 3 personas, ya tienes vacíos.

La pregunta es si alguien los tiene anotados.

¿Cuántos vacíos tiene tu proceso hoy, y quién los resuelve?

Fuentes:
Kandogan et al. (2025), arXiv:2504.08148
Macedo et al. (2026), arXiv:2605.18684

## Feed text (EN)

Your AI automation works until Juan goes on vacation.

A recent paper proposes that the AI flag what it doesn't know as a "gap", and that a person decides.

Juan is the one who knows what to do when the case doesn't follow the rule.

The paper is called Reversa. It uses AI agents to read old code and write down what the system does.

The interesting part: it separates three things.

→ Confirmed: direct evidence in the code.
→ Inferred: backed by patterns, never presented as certain.
→ Gap: couldn't be determined safely. A person decides.

In its test case, 5 critical or moderate gaps were resolved by a documented human decision.

The difference: the decision is written down, not kept in someone's head.

The authors argue that an honest specification about what it doesn't know serves maintenance better than fluent documentation that presents assumptions as facts.

Here's what it does NOT prove:

It's an educational case (one COBOL ATM, a single system). And the classification was done by the system itself, with no external audit.

It's early evidence, not proof.

Another paper describes the step before that for enterprise agents: a registry of the company's data as the touchpoint with what already exists. It's an architecture proposal, with no metrics.

If in your company the exceptions live in the heads of 2 or 3 people, you already have gaps.

The question is whether anyone has them written down.

How many gaps does your process have today, and who resolves them?

Sources:
Kandogan et al. (2025), arXiv:2504.08148
Macedo et al. (2026), arXiv:2605.18684

## Trazabilidad (cada afirmación → cita literal del paper)
| Claim | Qué afirma el post | Paper · sección | Tipo |
|---|---|---|---|
| c1 | 517 afirmaciones clasificadas: 490 confirmadas, 24 inferidas, 3 vacíos (clasificación interna, caso del cajero). | Reversa · 5 Exploratory Case Study: ATM COBOL to Go | resultado_medido |
| c2 | Un vacío es información que no se pudo determinar con seguridad y necesita validación humana. | Reversa · 3 The Reversa Framework | propuesta |
| c3 | Confirmada: evidencia directa; inferida: apoyada en patrones, no se escribe como certeza. | Reversa · 3 The Reversa Framework | propuesta |
| c4 | La clasificación la hizo el propio sistema, sin auditoría externa. | Reversa · 5 Exploratory Case Study: ATM COBOL to Go | limite |
| c5 | Un solo sistema, dominio simple, un solo interesado, migración educativa. | Reversa · 5 Exploratory Case Study: ATM COBOL to Go | limite |
| c6 | Para los autores, una especificación honesta sobre sus vacíos sirve más para mantener un sistema que documentación fluida que presenta supuestos como hechos. | Reversa · 3 The Reversa Framework | argumento |
| c7 | El Blueprint propone un registro de datos como punto de contacto con la infraestructura de datos existente. | Blueprint · V Blueprint Components: Details | propuesta |
| c8 | El Blueprint es un diseño de referencia: falta diseñar sus componentes clave. | Blueprint · VII Discussion | limite |
| c9 | En el caso de estudio, cinco vacíos críticos o moderados se resolvieron por decisión humana documentada. | Reversa · 5 Exploratory Case Study: ATM COBOL to Go | resultado_medido |

Las citas literales están en `copy.json` y en `paper_digest.json`.

## Para decidir
- Tono: se usó como referencia general el estilo de /justinwelsh (líneas cortas, una idea por línea, números concretos). No se leyó su perfil; si se quiere fidelidad, pasar 2 o 3 posts suyos como ejemplo.
- La voz de LinkedIn de Cris sigue sin definirse; hay que confirmar tuteo neutro ('tienes') frente a voseo.
- 'Juan' es un personaje ilustrativo tomado del pain point del pilar: no sale de ningún paper. La frase 'Juan es el que sabe qué hacer cuando el caso no sigue la regla' es del copy, no del paper.
- El hook dice que el paper propone marcar lo que no sabe como 'vacío' y que lo decida una persona. Reversa también infiere (y lo etiqueta como inferido): por eso el post separa las tres categorías.
- El paper no prueba que baje la dependencia de personas clave como Juan; el post no lo afirma.
- Se omitió a propósito el 97,1 % de confianza del paper: es un índice interno y se leería como precisión.
- El cuerpo nombra a Reversa con sus salvedades dentro del post. Confirmar que Cris quiere esa transparencia.
- diagram_hint 'decision' es una sugerencia; el matcher del póster decide el arquetipo.
- Hashtags (3 a 5) y revisión de longitud quedan para el paso de QA.
- Las tablas 1 a 7 de Reversa no están en el texto extraído: solo se usaron cifras del cuerpo.
