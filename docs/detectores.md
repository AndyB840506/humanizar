# Qué miran los detectores y qué se puede mover

Adaptado de [lakshitha-dev/ai-humanizer-skill](https://github.com/lakshitha-dev/ai-humanizer-skill)
(MIT, commit 6b1747c, 2026-06-26). Quité las afirmaciones que no pude verificar
(versiones y fechas de Pangram y GPTZero, el resultado "NeurIPS-2025"); si se necesitan,
abrir la fuente original antes de repetirlas.

## Dos familias, dos tácticas

| Familia | Ejemplos | Qué mide | Qué la mueve |
|---|---|---|---|
| **Estadística** | GPTZero (componente de perplejidad), DetectGPT, Binoculars, la mayoría de los gratuitos | Qué tan predecible es cada palabra (perplejidad) y qué tan parejas son las oraciones (burstiness) | Elegir palabras específicas en vez de la opción por defecto; variar mucho el largo de las oraciones; reconstruir la lógica, no cambiar sinónimos |
| **Clasificador entrenado** | Grammarly, Turnitin, Originality, Pangram, Copyleaks | Un modelo entrenado con miles de textos humanos y de IA; aprende el "estilo de IA" completo | Escribir con la voz real de una persona (muestra del autor) y el ciclo de retroalimentación con el detector |

Cambiar sinónimos o mover cláusulas **no sirve contra ninguna de las dos**: los
clasificadores se entrenan justo con la salida de los parafraseadores.

## Las palancas, en orden de fuerza

1. **La voz del autor (la más fuerte).** Pedir 2-3 textos que la persona escribió sin IA.
   Medir en ellos: largo medio y rango de las oraciones, cómo abre los párrafos, sus
   conectores, su puntuación, sus muletillas. Reescribir con eso. Vale más que todo lo demás.
2. **Detalle específico.** Nombres, cifras exactas, lugares, fechas, el detalle raro. Un
   modelo no puede predecir *cuál* detalle; por eso suben la perplejidad sin trucos.
   Nunca inventarlos: si falta el dato, preguntarlo.
3. **Variación real del largo.** Una oración de cuatro palabras. Después una larga que
   acumula, se corrige y termina tarde. Si todas caen dentro de ±5 palabras de la anterior,
   no está hecho. En viñetas de CV: alternar viñetas de 8 palabras con viñetas de 25.
4. **Reconstruir la lógica.** Unir dos oraciones en una con subordinada, partir una en dos,
   invertir causa y efecto, mover el énfasis. Reordenar palabras no mueve nada.
5. **Imperfección humana, no errores.** Una contracción aquí y la forma completa allá, una
   oración que empieza con "Y" o "Pero", un paréntesis que se corrige. Nunca meter faltas
   de ortografía: los clasificadores no las premian y el lector sí las nota.

## Lo que sube el puntaje sin querer (aprendido en el CV, 2026-12-02)

- **Aproximaciones apiladas.** Una reescritura de CV con seis ("about", "roughly", "close
  to", "around") subió en Grammarly de 19% a 50% (una sola medición del usuario). Que las
  aproximaciones sean la causa es una hipótesis: es lo que más subió en `medir.py`, pero ese
  componente lo agregué sospechando justo eso. Aun así, varias seguidas suenan a cifra
  fabricada. Preferir el número real o quitar la cifra.
- **Un solo molde de frase.** Reescribir todas las viñetas como "verbo, objeto; resultado"
  bajó la variación de largo (burstiness 0.44 -> 0.40). Conservar el desorden del original
  donde ya funcionaba.

## Si el usuario pasa el texto por un "humanizador" externo

El 2026-12-02 el AI Humanizer de Grammarly bajó un CV de 41% a 15% en su propio detector,
pero en el camino:
- cambió 7 afirmaciones (alcance del logro, quién hizo qué, una métrica distinta, un dato
  perdido, "all" agregado, el logro pasado a voz pasiva);
- quitó 16 guiones obligatorios ("out of stock escalation", "cross sell"), incluidas palabras
  clave de ATS;
- pasó a ortografía británica a medias ("centre", "programmes" junto a "Program").

Tratar esa salida como un borrador: tomar su estructura de frases (es lo que mueve su
detector), comparar afirmación por afirmación contra el texto anterior, restaurar guiones y
ortografía, y correr `medir.py` para las cifras. Con eso (la "v3") se reescanea.
Resultado ese día: la v3 corregida dio **el mismo 15%**. Las correcciones de significado,
los guiones y la ortografía no le costaron nada al detector; lo que lo movió fue la
estructura de frases. Una sola medición, pero apunta a que no hay que sacrificar
corrección por puntaje.

## El ciclo con el detector (cuando el usuario puede correrlo)

Claude no puede llamar a Grammarly ni a GPTZero; el usuario cierra el ciclo.

1. Entregar la reescritura.
2. El usuario la pasa por su detector y pega: el puntaje **y las frases que marcó**.
3. Reescribir solo las frases marcadas, más a fondo. No tocar las que pasaron (cambiarlas
   puede empeorarlas).
4. Repetir hasta el umbral del usuario o hasta que deje de bajar.

## Límites que hay que decir

- Ningún método pasa todos los detectores a la vez, y lo que hoy pasa puede no pasar el
  mes que viene.
- Los puntajes de los detectores no son probabilidades calibradas; varían entre corridas
  del mismo texto. Una sola medición no prueba nada.
- Los detectores marcan de más a quienes escriben en un idioma que no es el suyo: el README
  de lakshitha cita a Liang et al. (2023) con 61% de ensayos TOEFL marcados como IA. No
  abrí el estudio.
- El riesgo real es cambiar el significado. Un dato correcto vale más que un puntaje bajo.
