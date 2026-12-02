# Humanizar: paso a paso

Seguir en orden. Las reglas por registro (CV, post, tecnico, chat) estan en `docs/registros.md`.

## Paso 1: Entender el encargo

Sin interrogar: deducir lo que se pueda y preguntar solo lo que falte, en un solo mensaje.

- **Entrada:** texto pegado o ruta de archivo (.txt .md .html .pdf .docx).
- **Idioma:** ES, EN o ambos. Si es ES, cargar también `docs/patrones-es.md`.
- **Registro:** CV, post, correo, artículo, documento técnico, chat informal.
- **Lector:** solo humano, o también un detector. Si hay detector, cuál.
- **Muestra de voz:** si hay detector de por medio, pedir UNA vez 2-3 textos que la persona
  escribió sin IA. Si no tiene, seguir sin ella y decir que es la palanca más fuerte.

Si el archivo es un PDF o DOCX que no se puede editar en su sitio, buscar primero la fuente
(HTML, MD, DOCX original). Si no hay, se reescribe y se regenera el archivo.

## Paso 2: Diagnóstico (antes de tocar nada)

1. Leer el texto completo.
2. Guardar el texto original como `.txt` en el scratchpad y correr:
   `python -P <skill>/scripts/medir.py original.txt`
3. Si es un archivo, correr `python -P <skill>/scripts/limpiar.py <archivo>` (solo reporta).
4. Marcar las señales de `docs/patrones.md`, de la más fuerte a la más débil. Las §1-§5
   bastan con verlas una vez; las marcadas *weak alone* necesitan otras cerca.

Mostrar el diagnóstico en una tabla corta: señal, dónde está, qué se hará.

## Paso 3: Reescribir

Aplicar a la vez, no en pasadas sueltas:

- Los patrones (`docs/patrones.md` + `docs/patrones-es.md`).
- Las palancas de `docs/detectores.md`: voz del autor, detalle específico, variación real
  del largo, reconstruir la lógica.
- Las reglas del registro (`docs/registros.md`).

Lo que **no** hacer: apilar aproximaciones ("about", "roughly", "cerca de"); reescribir
todo con el mismo molde de frase; meter faltas a propósito; cambiar sinónimos y llamarlo
reescritura.

## Paso 4: Comprobar

0. **Texto en español: la persona gramatical es la del original.** Al traducir o
   reescribir al español hay una tendencia fuerte a pasar a tercera persona ("Lideró",
   "Gestionó", "su equipo", "el candidato") aunque el original esté en primera. Un CV,
   un perfil o un correo del autor van en primera persona ("Lideré", "mi equipo").
   `medir.py` imprime `persona (ES)` y lista cada frase con un verbo en tercera: revisarlas
   todas. Son correctas solo si el sujeto NO es el autor ("la retención mejoró", "el CSAT
   subió"). No confiar en un grep: `\b` no entiende las tildes.
1. `python -P <skill>/scripts/medir.py original.txt reescrito.txt`
   - **Cifras que desaparecieron / cifras nuevas:** las dos listas tienen que estar vacías,
     o cada entrada tiene que estar aprobada por el usuario. Una cifra nueva no aprobada es
     un dato inventado: se quita.
   - **Riesgo antes -> después:** si sube, ver qué componente subió y corregir eso.
2. Releer buscando lo que más sobrevive a una reescritura: §1 contrastes, §2 cierres,
   §6 tríos, §8 rayas, §19 negritas de etiqueta.
3. `python -P <skill>/scripts/limpiar.py reescrito.txt`: cero invisibles; las rayas que
   reporta se reescriben a mano (salvo que la muestra del autor las use).

## Paso 5: Limpiar huellas del archivo final

- **Texto:** `limpiar.py <archivo> --aplicar` escribe `<nombre>.limpio.<ext>` al lado. El
  original no se toca.
- **PDF:** regenerar desde la fuente ya limpia y después correr
  `limpiar.py <archivo.pdf> --aplicar --autor "Nombre Apellido"`. Deja solo título y
  autor, y quita:
  - Creator/Producer (por ejemplo "HeadlessChrome" o "Skia/PDF");
  - el XMP, que es donde vive C2PA;
  - adjuntos, anotaciones, JavaScript y metadatos por página;
  - **texto oculto**: casi blanco, menor de 3 pt, modo invisible, transparente o fuera de
    la página. Se detecta con `get_texttrace()`, porque `get_text()` no ve el texto que
    cae fuera de la página.

  Después vuelve a auditar el archivo escrito: ningún rastro en ningún objeto, mismas
  páginas, mismo texto visible. Si algo falla, borra la salida.
- **DOCX:** quita Application/AppVersion/Template, `custom.xml`, `customXml/`, comentarios
  y `people.xml`. Si encuentra texto oculto (`w:vanish`, blanco, diminuto), no escribe y
  pide corregir la fuente.
- **Marcas estadísticas** (tipo SynthID): ningún script las ve ni las borra; solo una
  reescritura real (Paso 3) las rompe. Decirlo si el usuario pregunta por "marca de agua".

## Paso 6: Entregar

- **Texto pegado:** primera reescritura, señales que sobrevivieron, versión final.
- **Archivo:** ruta absoluta del archivo final, y cuántas secciones se revisaron.
- Siempre:
  - el riesgo antes -> después de `medir.py`, con la advertencia de que es heurístico;
  - la lista de cifras cambiadas (vacía o aprobada);
  - lo que no se pudo arreglar por falta de datos del usuario, como preguntas concretas.
- **Si hay detector:** cerrar con el ciclo de `docs/detectores.md`: que el usuario lo pase
  por su detector y pegue el puntaje y las frases marcadas. La siguiente pasada toca solo
  esas frases.

## Si algo falla

- **`medir.py` dice "muy poco texto":** con menos de 3 frases o 40 palabras no hay nada que
  medir; reescribir solo con los patrones.
- **`import fitz` falla:** `pip install pymupdf`. Para leer un PDF sin pymupdf, usar Read y
  pegar el texto en un `.txt`.
- **El PDF salió de Edge sin marcadores de viñeta:** `medir.py` une las líneas por
  puntuación. Si las unidades no cuadran con lo que se ve, medir la fuente HTML en su lugar.

Validación del medidor (2026-12-02): sobre un CV real ordenó original < reescritura igual
que Grammarly (21.0 vs 29.7; Grammarly 19% vs 50%). Es un solo punto de control y la
diferencia depende del componente de aproximaciones, que se diseñó sospechando esa causa.
No está validado: sirve para ver qué se movió, no para predecir el puntaje.
