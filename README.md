# humanizar

**Español** · [English](#english)

Skill para Claude Code que reescribe texto con señales de IA para que suene a la persona que
lo firma, en **español o inglés**, pensando en dos lectores a la vez: la persona que lo lee
y el detector de IA que lo puntúa. Además mide el antes y el después, comprueba que no se
perdió ni se inventó ninguna cifra, y limpia las huellas de origen de los archivos.

## Qué la hace distinta

- **Español de verdad, no traducido.** Patrones de escritura de IA propios del español
  ("cabe destacar", gerundios de relleno, "de manera + adjetivo" en serie) y lo que en
  español NO es señal. Incluye un chequeo de **persona gramatical**: al pasar un texto al
  español los modelos tienden a escribirlo en tercera persona ("Lideró", "su equipo")
  aunque el autor escriba en primera.
- **Las cifras no se tocan.** `medir.py` compara el antes y el después y lista cada número
  que desapareció o apareció. Una cifra nueva no aprobada es un dato inventado.
- **Limpieza de documentos.** `limpiar.py` deja un PDF o DOCX con solo título y autor:
  quita Creator/Producer (por ejemplo "HeadlessChrome"), XMP/C2PA, adjuntos, anotaciones,
  JavaScript y **texto oculto** (blanco, diminuto, invisible o fuera de la página). Después
  vuelve a auditar el archivo escrito; si algo queda, no lo entrega.
- **Honesta con los detectores.** No promete un puntaje: explica qué miden (estilo y
  estructura de frases, no autoría) y propone el ciclo de pasar el texto por el detector y
  reescribir solo las frases que marca.

## Instalación

En Claude Code:

```text
/plugin marketplace add AndyB840506/humanizar
/plugin install humanizar@humanizar
```

O copiando la carpeta a `~/.claude/skills/humanizar/`. Los scripts usan solo la librería
estándar de Python; para PDF hace falta `pip install pymupdf`.

## Uso

```text
/humanizar
[pega tu texto o la ruta de un archivo]
```

Los scripts también funcionan solos:

```text
python scripts/medir.py antes.txt despues.txt          # señales y diferencia de cifras
python scripts/limpiar.py documento.pdf                # solo reporta
python scripts/limpiar.py documento.pdf --aplicar --autor "Nombre Apellido"
```

## Límites

- Ningún método pasa todos los detectores, y un puntaje bajo no prueba nada sobre quién
  escribió el texto. `medir.py` es heurístico y no reemplaza a Grammarly, GPTZero ni
  Turnitin.
- Ningún script detecta ni borra marcas estadísticas en la elección de palabras (tipo
  SynthID); solo una reescritura real las rompe.
- Úsala con textos propios o con permiso de su autor, y nunca para presentar como propio un
  trabajo donde el uso de IA está prohibido.

## Créditos

- Los 26 patrones de `docs/patrones.md` son de [blader/humanizer](https://github.com/blader/humanizer)
  v4.0.0 (MIT), sin cambios. Licencia en `docs/LICENSE-blader-humanizer`.
- `docs/detectores.md` adapta ideas de
  [lakshitha-dev/ai-humanizer-skill](https://github.com/lakshitha-dev/ai-humanizer-skill) (MIT).
- El resto (versión en español, `medir.py`, `limpiar.py`) es propio, bajo licencia MIT.

---

## English

A Claude Code skill that rewrites AI-sounding text so it reads like the person who signs
it, in **Spanish or English**, for two readers at once: the human and the AI detector. It
measures before and after, checks that no number was lost or invented, and strips origin
traces from files.

**What sets it apart**

- **Real Spanish support:** Spanish-specific AI patterns, what is NOT a tell in Spanish, and
  a grammatical-person check (models drift into third person when translating into Spanish).
- **Numbers are protected:** `medir.py` lists every number that disappeared or appeared.
- **Document cleanup:** `limpiar.py` leaves a PDF or DOCX with only title and author. It
  removes producer strings, XMP/C2PA, attachments, annotations, JavaScript and hidden text
  (white, tiny, invisible or off-page), then re-audits the written file.
- **Honest about detectors:** no promised score. It explains what they measure and runs a
  feedback loop on the sentences they flag.

**Install:** `/plugin marketplace add AndyB840506/humanizar`, then
`/plugin install humanizar@humanizar`. Scripts are standard-library Python; PDF support
needs `pip install pymupdf`.

The skill instructions are written in Spanish; Claude follows them for English text too.

**Credits:** the 26 patterns come from [blader/humanizer](https://github.com/blader/humanizer)
v4.0.0 (MIT, unchanged). Detector notes adapt
[lakshitha-dev/ai-humanizer-skill](https://github.com/lakshitha-dev/ai-humanizer-skill) (MIT).
Everything else is original, MIT licensed.
