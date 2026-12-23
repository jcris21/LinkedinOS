---
name: linkedin-hook-copywriter
description: Convierte una idea priorizada (de linkedin-trend-scout o dada por Cris) en UN solo post final de thought-leadership B2B para líderes Mid/Enterprise, listo para publicar, más los 4 elementos que necesita el póster (título, subtítulo, pasos del diagrama, copy de feed), en ES y EN. No entrega variantes: aplica criterios fijos de hook, estructura y cierre, y decide. Aplica brand-voice-enforcement antes de entregar.
---

# linkedin-hook-copywriter (B2)

## Qué hace
Toma **una** idea priorizada y entrega **una** pieza final. No hay A/B/C ni "recomendación de cuál testear": el piloto no tiene volumen para testear variantes, así que la decisión editorial la toma el skill con los criterios de abajo, y el aprendizaje llega después vía `linkedin-engagement-learner`.

## Cuándo se activa
- Paso B2 del pipeline `linkedin-thought-leader-os`, tras `linkedin-trend-scout`.
- Suelto, cuando Cris trae un insight y quiere el post.

## Inputs
| Input | Fuente | Obligatorio |
|---|---|---|
| Idea priorizada + ángulo | B1 o Cris | Sí |
| Pilar de contenido (P1-P4) y pain point | `first_principles.md` | Sí |
| Hechos/cifras con fuente citable | Cris / fuente del trend-scout | Solo si el post usa números |
| Brand kit / guía de voz | A2 + `brand-voice-enforcement` | Sí |

## Guardrails
- **Nunca inventa cifras, precios ni benchmarks.** Cada número del post lleva fuente; si no hay, se reformula sin número.
- No copia estructura frase por frase de un post de referencia: replica el *patrón*, el contenido es original.
- Una sola idea por post. Si el insight tiene dos tesis, entrega la más fuerte y devuelve la otra como idea para otro ciclo.
- Sin links de afiliados/libros de terceros. CTA solo a activos de Cris.
- Sin avisos de guardrail en el post ni en el póster ("lo que no prueba", "caso educativo", "sin métricas"). Los límites del paper se registran como claims para control interno, pero no se publican; ese espacio lo ocupan elementos del paper que refuercen el mensaje central. Las etiquetas del póster deben ser exactas sin disclaimers, y el post no promete lo que el insight no sostiene.

---

## 1. Anatomía del post (patrón extraído de la referencia)

Referencia estudiada: post de "JEV vs LLM" (modelo que devuelve decisiones tipadas en vez de texto). No se reproduce su contenido; se extrae por qué funciona.

| # | Bloque | Función | Regla |
|---|---|---|---|
| 1 | **Hook** (líneas 1-2) | Detener el scroll antes del "ver más" | Formato contraintuitivo: "Lo más compartido/lo que importa **no es** X. **Es** Y." Debe caber completo en ~210 caracteres. |
| 2 | **Dolor concreto** | Que el líder se reconozca | Una lista corta de **ejemplos reales y específicos** (la referencia nombra 4 decisiones puntuales), no una abstracción. |
| 3 | **Costo del status quo** | Mostrar la fricción sin números inventados | 3-4 verbos de fricción en frases cortas ("esperar tokens, parsear texto, reintentar, pagar de más"). |
| 4 | **Tesis en una frase** | Dar el giro | Quién hace qué: "El código conserva X. El modelo aporta Y." |
| 5 | **Comparativa** (📌 A vs B) | Lectura rápida, compartible | 4-5 dimensiones, formato `→ Dimensión` + una línea por lado. Incluir **una fila de debilidad propia** (credibilidad). |
| 6 | **Cómo aplicarlo** (📌 pasos) | Utilidad accionable = guardados | 5 pasos numerados, verbo en imperativo, ordenados de menor a mayor riesgo. |
| 7 | **Marco de cierre** | Frase memorable y citable | Reencuadra la culpa: "No es el modelo; es la arquitectura." Termina con un modelo mental de 2 piezas. |
| 8 | **Pregunta de comentario** | Disparar comentarios de calidad | Pregunta específica, respondible en una línea, con 👇. Ancla al rol del lector ("¿qué nodo de **tu** agente…?"). |
| 9 | **CTA + engagement** | Convertir alcance en seguidores | Una línea de follow + "Guarda 💾 Reacciona 👍 Comparte ♻️". |
| 10 | **Hashtags** | Descubrimiento | 3-5 (no 6+), de más amplio a más específico. |

