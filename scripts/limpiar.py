#!/usr/bin/env python3
"""
limpiar.py -- quita huellas de origen de un texto o archivo.

Uso:
    python limpiar.py archivo                      # SOLO reporta (no escribe nada)
    python limpiar.py archivo --aplicar            # escribe archivo.limpio.<ext>
    python limpiar.py archivo --aplicar --autor "Nombre Apellido"   # PDF/DOCX: fija autor

Texto (.txt .md .html .csv):
  * Quita caracteres invisibles (U+200B/C/D, U+2060, U+FEFF, guion suave) y otros de formato (Cf).
  * Espacios raros (NBSP, finos) -> espacio normal.
  * Homoglifos cirilicos/griegos DENTRO de palabras latinas -> letra latina.
  * Comillas curvas -> rectas; elipsis -> "...".
  * Rayas (U+2014) y guiones medios fuera de rangos de fechas: los REPORTA con su contexto,
    no los cambia. Reemplazar una raya exige reescribir la frase, y eso no lo hace un script.
PDF (requiere pymupdf):
  * Reporta y limpia Creator/Producer (p. ej. "HeadlessChrome", "Skia/PDF", nombres de apps de IA),
    borra el XMP (donde vive C2PA / trainedAlgorithmicMedia), conserva Title y fija Author si se pide.
DOCX:
  * Reporta core.xml / app.xml / custom.xml. Con --aplicar: borra Application/AppVersion/Template,
    borra custom.xml (donde algunas apps dejan etiquetas de IA) y fija creator/lastModifiedBy si se pide.

Nunca sobrescribe el original: escribe <nombre>.limpio.<ext> al lado. Verifica cada cambio
contando antes y despues; si un conteo no cuadra, no escribe.
"""
import sys, os, re, unicodedata, collections, zipfile, shutil

INVISIBLES = {0x200B: "", 0x200C: "", 0x200D: "", 0x2060: "", 0xFEFF: "", 0x00AD: ""}
ESPACIOS = {0x00A0: " ", 0x202F: " ", 0x2009: " ", 0x200A: " ", 0x2007: " ", 0x2002: " ", 0x2003: " "}
TIPO = {0x201C: '"', 0x201D: '"', 0x201E: '"', 0x2018: "'", 0x2019: "'", 0x201A: "'", 0x2026: "..."}
# homoglifos frecuentes (cirilico y griego) -> latino
HOMO = {"а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x",
        "у": "y", "і": "i", "ј": "j", "ѕ": "s", "А": "A", "В": "B",
        "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O", "Р": "P",
        "С": "C", "Т": "T", "Х": "X", "ο": "o", "α": "a", "Ο": "O",
        "Α": "A", "Β": "B", "Ε": "E", "Η": "H", "Κ": "K", "Μ": "M",
        "Ν": "N", "Ρ": "P", "Τ": "T", "Χ": "X", "Υ": "Y", "Ζ": "Z"}
RANGO = re.compile(r"(\d{4}|[A-Za-z]{3}\.? \d{4}|Present|Presente|Actual)\s*–\s*(\d{4}|[A-Za-z]{3}\.? \d{4}|Present|Presente|Actual)")
SOSPECHOSOS = ("headlesschrome", "skia", "chatgpt", "openai", "claude", "anthropic", "gemini",
               "copilot", "jasper", "c2pa", "trainedalgorithmicmedia", "ai generated", "ai-generated")


def limpiar_texto(t):
    cambios = collections.Counter()
    out = []
    for i, ch in enumerate(t):
        o = ord(ch)
        if o in INVISIBLES:
            cambios["invisible U+%04X" % o] += 1; continue
        if o in ESPACIOS:
            cambios["espacio raro U+%04X" % o] += 1; out.append(" "); continue
        if o in TIPO:
            cambios["tipografia U+%04X" % o] += 1; out.append(TIPO[o]); continue
        if ch in HOMO:
            vecinos = t[max(0, i - 1):i] + t[i + 1:i + 2]
            if re.search(r"[A-Za-z]", vecinos):
                cambios["homoglifo %s" % unicodedata.name(ch, "?")] += 1; out.append(HOMO[ch]); continue
        if unicodedata.category(ch) == "Cf" and ch not in "\n\t":
            cambios["formato U+%04X" % o] += 1; continue
        out.append(ch)
    limpio = "".join(out)
    # rayas: solo se reportan
    sin_rangos = RANGO.sub("", limpio)
    rayas = [sin_rangos[max(0, m.start() - 30):m.end() + 30] for m in re.finditer(r"[—–]", sin_rangos)]
    return limpio, cambios, rayas


