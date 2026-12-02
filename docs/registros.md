# Reglas por registro

**CV / hoja de vida**
- Las viñetas sin sujeto, las listas de palabras clave (para el ATS), las etiquetas en
  negrita de "Competencias" y los rangos de fechas con guion medio son el estilo normal de un
  CV: no se tocan.
- Cifras: la real o ninguna. Si el autor no recuerda la exacta y eligió aproximar, máximo
  dos palabras de aproximación ("roughly", "cerca de") en todo el documento; el resto como
  fracción simple ("by a quarter", "en un tercio").
- Partir del texto del autor y hacer cambios puntuales rinde más que reescribir todo: en el
  CV de 2026-12-02 la reescritura completa subió el puntaje de Grammarly (19% -> 50%).
- Alternar viñetas cortas (8-10 palabras) con largas (25+). No todas "verbo; resultado".
- En el PDF, ninguna palabra clave con guion puede quedar partida al final de línea: al
  copiar o al pasar por un ATS, "cross-sell" se lee "cross- sell". Comprobarlo con el texto
  del PDF (líneas que terminan en "-") y envolver la palabra en `white-space: nowrap`.
  Regenerar el PDF sobrescribe el limpio: correr `limpiar.py` después de CADA render.
- Cada viñeta, un hecho comprobable en entrevista. "Large-scale", "data-driven",
  "proactive", "key clients" y "results such as" se cambian por el hecho concreto.

**Post, artículo o correo personal**
- Conservar opiniones, dudas, humor y muletillas propias del autor.
- La voz del autor manda sobre los patrones, incluidas las rayas si las usa.

**Técnico, legal o de referencia**
- Neutro y llano. Tiene un techo de previsibilidad bajo: no romper la precisión por un
  puntaje.

**Chat, comentarios, reseñas**
- Suele ser humano ya. Si no hay al menos dos señales distintas, devolverlo igual.