Formato visual: **una idea por línea**, líneas en blanco entre bloques, 📌 como marcador de secciones, `→` como viñeta. Sin párrafos de más de 2 líneas.

## 2. Criterios de decisión (en vez de variantes)

El skill elige una sola combinación aplicando estas reglas, en orden:

**Tipo de hook** (según la forma del insight):
| Si el insight es… | Hook |
|---|---|
| Una creencia común que está mal | Contraintuitivo: "No es X, es Y" |
| Un lanzamiento/dato nuevo con implicación de arquitectura | Noticia + giro: "Lo más compartido esta semana no es X…" |
| Un costo oculto medible (con fuente) | Dato + insight |
| Una experiencia propia verificable de Cris | Historia corta (solo si Cris provee el hecho) |

Por defecto, contraintuitivo o noticia + giro: son los que mejor funcionan en la referencia y no requieren inventar experiencia.

**Checklist del hook (debe cumplir 4 de 5):**
1. Cabe en ~210 caracteres sin cortar el sentido.
2. Nombra algo específico (no "la IA está cambiando todo").
3. Contiene una tensión (X vs Y, esperado vs real).
4. Habla al líder, no al ingeniero (consecuencia de negocio antes que mecánica).
5. Se entiende sin haber leído el resto.

**Longitud:** 1.200-1.800 caracteres en el cuerpo. Si el insight no llena eso sin relleno, el post es más corto; no se estira.

**Voz:** primera persona de criterio, directa, sin jerga de hype ("revolucionario", "game-changer"). Aplicar `brand-voice-enforcement` antes de entregar; si choca con la guía, gana la guía.

**Idioma:** se escribe en el idioma de origen y se adapta (no traduce literal) al otro. Cifras, nombres propios y términos técnicos idénticos en ambos.

## 3. Salida (formato fijo)

Una sola respuesta, con estas secciones, en ES y en EN:

```
## Post de feed (texto que va FUERA del video)
<post completo listo para pegar, siguiendo la anatomía 1-10>

## Elementos del póster (para B3 linkedin-animated-post-builder)
- Título (1-2 líneas, afirmativo):
- Subtítulo (reformula el argumento; idealmente cadena "A → B → C"):
- Pasos/bullets del diagrama (2-4):
- Arquetipo sugerido (proceso con mejora / capas / comparación / árbol de decisión / línea de tiempo) y por qué:

## Notas de control
- Cifras usadas y su fuente (o "ninguna"):
- Qué se dejó fuera a propósito (otra tesis para otro ciclo):
- Checklist del hook: n/5
```

## 4. Condición de parada
Entrega la pieza y termina. No genera el visual (B3), no valida marca (B4), no agenda (B5). Si falta una fuente para una cifra clave o la idea no encaja en ningún pilar, **se detiene y pregunta** en vez de rellenar.

## 5. Esqueleto de patrón (no contenido)

```
Lo que más importa esta semana no es <novedad>. Es <implicación contraintuitiva>.

<Rol> no necesita más <lo que se asume>.
Necesita <lo que realmente falta>: <ejemplo 1>, <ejemplo 2>, <ejemplo 3>.

Hasta hoy hemos hecho <práctica ineficiente>. <Fricción 1>. <Fricción 2>. <Fricción 3>.

<Enfoque nuevo> invierte la interfaz. <Quién conserva qué>. <Quién aporta qué>.

📌 A vs B ↓
→ <Dimensión 1>
A: ...
B: ...
(… 4-5 dimensiones, una con la debilidad propia)

📌 Cómo aplicarlo:
1. ...
5. ...

<Frase de marco de 2 piezas>.
Si <síntoma>, <el problema no es X>. Es <Y>.

<Pregunta específica al rol del lector> 👇

Sígueme para más sobre <pilar> · Guarda 💾 Reacciona 👍 Comparte ♻️

#tag1 #tag2 #tag3
```