def ruta_salida(p):
    base, ext = os.path.splitext(p)
    return base + ".limpio" + ext


def texto_oculto(d):
    """Texto que el lector no ve pero un parser si: casi blanco, diminuto o fuera de la pagina.
    Es la forma mas comun de esconder una firma o una instruccion en un PDF."""
    # get_texttrace() lista TODO lo que se dibuja, con su caja. get_text() no sirve aqui: descarta
    # el texto fuera de la pagina incluso sin el flag de recorte (probado 2026-12-02 con un
    # texto inyectado en y=893 de una pagina de 842).
    hallazgos = []
    for n, pg in enumerate(d):
        area = pg.rect
        for s in pg.get_texttrace():
            texto = "".join(chr(c[0]) for c in s["chars"])
            if not texto.strip():
                continue
            color = s.get("color") or (0, 0, 0)
            motivo = ("modo invisible" if s.get("type") == 3 else
                      "transparente" if s.get("opacity", 1) < 0.1 else
                      "fuera de la pagina" if not area.intersects(s["bbox"]) else
                      "casi blanco" if len(color) >= 3 and min(color[:3]) >= 0.94 else
                      "diminuto %.1fpt" % s["size"] if s["size"] < 3 else "")
            if motivo:
                hallazgos.append((n, s["bbox"], motivo, texto[:60]))
    return hallazgos


def escanear_pdf(d):
    """Recorre TODOS los objetos del PDF (diccionarios y streams descomprimidos)."""
    r = {"marcas": collections.Counter(), "javascript": 0, "pieceinfo": 0, "metadata_streams": 0}
    # el texto de las paginas lo revisa texto_oculto(); aqui se saltan los streams de contenido
    # y las fuentes, para que un "Claude API" visible en el CV no cuente como rastro
    contenido = {x for pg in d for x in pg.get_contents()}
    for x in range(1, d.xref_length()):
        try:
            obj = d.xref_object(x, compressed=False) or ""
        except Exception:
            continue
        cuerpo = obj
        es_fuente = re.search(r"/Length[123]\b|/Subtype\s*/(Type1C|CIDFontType0C|OpenType)", obj)
        if d.xref_is_stream(x) and x not in contenido and not es_fuente:
            try:
                cuerpo += (d.xref_stream(x) or b"").decode("latin-1")
            except Exception:
                pass
        low = cuerpo.lower()
        for s in SOSPECHOSOS:
            if s in low:
                r["marcas"][s] += 1
        if "/javascript" in low or "/js " in low or "/js(" in low:
            r["javascript"] += 1
        if "/pieceinfo" in low:
            r["pieceinfo"] += 1
        if "/type/metadata" in low.replace(" ", ""):
            r["metadata_streams"] += 1
    return r


def auditar_pdf(d):
    meta = {k: v for k, v in (d.metadata or {}).items() if v and k not in ("format", "encryption")}
    xmp = d.get_xml_metadata() or ""
    esc = escanear_pdf(d)
    anot = sum(1 for pg in d for _ in (pg.annots() or []))
    return {"metadatos": meta, "xmp_bytes": len(xmp), "adjuntos": d.embfile_count(),
            "anotaciones": anot, "javascript": esc["javascript"], "pieceinfo": esc["pieceinfo"],
            "metadata_streams": esc["metadata_streams"], "marcas": dict(esc["marcas"]),
            "texto_oculto": texto_oculto(d)}


def imprimir_auditoria(a):
    print("  metadatos:", a["metadatos"] or "ninguno")
    for k in ("xmp_bytes", "adjuntos", "anotaciones", "javascript", "pieceinfo", "metadata_streams"):
        print("  %-17s %s" % (k, a[k]))
    print("  marcas sospechosas (todos los objetos y streams):", a["marcas"] or "ninguna")
    print("  texto oculto:", len(a["texto_oculto"]) or "ninguno")
    for n, _, motivo, t in a["texto_oculto"][:10]:
        print("     pag %d, %s: %r" % (n + 1, motivo, t))


