#!/usr/bin/env python3
"""
medir.py -- senales medibles de "texto de IA" en ES y EN, antes y despues.

Uso:
    python medir.py texto.txt                 # reporte de un archivo
    python medir.py antes.txt despues.txt     # comparacion lado a lado
    python medir.py --json texto.txt
Acepta .txt, .md, .html (quita etiquetas) y .pdf (requiere pymupdf).

QUE ES Y QUE NO ES
  * Es un medidor de senales de superficie: variacion del largo de las unidades
    (burstiness), frases tipicas de IA, aproximaciones apiladas, aperturas
    repetidas, molde "accion; resultado", caracteres raros.
  * NO es un detector. Grammarly, GPTZero, Turnitin y Pangram son clasificadores
    entrenados: un puntaje bajo aqui no garantiza nada alla. Sirve para saber
    si el texto se MOVIO en las senales medibles y cual sigue debil.
  * Los pesos del puntaje compuesto son heuristicos (no calibrados). Comparar
    antes/despues del mismo tipo de texto; no comparar un CV contra un ensayo.

UNIDADES
  Una vineta es una unidad; un parrafo se parte en oraciones. Se ignoran las
  lineas que no son prosa: listas de palabras clave (3+ separadores " · " o
  " | "), titulos y lineas de menos de 5 palabras. Las lineas que un PDF parte
  a mitad de frase se vuelven a unir.
"""
import sys, re, json, math, unicodedata, collections

# --- frases tipicas de IA (subcadena, sin distinguir mayusculas) ---------------
TELLS_EN = [
    "delve", "crucial", "pivotal", "tapestry", "testament", "underscore", "showcase",
    "intricate", "meticulous", "vibrant", "robust", "seamless", "leverage", "foster",
    "landscape", "realm", "navigate the", "at its core", "it's important to note",
    "it is important to note", "in today's", "when it comes to", "plays a key role",
    "play a key role", "plays a crucial role", "key clients", "key stakeholders",
    "stands as", "serves as", "boasts", "wide range of", "diverse array",
    "moreover", "furthermore", "additionally", "ultimately", "in conclusion",
    "not just", "not only", "rather than", "proven track record", "results-driven",
    "data-driven", "large-scale", "proactive", "spearheaded", "dynamic", "passionate",
    "with results such as", "protecting profitability", "ensuring", "highlighting",
    "enhance", "enhancing", "drive results", "end to end", "end-to-end",
]
TELLS_ES = [
    "cabe destacar", "es importante destacar", "es importante mencionar", "en resumen",
    "en conclusion", "en conclusión", "sin duda", "fundamental", "crucial", "clave para",
    "rol clave", "papel clave", "papel fundamental", "no solo", "sino tambien",
    "sino también", "en el panorama", "panorama actual", "potenciar", "impulsar",
    "robusto", "robusta", "sinergia", "de manera eficiente", "de forma integral",
    "integral", "proactivo", "proactiva", "orientado a resultados", "apasionado",
    "trayectoria comprobada", "a gran escala", "basado en datos", "asegurando",
    "garantizando", "destacando", "ademas,", "además,", "asimismo", "por otro lado",
    "en ultima instancia", "en última instancia", "de extremo a extremo",
]
# aproximaciones: una es normal, apiladas suenan a texto fabricado
HEDGES = [
    "about ", "roughly", "around ", "close to", "approximately", "nearly",
    "cerca de", "alrededor de", "casi ", "aproximadamente", "unos ", "unas ",
]
# caracteres que delatan origen (invisibles, espacios raros, tipografia de IA)
INVISIBLES = {0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF, 0x00AD, 0x202F, 0x00A0, 0x2009, 0x200A}
TYPO = {0x2014: "raya", 0x2013: "guion medio", 0x201C: "comilla curva", 0x201D: "comilla curva",
        0x2018: "comilla curva", 0x2019: "comilla curva", 0x2026: "elipsis"}
BULLET = re.compile(r"^\s*([-*•●▪]|\d+[.)])\s+")
WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)?", re.UNICODE)


def leer(path):
    low = path.lower()
    if low.endswith(".pdf"):
        import fitz  # pymupdf
        return "".join(p.get_text() for p in fitz.open(path))
    with open(path, encoding="utf-8") as fh:
        t = fh.read()
    if low.endswith((".html", ".htm")):
        t = re.sub(r"(?is)<(script|style|head).*?</\1>", " ", t)
        t = re.sub(r"(?i)<li[^>]*>", "\n- ", t)
        t = re.sub(r"(?i)</(p|li|h\d|div|ul|section|header)>|<br\s*/?>", "\n", t)
        t = re.sub(r"<[^>]+>", " ", t)
        import html
        t = html.unescape(t)
    return t


SEP = (" · ", " | ")


def no_es_prosa(s):
    """Titulo, linea de datos (cargo | fechas, empresa · ciudad) o lista de palabras clave."""
    if not s:
        return True
    if s.count(" · ") >= 3:                     # lista de palabras clave
        return True
    if any(x in s for x in SEP) and not re.search(r"[.!?]$", s):
        return True                                   # linea de datos
    if s.upper() == s and re.search(r"[A-Z]", s):     # TITULO EN MAYUSCULAS
        return True
    return len(WORD.findall(s)) < 5 and not re.search(r"[.!?]$", s)