def pdf(p, aplicar, autor):
    import fitz
    d = fitz.open(p)
    a = auditar_pdf(d)
    imprimir_auditoria(a)
    texto = "".join(pg.get_text() for pg in d)
    _, cambios, rayas = limpiar_texto(texto)
    print("  caracteres raros en el texto visible:", dict(cambios) or "ninguno", "| rayas fuera de fechas:", len(rayas))
    if cambios:
        print("  AVISO: el texto trae caracteres raros; hay que limpiarlos en la FUENTE y regenerar el PDF.")
    if not aplicar:
        return
    titulo = d.metadata.get("title", "")
    autor = autor or d.metadata.get("author", "")
    # 1) texto oculto: se tacha (redaccion) antes de todo lo demas
    for n, bbox, _, _ in a["texto_oculto"]:
        d[n].add_redact_annot(fitz.Rect(bbox))
    for pg in d:
        pg.apply_redactions(images=getattr(fitz, "PDF_REDACT_IMAGE_NONE", 0))
    # 2) scrub: metadatos, XMP, adjuntos, miniaturas, texto invisible por modo de render
    d.scrub(remove_links=False, redact_images=0)
    # 3) lo que scrub deja: anotaciones (notas, firmas) y JavaScript de apertura del documento
    for pg in d:
        for an in list(pg.annots() or []):
            pg.delete_annot(an)
    cat = d.pdf_catalog()
    for k in ("OpenAction", "AA", "Names/JavaScript", "Names/EmbeddedFiles", "PieceInfo", "Metadata"):
        if d.xref_get_key(cat, k)[0] != "null":
            d.xref_set_key(cat, k, "null")
    for pg in d:
        for k in ("PieceInfo", "Metadata", "AA"):
            if d.xref_get_key(pg.xref, k)[0] != "null":
                d.xref_set_key(pg.xref, k, "null")
    # 3) solo titulo y autor; nada de Creator/Producer
    d.set_metadata({"title": titulo, "author": autor})
    out = ruta_salida(p)
    d.save(out, garbage=4, deflate=True, clean=True)
    # 4) verificacion sobre el archivo escrito, no sobre el documento en memoria
    d2 = fitz.open(out)
    a2 = auditar_pdf(d2)
    print("  -- despues de limpiar --")
    imprimir_auditoria(a2)
    visible_antes = texto
    for _, _, _, t in a["texto_oculto"]:
        visible_antes = visible_antes.replace(t, "", 1)
    sobra = set(a2["metadatos"]) - {"title", "author"}
    ok = (not sobra and not a2["xmp_bytes"] and not a2["adjuntos"] and not a2["javascript"]
          and not a2["pieceinfo"] and not a2["metadata_streams"] and not a2["marcas"]
          and not a2["texto_oculto"] and d2.page_count == d.page_count
          and re.sub(r"\s+", "", "".join(pg.get_text() for pg in d2)) == re.sub(r"\s+", "", visible_antes))
    print("  escrito:", out, "| verificacion:", "OK" if ok else "FALLO")
    d2.close()
    if not ok:
        os.remove(out); print("  no se deja el archivo a medias: borrado."); sys.exit(2)


def docx(p, aplicar, autor):
    z = zipfile.ZipFile(p)
    partes = {n: z.read(n).decode("utf-8", "replace") for n in z.namelist() if n.startswith("docProps/")}
    for n, x in partes.items():
        campos = re.findall(r"<(?:\w+:)?(\w+)[^>/]*>([^<]{1,80})</", x)
        print("  %s: %s" % (n, campos or "(vacio)"))
    marcas = [s for s in SOSPECHOSOS if s in " ".join(partes.values()).lower()]
    print("  marcas sospechosas:", marcas or "ninguna")
    doc = z.read("word/document.xml").decode("utf-8")
    _, cambios, rayas = limpiar_texto(re.sub(r"<[^>]+>", "", doc))
    print("  caracteres raros en el texto:", dict(cambios) or "ninguno", "| rayas fuera de fechas:", len(rayas))
    # texto oculto: w:vanish, color blanco, tamano < 3pt (w:sz en medios puntos)
    ocultos = (len(re.findall(r"<w:vanish/>", doc)) + len(re.findall(r'<w:color w:val="(?:FFFFFF|FEFEFE|FDFDFD)"', doc, re.I))
               + sum(1 for v in re.findall(r'<w:sz w:val="(\d+)"', doc) if int(v) < 6))
    extras = [n for n in z.namelist() if n.startswith("customXml/") or n in ("word/comments.xml", "word/people.xml", "word/commentsExtended.xml")]
    print("  texto oculto (vanish/blanco/diminuto):", ocultos or "ninguno")
    print("  partes extra (comentarios, personas, customXml):", extras or "ninguna")
    if ocultos:
        print("  AVISO: hay texto oculto; quitarlo en la FUENTE y volver a exportar. No se escribe.")
        if aplicar:
            sys.exit(2)
    if not aplicar:
        return
    out = ruta_salida(p)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as w:
        for item in z.infolist():
            if item.filename == "docProps/custom.xml" or item.filename in extras:
                continue
            data = z.read(item.filename)
            if item.filename == "docProps/app.xml":
                s = data.decode("utf-8")
                s = re.sub(r"<(Application|AppVersion|Template)>[^<]*</\1>", "", s)
                data = s.encode("utf-8")
            elif item.filename == "docProps/core.xml" and autor:
                s = data.decode("utf-8")
                s = re.sub(r"(<dc:creator>)[^<]*(</dc:creator>)", r"\g<1>%s\g<2>" % autor, s)
                s = re.sub(r"(<cp:lastModifiedBy>)[^<]*(</cp:lastModifiedBy>)", r"\g<1>%s\g<2>" % autor, s)
                data = s.encode("utf-8")
            elif item.filename == "[Content_Types].xml":
                data = re.sub(rb'<Override PartName="/(docProps/custom|word/comments|word/people|word/commentsExtended)\.xml"[^>]*/>', b"", data)
            elif item.filename in ("_rels/.rels", "word/_rels/document.xml.rels"):
                data = re.sub(rb'<Relationship [^>]*Target="(docProps/custom|comments|people|commentsExtended|\.\./customXml/[^"]*)\.?(xml)?"[^>]*/>', b"", data)
            w.writestr(item, data)
    z2 = zipfile.ZipFile(out)
    ok = z2.testzip() is None and "docProps/custom.xml" not in z2.namelist()
    app = z2.read("docProps/app.xml").decode("utf-8") if "docProps/app.xml" in z2.namelist() else ""
    ok = ok and "<Application>" not in app
    print("  escrito:", out, "| verificacion:", "OK" if ok else "FALLO")
    if not ok:
        os.remove(out); sys.exit(2)


def texto(p, aplicar):
    with open(p, encoding="utf-8", newline="") as fh:
        t = fh.read()
    limpio, cambios, rayas = limpiar_texto(t)
    print("  cambios:", dict(cambios) or "ninguno")
    print("  rayas/guiones medios fuera de fechas (reescribir a mano): %d" % len(rayas))
    for r in rayas[:15]:
        print("     ...%s..." % r.replace("\n", " "))
    if aplicar and cambios:
        # control: lo que se quito tiene que cuadrar con el conteo
        quitados = sum(v for k, v in cambios.items() if k.startswith(("invisible", "formato")))
        if len(t) - len(limpio) + sum(2 for k, v in cambios.items() if "U+2026" in k for _ in range(v)) != quitados:
            print("  FALLO de control: el largo no cuadra con los cambios; no se escribe."); sys.exit(2)
        out = ruta_salida(p)
        with open(out, "w", encoding="utf-8", newline="") as fh:
            fh.write(limpio)
        print("  escrito:", out)


def main():
    args = [a for a in sys.argv[1:]]
    if not args or args[0].startswith("--"):
        print(__doc__); sys.exit(1)
    p = args[0]
    aplicar = "--aplicar" in args
    autor = args[args.index("--autor") + 1] if "--autor" in args else ""
    print("==", p)
    ext = os.path.splitext(p)[1].lower()
    if ext == ".pdf":
        pdf(p, aplicar, autor)
    elif ext == ".docx":
        docx(p, aplicar, autor)
    else:
        texto(p, aplicar)


if __name__ == "__main__":
    main()