def unidades(texto):
    """Vinetas y oraciones de prosa; une las lineas que un PDF parte a mitad de frase.
    Toda linea que no es prosa corta el bloque, para que un titulo no se pegue a un parrafo."""
    bloques, actual = [], None
    def cerrar():
        nonlocal actual
        if actual: bloques.append(actual)
        actual = None
    for raw in texto.splitlines():
        s = raw.strip()
        vineta = bool(BULLET.match(s))
        if vineta:
            s = BULLET.sub("", s)
        if no_es_prosa(s) and not (actual and not vineta and s[:1].islower() and s.count(" · ") < 3):
            cerrar(); continue
        fin_frase = actual and re.search(r"[.!?]$", actual["texto"])
        if vineta or actual is None or fin_frase:
            cerrar()
            actual = {"vineta": vineta, "texto": s}
        else:
            actual["texto"] += " " + s                # continuacion de la linea anterior
    cerrar()

    out = []
    for b in bloques:
        if b["texto"].count(" · ") >= 3:
            continue
        if b["vineta"]:
            out.append(b["texto"])
        else:
            out += [p for p in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý¿¡])", b["texto"])
                    if len(WORD.findall(p)) >= 5]
    return out


def patron(t):
    """Coincidencia por palabra completa: 'fundamental' no debe contar en 'Fundamentals'."""
    p = r"(?<![^\W_])" + re.escape(t)
    if re.match(r"[^\W_]", t[-1]):
        p += r"(?![^\W_])"
    return p


RANGO = re.compile(r"(\d{4}|[A-Z][a-z]{2}\.? \d{4}|Present|Actual)\s*[–-]\s*(\d{4}|[A-Z][a-z]{2}\.? \d{4}|Present|Actual|Presente)")


# --- persona gramatical en espanol --------------------------------------------
# Al traducir o reescribir al espanol, el modelo tiende a pasar a tercera persona
# ("Lidero", "Gestiono" -> "Lideró", "Gestionó"; "mi equipo" -> "su equipo").
# Preterito 3a persona: termina en -o con tilde (no -cion/-sion); 1a persona: en -e/-i con tilde.
NO_VERBO_O = re.compile(r"(ci|si|xi|gi)ón$|ón$")   # sustantivos: gestion, operacion, millon...
PRON_3 = re.compile(r"(?<![^\W_])(él|ella|su|sus|suyo|suya|el candidato|el profesional)(?![^\W_])", re.I)
PRON_1 = re.compile(r"(?<![^\W_])(yo|mi|mis|me|conmigo|nuestro|nuestra|nuestros|nuestras)(?![^\W_])", re.I)


def persona_es(unidades_txt):
    """Cuenta verbos en preterito de 1a y 3a persona y pronombres. Devuelve las frases en 3a."""
    v1, v3, frases3 = 0, 0, []
    for u in unidades_txt:
        palabras = WORD.findall(u)
        t3 = [w for w in palabras if len(w) > 3 and w.endswith("ó") and not NO_VERBO_O.search(w.lower())]
        t1 = [w for w in palabras if len(w) > 3 and w[-1] in "éí" and w.lower() not in ("también", "allí", "aquí", "así", "café", "bebé", "jabalí", "rubí")]
        v1 += len(t1); v3 += len(t3)
        if t3:
            frases3.append("[%s] %s" % (", ".join(t3), u[:90]))
    return {"verbos_1a": v1, "verbos_3a": v3,
            "pronombres_1a": sum(len(PRON_1.findall(u)) for u in unidades_txt),
            "pronombres_3a": sum(len(PRON_3.findall(u)) for u in unidades_txt),
            "frases_en_3a": frases3}


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def medir(texto):
    us = unidades(texto)
    largos = [len(WORD.findall(u)) for u in us]
    n, total = len(largos), sum(largos)
    prosa = " ".join(us)
    low = prosa.lower()

    caracteres = collections.Counter()
    # un guion medio entre dos fechas es tipografia correcta, no una senal
    for ch in RANGO.sub("", texto):
        o = ord(ch)
        if o in INVISIBLES:
            caracteres["invisible U+%04X" % o] += 1
        elif o in TYPO:
            caracteres[TYPO[o]] += 1
        elif unicodedata.category(ch) == "Cf":
            caracteres["formato U+%04X" % o] += 1
        elif o > 0x36F and unicodedata.name(ch, "").split(" ")[0] in ("CYRILLIC", "GREEK") and re.search(r"[A-Za-z]", texto):
            caracteres["homoglifo " + unicodedata.name(ch, "?")] += 1

    if n < 3 or total < 40:
        return {"riesgo": None, "nota": "muy poco texto de prosa para medir (%d unidades, %d palabras)" % (n, total),
                "caracteres": dict(caracteres)}

    mu = total / n
    sigma = math.sqrt(sum((l - mu) ** 2 for l in largos) / (n - 1))
    cv = sigma / mu

    tells = collections.Counter()
    for t in TELLS_EN + TELLS_ES:
        c = len(re.findall(patron(t), low))
        if c: tells[t] += c
    hedges = collections.Counter()
    cifra = r"(?:\d|a |an |half|one|two|three|a third|a quarter|a fifth|un |una |la mitad|medio)"
    for h in HEDGES:
        # "about/around/unos" solo cuentan antes de una cifra: "SOPs around customer satisfaction" no aproxima nada
        p = patron(h) + (cifra if h.strip() in ("about", "around", "unos", "unas", "casi", "nearly") else "")
        c = len(re.findall(p, low))
        if c: hedges[h.strip()] += c
    por100 = lambda k: k / total * 100

    primeras = collections.Counter(WORD.findall(u)[0].lower() for u in us if WORD.findall(u))
    apertura_top, apertura_n = primeras.most_common(1)[0]
    rep_aperturas = apertura_n / n
    molde = sum(1 for u in us if ";" in u) / n

    # --- compuesto 0-100 (heuristico, mas alto = mas "IA") ---
    comp = {
        "burstiness": clamp((0.55 - cv) / 0.35) * 30,          # cv>=0.55 humano, <=0.20 IA
        "frases_ia": clamp(por100(sum(tells.values())) / 3.0) * 30,
        "aproximaciones": clamp((por100(sum(hedges.values())) - 0.15) / 0.6) * 15,
        "aperturas": clamp((rep_aperturas - 0.12) / 0.25) * 10,
        "molde_punto_y_coma": clamp((molde - 0.15) / 0.35) * 5,
        "caracteres": min(sum(caracteres.values()) * 2, 10),
    }
    riesgo = round(sum(comp.values()), 1)
    es = sum(len(re.findall(patron(t), low)) for t in ("el", "la", "de", "que", "los", "con", "por")) > total * 0.08
    return {
        "riesgo": riesgo,
        "persona_es": persona_es(us) if es else None,
        "senales": {
            "unidades": n, "palabras": total,
            "largo_medio": round(mu, 1), "desv_largo": round(sigma, 1),
            "burstiness_cv": round(cv, 3),
            "frases_ia_por_100": round(por100(sum(tells.values())), 2),
            "aproximaciones_por_100": round(por100(sum(hedges.values())), 2),
            "apertura_mas_repetida": "%s (%d de %d)" % (apertura_top, apertura_n, n),
            "unidades_con_punto_y_coma": "%d%%" % round(molde * 100),
        },
        "componentes": {k: round(v, 1) for k, v in comp.items()},
        "frases_ia": dict(tells.most_common()),
        "aproximaciones": dict(hedges),
        "caracteres": dict(caracteres),
    }


def reporte(nombre, r):
    out = ["== " + nombre]
    if r["riesgo"] is None:
        out.append("  " + r["nota"])
    else:
        out.append("  Riesgo estimado: %s/100  (heuristico; NO equivale a Grammarly/GPTZero)" % r["riesgo"])
        for k, v in r["senales"].items():
            out.append("  %-26s %s" % (k, v))
        out.append("  componentes: " + ", ".join("%s %s" % kv for kv in r["componentes"].items()))
        if r["frases_ia"]: out.append("  frases IA: " + ", ".join("%s x%d" % kv for kv in r["frases_ia"].items()))
        if r["aproximaciones"]: out.append("  aproximaciones: " + ", ".join("%s x%d" % kv for kv in r["aproximaciones"].items()))
        p = r.get("persona_es")
        if p:
            out.append("  persona (ES): verbos 1a %d / 3a %d; pronombres 1a %d / 3a %d"
                       % (p["verbos_1a"], p["verbos_3a"], p["pronombres_1a"], p["pronombres_3a"]))
            if p["verbos_3a"]:
                out.append("  REVISAR, posible 3a persona (comparar con la persona del original):")
                out += ["     " + f for f in p["frases_en_3a"]]
    out.append("  caracteres raros: " + (", ".join("%s x%d" % kv for kv in r["caracteres"].items()) or "ninguno"))
    return "\n".join(out)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__); sys.exit(1)
    rs = [(a, medir(leer(a))) for a in args]
    if "--json" in sys.argv:
        print(json.dumps({a: r for a, r in rs}, ensure_ascii=False, indent=2))
        return
    for a, r in rs:
        print(reporte(a.replace("\\", "/").split("/")[-1], r))
    if len(rs) == 2:
        if rs[0][1]["riesgo"] is not None and rs[1][1]["riesgo"] is not None:
            print("\n== antes -> despues: %s -> %s" % (rs[0][1]["riesgo"], rs[1][1]["riesgo"]))
        # cifras: lo que mas facil se pierde o se inventa al reescribir
        num = re.compile(r"\d[\d.,]*%?")
        a = collections.Counter(num.findall(leer(args[0])))
        b = collections.Counter(num.findall(leer(args[1])))
        print("== cifras que desaparecieron:", dict(a - b) or "ninguna")
        print("== cifras nuevas:", dict(b - a) or "ninguna")


if __name__ == "__main__":
    main()
