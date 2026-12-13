"""Compose a conceptual seafront development and furnished unit plans from a bounded Spanish brief.

Pure and deterministic: no network, subprocess, model weights or project code. The result is a
proposal. `site.json` follows `estate.Estate` and is the only file the production chain reads.
The request text is never stored; only allowlisted numeric and boolean inputs are kept.
"""
from hashlib import sha256
from importlib.metadata import version
from math import ceil
from pathlib import Path
import csv
import io
import json
import re
import struct
import unicodedata

LIMIT = 600
WORDS = dict(un=1, una=1, uno=1, dos=2, tres=3, cuatro=4, cinco=5, seis=6, siete=7, ocho=8, nueve=9,
             diez=10, doce=12, veinte=20, treinta=30, cuarenta=40, cincuenta=50, sesenta=60)
N = "(" + "|".join([r"\d{1,3}"] + sorted(WORDS, key=len, reverse=True)) + ")"
M = r"(\d{1,3}(?:[.,]\d{1,2})?)"
UNITS = r"(?:departamentos|deptos|depas|condominios|condos|unidades|villas)"
RULES = [
    ("departamentos", rf"\b{N} {UNITS}\b"),
    ("niveles", rf"\b{N} (?:niveles|nivel|pisos|piso|plantas)\b"),
    ("recamaras", rf"\b{N} (?:recamaras|recamara|habitaciones|dormitorios)\b"),
    ("modulo", rf"\bmodulos? de {M} ?(?:x|por) ?{M}(?: ?(?:m|metros))?\b"),
    ("terreno", rf"\b(?:terreno|predio|lote) de {M} ?(?:x|por) ?{M}(?: ?(?:m|metros))?\b"),
    ("albercas", rf"\b(?:{N} )?(albercas?|piscinas?)\b"),
    ("mar", r"\b(?:frente al mar|frente a la playa|a pie de playa|vista al mar|frente de playa)\b"),
    ("lujo", r"\b(?:de lujo|lujo|premium|exclusivo)\b"),
    ("vegetacion", r"\b(?:vegetacion(?: tropical)?|palmeras|jardines|jardin)\b"),
    ("amueblado", r"\b(?:interiores amueblados|amueblados?|amuebladas?|con muebles)\b"),
    ("render", r"\b(?:iluminacion(?: ultrarrealista| ultra realista| realista)?|renders?(?: ultrarrealistas?)?|imagenes)\b"),
    ("recorrido", r"\b(?:recorrido(?: cinematografico| virtual)?|video)\b"),
    ("planos", r"\bplanos?(?: arquitectonicos?)?\b"),
    ("maqueta", r"\bmaqueta(?: interactiva)?\b"),
    ("web", r"\b(?:pagina web|sitio web)\b"),
    ("panel", r"\b(?:panel de ventas|inventario)\b"),
]
FILLER = set("""genera generar crea crear haz hacer arma armar un una uno el la los las de del con y e en
desarrollo inmobiliario proyecto conjunto residencial edificio complejo que tenga incluye incluya para por
favor quiero necesito todo""".split())
# Ancho de módulo por recámaras (lujo, base) y fondo interior. Metros.
WIDTH = {1: (6.6, 6.3), 2: (8.4, 7.2), 3: (11.6, 11.1)}
DEPTH = {1: (10.6, 10.2), 2: (12.4, 11.8), 3: (12.4, 11.8)}
SIDE, GLASS, BACK, WALL = .13, .06, .17, .10  # Igual que los sólidos de fachada en estate.py.
STAGES = dict(
    render=("estate", "cadena", "Render de Cycles con OIDN y AgX. La luz usa el sitio y la hora de la plantilla."),
    recorrido=("chain walk, chain-video", "cadena", "Recorrido de cámara en el visor y MP4 de prueba."),
    planos=("estate, compose", "cadena y compositor", "conjunto.dxf y planta.pdf del conjunto; planta amueblada DXF por tipo."),
    maqueta=("product", "cadena", "Verdugo-3D.html con maqueta, piezas, inventario y entrega."),
    web=("estate", "cadena", "HTML portátil y carpeta instalable. No se publica de forma automática."),
    panel=("estate", "cadena", "panel.html lleva un registro por módulo; inventario.csv lleva uno por departamento."),
    amueblado=("compose", "compositor", "interior-<tipo>.glb y .dxf. Todavía no se carga dentro del visor."),
    vegetacion=("estate", "cadena", "Palmas y agaves de ambientación fuera del sólido técnico."),
)


class BriefError(ValueError):
    pass


def norm(text):
    if not isinstance(text, str) or not text.strip() or len(text) > LIMIT:
        raise BriefError(f"El pedido debe ser un texto de hasta {LIMIT} caracteres.")
    t = unicodedata.normalize("NFD", text.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return " ".join(t.replace("×", "x").split())


def interpret(text):
    """Return allowlisted inputs and the count of fragments that were not understood."""
    work = norm(text)
    num = lambda v: int(v) if v.isdigit() else WORDS[v]
    dec = lambda v: float(v.replace(",", "."))
    got = dict(departamentos=None, niveles=None, recamaras=None, modulo=None, terreno=None, albercas=0,
               mar=False, lujo=False, vegetacion=False, amueblado=False, entregas=[])
    for key, rule in RULES:
        m = re.search(rule, work)
        if not m:
            continue
        work = work[:m.start()] + " " * (m.end() - m.start()) + work[m.end():]
        if key in ("departamentos", "niveles", "recamaras"):
            got[key] = num(m.group(1))
        elif key in ("modulo", "terreno"):
            got[key] = [dec(m.group(1)), dec(m.group(2))]
        elif key == "albercas":
            got[key] = num(m.group(1)) if m.group(1) else (2 if m.group(2).endswith("s") else 1)
        elif key in ("mar", "lujo", "vegetacion", "amueblado"):
            got[key] = True
            if key in STAGES:
                got["entregas"].append(key)
        else:
            got["entregas"].append(key)
    unknown = [" ".join(w for w in part.split() if w not in FILLER) for part in re.split(r"[,.;:]", work)]
    unknown = [u for u in unknown if u]
    if got["departamentos"] is None:
        raise BriefError("Indica cuántos departamentos, por ejemplo «40 departamentos».")
    limits = dict(departamentos=(2, 144), niveles=(1, 6), recamaras=(1, 3), albercas=(0, 4))
    for key, (lo, hi) in limits.items():
        if got[key] is not None and not lo <= got[key] <= hi:
            raise BriefError(f"{key} debe estar entre {lo} y {hi}.")
    return got, unknown


def resolve(got):
    """Turn the inputs into a program with every assumption written down."""
    n, lux = got["departamentos"], got["lujo"]
    notes, missing = [], []
    rec = got["recamaras"] or 2
    if not got["recamaras"]:
        notes.append("Dos recámaras por departamento.")
    if got["niveles"]:
        levels = got["niveles"]
    else:
        exact = [k for k in (4, 5, 3, 6, 2, 1) if n % k == 0 and n // k <= 24 and (k == 1 or n // k >= 2)]
        levels = exact[0] if exact else next((k for k in (4, 5, 3, 6, 2, 1) if ceil(n / k) <= 24), 6)
        notes.append(f"{levels} niveles, elegidos para repartir los departamentos en módulos iguales.")
    modules = ceil(n / levels)
    if modules > 24:
        raise BriefError("La cadena admite hasta 24 módulos. Sube los niveles o baja los departamentos.")
    if modules * levels != n:
        missing.append(f"{n} departamentos no se reparten en {levels} niveles completos. Se generaron "
                       f"{modules * levels}. Confirma el total o indica cuáles se retiran.")
    width, depth = WIDTH[rec][0 if lux else 1], DEPTH[rec][0 if lux else 1]
    if got["modulo"]:
        width, depth = got["modulo"]
        low = WIDTH[rec][0 if lux else 1], DEPTH[rec][0 if lux else 1]
        if not low[0] <= width <= 14 or not low[1] <= depth <= 16:
            raise BriefError(f"Con {rec} recámaras{' de lujo' if lux else ''} el módulo va de {low[0]} a 14 m "
                             f"de ancho y de {low[1]} a 16 m de fondo.")
    else:
        notes.append(f"Módulo de {width} x {depth} m.")
    if not got["mar"]:
        notes.append("El frente del terreno se toma como el lado de la vista.")
    program = dict(departamentos=modules * levels, pedidos=n, niveles=levels, modulos=modules, recamaras=rec,
                   lujo=lux, ancho=width, fondo=depth, terraza=3.2 if lux else 2.4,
                   altura_nivel=3.4 if lux else 3.1, albercas=got["albercas"], vegetacion=got["vegetacion"],
                   terreno=got["terreno"])
    missing += ["Medidas reales del terreno, colindancias y orientación. Se usó un rectángulo con el frente en y=0.",
                "Lista de precios por departamento. Todos quedan sin precio y disponibles.",
                "Teléfono de ventas en formato internacional para los enlaces del panel.",
                "Ubicación del sitio para el cálculo solar. La plantilla usa la costa de Oaxaca.",
                f"Aprobación del reparto: {modules} módulos de {levels} niveles."]
    return program, notes, missing


def masterplan(p, name):
    """Place modules, pools, beach club and lobby on a rectangular plot. Returns an Estate payload."""
    w, d, t, lux = p["ancho"], p["fondo"], p["terraza"], p["lujo"]
    per, gap, margin = (4 if w <= 9 else 3), (5. if lux else 4.), 4.
    span = lambda k: k * w + (ceil(k / per) - 1) * gap
    rows = [p["modulos"]]
    if span(rows[0]) > 150 - 2 * margin:
        rows = [ceil(p["modulos"] / 2), p["modulos"] // 2]
    aw, ad = (12., 6.) if lux else (9., 5.)
    pd, pools = (7. if lux else 5.), p["albercas"]
    front = max(span(k) for k in rows) + 2 * margin
    front = max(front, 2 * margin + aw + (4 + pools * 8 + (pools - 1) * 4 if pools else 0))
    y = 5 + max(ad, pd if pools else 0) + 4
    lw, ld = (10., 6.) if lux else (8., 5.)
    need = y + len(rows) * (t + d) + (len(rows) - 1) * 10 + 3 + ld + 3
    if p["terreno"]:
        if p["terreno"][0] < front or p["terreno"][1] < need:
            raise BriefError(f"El conjunto necesita un terreno de al menos {front:.1f} x {need:.1f} m.")
        front, need = p["terreno"]
    if front > 150 or need > 500:
        raise BriefError("El conjunto no cabe en un frente de 150 m. Baja departamentos o sube niveles.")
    r3 = lambda v: round(v, 3)
    condos, number = [], 0
    for k in rows:
        x = (front - span(k)) / 2
        groups = ceil(k / per)
        sizes = [k // groups] * groups
        for i in sorted(range(groups), key=lambda i: abs(i - (groups - 1) / 2))[:k % groups]:
            sizes[i] += 1  # Los bloques más largos van al centro.
        for size in sizes:
            for _ in range(size):
                number += 1
                condos.append(dict(n=number, x=[r3(x), r3(x + w)], y=[r3(y + t), r3(y + t + d)],
                                   terraza_desde=r3(y), estatus="disponible"))
                x += w
            x += gap
        y += t + d + 10
    back = y - 10
    start = margin + aw + 4
    length = min(25., (front - margin - start - (pools - 1) * 4) / pools) if pools else 0
    free = front - margin - start - pools * length - (pools - 1) * 4 if pools else 0
    alberca = [dict(x=[r3(start + free / 2 + i * (length + 4)), r3(start + free / 2 + i * (length + 4) + length)],
                    y=[5., r3(5 + pd)]) for i in range(pools)]
    return dict(proyecto=name, zona="Costa", ubicacion="Sitio por confirmar",
                terreno=dict(frente=r3(front), poligono=[[0., 0.], [r3(front), 0.], [r3(front), r3(need)], [0., r3(need)]]),
                niveles=p["niveles"], altura_nivel=p["altura_nivel"], condos=condos, alberca=alberca,
                amenidades=dict(x=[margin, margin + aw], y=[5., 5 + ad], altura=3.6),
                lobby=dict(x=[r3(front / 2 - lw / 2), r3(front / 2 + lw / 2)], y=[r3(back + 3), r3(back + 3 + ld)],
                           altura=4.2 if lux else 3.6), mar="y=0")


def interior(p):
    """Furnished plan of one unit type. Local metres: x across the front, y from the glass to the back."""
    w, d, t, lux, rec = p["ancho"], p["fondo"], p["terraza"], p["lujo"], p["recamaras"]
    X0, X1, Y0, Y1 = SIDE, w - SIDE, GLASS, d - BACK
    rooms, walls, doors, items, clear = [], [], [], [], {}

    def room(name, x0, y0, x1, y1, kind):
        rooms.append(dict(nombre=name, tipo=kind, x0=x0, y0=y0, x1=x1, y1=y1))
        return rooms[-1]

    def put(name, where, x, y, sx, sy, h, mat, z=0.):
        items.append(dict(nombre=name, habitacion=where, x=x, y=y, ancho=sx, largo=sy, alto=h, z=z, material=mat))

    def vwall(x, y0, y1, gaps):
        for a, b in sorted(gaps):
            if a - y0 > 1e-9:
                walls.append((x, y0, x + WALL, a))
            y0 = b
        if y1 - y0 > 1e-9:
            walls.append((x, y0, x + WALL, y1))

    def hwall(y, x0, x1, gap=None):
        if gap:
            walls.extend([(x0, y, gap[0], y + WALL), (gap[1], y, x1, y + WALL)])
        else:
            walls.append((x0, y, x1, y + WALL))

    def vdoor(name, x, a, b):
        doors.append(dict(habitacion=name, x0=x, y0=a, x1=x + WALL, y1=b,
                          libre=[(x - .9, a, x, b), (x + WALL, a, x + WALL + .9, b)]))
        return a, b

    def hdoor(name, y, a, b):
        doors.append(dict(habitacion=name, x0=a, y0=y, x1=b, y1=y + WALL,
                          libre=[(a, y - .9, b, y), (a, y + WALL, b, y + WALL + .9)]))
        return a, b

    def bath(name, r, mirror, suite):
        # Regadera al fondo del lado del muro medianero, inodoro y lavabo sin cruzar la puerta.
        fx = (lambda a, s: r["x0"] + r["x1"] - a - s) if mirror else (lambda a, s: a)
        if suite:
            put("Regadera", name, fx(r["x1"] - 1., 1.), r["y1"] - 1.4, 1., 1.4, .05, "ceramica")
            put("Cancel de vidrio", name, fx(r["x1"] - 1.02, .02), r["y1"] - 1.4, .02, 1.4, 2., "vidrio", .05)
            put("Inodoro", name, fx(r["x1"] - .68, .68), r["y0"] + .2, .68, .4, .42, "ceramica")
            vw = min(1.6, round(r["x1"] - r["x0"] - 2.25, 2))
            put("Lavabo doble" if vw >= 1.2 else "Lavabo", name, fx(r["x0"] + 1.05, vw), r["y1"] - .55, vw, .55, .85, "piedra")
        else:
            put("Regadera", name, fx(r["x1"] - .9, .9), r["y0"], .9, r["y1"] - r["y0"], .05, "ceramica")
            put("Cancel de vidrio", name, fx(r["x1"] - .92, .02), r["y0"], .02, r["y1"] - r["y0"], 2., "vidrio", .05)
            put("Inodoro", name, fx(r["x1"] - 1.6, .4), r["y1"] - .68, .4, .68, .42, "ceramica")
            put("Lavabo", name, fx(r["x0"] + .95, .7), r["y0"], .7, .5, .85, "piedra")

    # Columna principal a la derecha.
    wr = 3.7 if (lux and rec > 1) else 3.3 if (lux or rec > 1) else 3.0
    s = X1 - wr - WALL
    xa, xb = s + WALL, X1
    m, bp, b2 = (4.4, 2.3, 1.7) if lux else (4.0, 2.1, 1.6)
    main = room("Recámara principal", xa, Y0, xb, Y0 + m, "recamara")
    king = lux
    bl, bw = (2.05, 2.0) if king else (2.0, 1.6)
    put("Cama king" if king else "Cama queen", main["nombre"], xb - bl, Y0 + .9, bl, bw, .55, "lino")
    put("Cabecera", main["nombre"], xb - .08, Y0 + .9, .08, bw, 1.15, "madera")
    put("Buró", main["nombre"], xb - .5, Y0 + .35, .5, .5, .5, "madera")
    put("Buró", main["nombre"], xb - .5, Y0 + .95 + bw, .5, .5, .5, "madera")
    gaps = [vdoor(main["nombre"], s, main["y1"] - 1., main["y1"] - .1)]
    y = main["y1"]
    if rec == 1:
        hwall(y, xa, xb, hdoor("Vestidor", y, xa + .15, xa + .95))
        ves = room("Vestidor", xa, y + WALL, xb, y + WALL + 1.8, "servicio")
        put("Clóset de piso a techo", "Vestidor", xb - .6, ves["y0"] + .05, .6, 1.7, 2.3, "madera")
        y = ves["y1"]
        hwall(y, xa, xb, hdoor("Baño principal", y, xa + .15, xa + .95))
        ban = room("Baño principal", xa, y + WALL, xb, y + WALL + bp, "bano")
        bath("Baño principal", ban, False, True)
        y = ban["y1"]
        hwall(y, xa, xb)
        lav = room("Lavado", xa, y + WALL, xb, Y1, "servicio")
        gaps.append(vdoor("Lavado", s, lav["y0"] + .35, lav["y0"] + 1.15))
        for i, label in enumerate(("Lavadora", "Secadora")):
            put(label, "Lavado", xb - .65, lav["y0"] + .1 + i * .7, .65, .65, .9, "ceramica")
        clear["pie de cama principal"] = round(wr - bl, 3)
    else:
        put("Clóset", main["nombre"], xa, Y0 + .5, .6, 1.8, 2.3, "madera")
        clear["pie de cama principal"] = round(wr - bl - .6, 3)
        hwall(y, xa, xb, hdoor("Baño principal", y, xa + .15, xa + .95))
        ban = room("Baño principal", xa, y + WALL, xb, y + WALL + bp, "bano")
        bath("Baño principal", ban, False, True)
        y = ban["y1"]
        hwall(y, xa, xb)
        ba2 = room("Baño 2", xa, y + WALL, xb, y + WALL + b2, "bano")
        bath("Baño 2", ba2, False, False)
        gaps.append(vdoor("Baño 2", s, ba2["y0"] + .45, ba2["y0"] + 1.25))
        y = ba2["y1"]
        hwall(y, xa, xb)
        r2 = room("Recámara 2", xa, y + WALL, xb, Y1, "recamara")
        gaps.append(vdoor("Recámara 2", s, r2["y0"] + .1, r2["y0"] + 1.))
        put("Cama queen", "Recámara 2", xb - 2., r2["y1"] - 2.2, 2., 1.6, .55, "lino")
        put("Cabecera", "Recámara 2", xb - .08, r2["y1"] - 2.2, .08, 1.6, 1.15, "madera")
        put("Buró", "Recámara 2", xb - .45, r2["y1"] - .55, .45, .5, .5, "madera")
        put("Clóset", "Recámara 2", xa, r2["y0"] + 1.15, .6, min(1.8, round(r2["y1"] - r2["y0"] - 1.2, 3)), 2.3, "madera")
        clear["pie de cama 2"] = round(wr - 2.6, 3)
    vwall(s, Y0, Y1, gaps)

    # Tercera columna a la izquierda, solo con tres recámaras.
    L = X0
    estudio = None
    if rec == 3:
        wl = 3.4 if lux else 3.3
        px = X0 + wl
        L = px + WALL
        d3, b3 = (4.0, 1.9) if lux else (3.8, 1.7)
        r3_ = room("Recámara 3", X0, Y0, px, Y0 + d3, "recamara")
        put("Cama queen", "Recámara 3", X0, Y0 + .9, 2., 1.6, .55, "lino")
        put("Cabecera", "Recámara 3", X0, Y0 + .9, .08, 1.6, 1.15, "madera")
        put("Buró", "Recámara 3", X0, Y0 + .35, .45, .5, .5, "madera")
        put("Clóset", "Recámara 3", px - .6, Y0 + .3, .6, 1.8, 2.3, "madera")
        clear["pie de cama 3"] = round(wl - 2.6, 3)
        gl = [vdoor("Recámara 3", px, r3_["y1"] - 1., r3_["y1"] - .1)]
        y = r3_["y1"]
        hwall(y, X0, px)
        ba3 = room("Baño 3", X0, y + WALL, px, y + WALL + b3, "bano")
        bath("Baño 3", ba3, True, False)
        gl.append(vdoor("Baño 3", px, ba3["y0"] + .5, ba3["y0"] + 1.3))
        y = ba3["y1"]
        hwall(y, X0, px)
        lav = room("Lavado", X0, y + WALL, px, y + WALL + 1.8, "servicio")
        gl.append(vdoor("Lavado", px, lav["y0"] + .5, lav["y0"] + 1.3))
        for i, label in enumerate(("Lavadora", "Secadora")):
            put(label, "Lavado", X0, lav["y0"] + .1 + i * .7, .65, .65, .9, "ceramica")
        y = lav["y1"]
        hwall(y, X0, px)
        estudio = room("Estudio", X0, y + WALL, px, Y1, "estudio")
        gl.append(vdoor("Estudio", px, estudio["y0"] + .1, estudio["y0"] + 1.))
        put("Escritorio", "Estudio", X0, estudio["y0"] + 1.3, .7, 1.6, .75, "madera")
        put("Silla", "Estudio", X0 + .8, estudio["y0"] + 1.85, .5, .5, .48, "textil")
        put("Sofá cama", "Estudio", X0 + .6, estudio["y1"] - .95, 2., .95, .45, "textil")
        vwall(px, Y0, Y1, gl)

    # Planta abierta: sala al frente, comedor al centro y cocina al fondo con el acceso.
    W = s - L
    k = 3.6 if lux else 3.3
    sala = room("Sala", L, Y0, s, Y0 + m, "abierta")
    comedor = room("Comedor", L, Y0 + m, s, Y1 - k, "abierta")
    cocina = room("Cocina", L, Y1 - k, s, Y1, "abierta")
    put("Sofá", "Sala", L + .05, Y0 + .3, .95, 2.4, .42, "textil")
    put("Respaldo de sofá", "Sala", L + .05, Y0 + .3, .22, 2.4, .8, "textil")
    put("Mesa de centro", "Sala", L + 1.45, Y0 + .95, .6, 1.1, .36, "madera")
    put("Consola de TV", "Sala", s - .45, Y0 + .6, .45, 1.8, .5, "madera")
    clear["mesa de centro a consola"] = round(W - 2.5, 3)
    if W >= 4.:
        put("Sillón", "Sala", L + 1.4, Y0 + m - .95, .85, .85, .42, "textil")
    left = .95 if rec == 3 else .1
    tw = 1.1 if W - left - .95 - .9 >= 1.1 else .9
    tl = 2.2 if (tw > 1 and comedor["y1"] - comedor["y0"] >= 3.2) else 1.6
    gx = L + left + (W - left - .95 - tw - .9) / 2
    ty = (comedor["y0"] + comedor["y1"] - tl) / 2
    put("Mesa de comedor", "Comedor", gx + .45, ty, tw, tl, .75, "madera")
    seats = 3 if tl > 2 else 2
    for i in range(seats):
        cy = ty + (tl - seats * .45) / (seats + 1) * (i + 1) + i * .45
        put("Silla", "Comedor", gx, cy, .45, .45, .46, "textil")
        put("Silla", "Comedor", gx + .45 + tw, cy, .45, .45, .46, "textil")
    clear["paso junto al comedor"] = round(s - (gx + .9 + tw), 3)
    side = max(cocina["y0"] + .2, estudio["y0"] + 1.05 if estudio else 0)
    put("Cubierta de cocina", "Cocina", L, side, .62, round(Y1 - .85 - side, 3), .9, "piedra")
    put("Refrigerador", "Cocina", L, Y1 - .8, .75, .75, 1.9, "metal")
    run = round(min(1.6, s - 1.15 - (L + .75)), 3)
    if run >= .6:
        put("Cubierta de fondo", "Cocina", L + .75, Y1 - .62, run, .62, .9, "piedra")
    if W >= 4.:
        put("Isla", "Cocina", L + 1.72, Y1 - 3.2, .9, 1.6, .9, "piedra")
        for i in range(3):
            put("Banco", "Cocina", L + 2.67, Y1 - 3.1 + i * .5, .4, .4, .65, "madera")
        clear["isla a muro"] = round(W - 3.07, 3)
    doors.append(dict(habitacion="Acceso", x0=s - 1.05, y0=Y1, x1=s - .1, y1=d,
                      libre=[(s - 1.05, Y1 - .95, s - .1, Y1)]))

    # Terraza frente al vidrio.
    if t >= 2.8:
        for i in range(2):
            put("Camastro", "Terraza", .6 + i * 1., -2.3, .7, 1.9, .32, "textil")
    else:
        for i in range(2):
            put("Sillón exterior", "Terraza", .6 + i * 1.1, -1.3, .8, .8, .4, "textil")
    put("Mesa exterior", "Terraza", w - 2.3, -t / 2 - .45, .9, .9, .74, "madera")
    for dx in (-.55, .95):
        put("Silla exterior", "Terraza", w - 2.3 + dx, -t / 2 - .225, .45, .45, .45, "textil")
    if p["vegetacion"]:
        for x in (.25, w - .75):
            put("Macetero", "Terraza", x, -t + .3, .5, .5, .55, "piedra")
            put("Planta", "Terraza", x + .05, -t + .35, .4, .4, .9, "vegetal", .55)

    r3 = lambda v: round(v, 3)
    for r in rooms:
        r.update({q: r3(r[q]) for q in ("x0", "y0", "x1", "y1")})
        r["area_m2"] = round((r["x1"] - r["x0"]) * (r["y1"] - r["y0"]), 3)
    for it in items:
        it.update({q: r3(it[q]) for q in ("x", "y", "ancho", "largo", "alto", "z")})
    for dr in doors:
        dr.update({q: r3(dr[q]) for q in ("x0", "y0", "x1", "y1")})
        dr["libre"] = [[r3(v) for v in z] for z in dr["libre"]]
    name = f"{rec}R{'L' if lux else 'B'}"
    return dict(tipo=name, recamaras=rec, ancho=w, fondo=d, terraza=t, altura_libre=round(p["altura_nivel"] - .25, 3),
                util=[r3(X0), r3(Y0), r3(X1), r3(Y1)], habitaciones=rooms,
                muros=[[r3(v) for v in q] for q in walls], puertas=doors, muebles=items, holguras_m=clear)


def audit(plan):
    """Geometric checks of one furnished plan. An empty list means every check passed."""
    errors = []
    X0, Y0, X1, Y1 = plan["util"]
    rooms = {r["nombre"]: r for r in plan["habitaciones"]}
    rooms["Terraza"] = dict(x0=0, y0=-plan["terraza"], x1=plan["ancho"], y1=0)
    box = lambda i: (i["x"], i["y"], i["x"] + i["ancho"], i["y"] + i["largo"])
    hit = lambda a, b: min(a[2], b[2]) - max(a[0], b[0]) > 1e-6 and min(a[3], b[3]) - max(a[1], b[1]) > 1e-6
    for i, a in enumerate(plan["muebles"]):
        r, q = rooms[a["habitacion"]], box(a)
        if q[0] < r["x0"] - 1e-6 or q[1] < r["y0"] - 1e-6 or q[2] > r["x1"] + 1e-6 or q[3] > r["y1"] + 1e-6:
            errors.append(f"{a['nombre']} sale de {a['habitacion']}")
        for b in plan["muebles"][i + 1:]:
            stacked = a["z"] + a["alto"] <= b["z"] + 1e-6 or b["z"] + b["alto"] <= a["z"] + 1e-6
            part = {a["nombre"], b["nombre"]} in ({"Sofá", "Respaldo de sofá"}, {"Cama king", "Cabecera"},
                                                  {"Cama queen", "Cabecera"}, {"Regadera", "Cancel de vidrio"})
            if hit(q, box(b)) and not stacked and not part:
                errors.append(f"{a['nombre']} se encima con {b['nombre']} en {a['habitacion']}")
        for d in plan["puertas"]:
            if any(hit(q, z) for z in d["libre"]):
                errors.append(f"{a['nombre']} estorba la puerta de {d['habitacion']}")
        if any(hit(q, w) for w in plan["muros"]):
            errors.append(f"{a['nombre']} atraviesa un muro")
    least = dict(recamara=(9., 2.7), bano=(2.5, 1.5), abierta=(6., 2.2), servicio=(3., 1.4), estudio=(7., 2.4))
    for r in plan["habitaciones"]:
        area, short = least[r["tipo"]]
        if r["area_m2"] < area or min(r["x1"] - r["x0"], r["y1"] - r["y0"]) < short - 1e-6:
            errors.append(f"{r['nombre']} queda chica")
    solid = sum(r["area_m2"] for r in plan["habitaciones"]) + sum((q[2] - q[0]) * (q[3] - q[1]) for q in plan["muros"])
    solid += sum((d["x1"] - d["x0"]) * (d["y1"] - d["y0"]) for d in plan["puertas"] if d["habitacion"] != "Acceso")
    gap = abs(solid - (X1 - X0) * (Y1 - Y0))
    if gap > 1e-3:
        errors.append(f"Las áreas no cierran por {gap:.4f} m2")
    for name, value in plan["holguras_m"].items():
        if value < (.4 if name.startswith("mesa de centro") else .69):
            errors.append(f"Holgura corta en {name}: {value} m")
    return errors


PALETTE = dict(muro=(.93, .91, .87, 1), piso=(.80, .76, .70, 1), deck=(.45, .30, .18, 1), madera=(.42, .28, .17, 1),
               textil=(.80, .78, .73, 1), lino=(.96, .95, .93, 1), piedra=(.30, .30, .31, 1), metal=(.12, .12, .13, 1),
               ceramica=(.97, .97, .96, 1), vidrio=(.75, .88, .90, .25), vegetal=(.16, .35, .18, 1))
FACES = [((1, 0, 0), [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)]), ((-1, 0, 0), [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)]),
         ((0, 1, 0), [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)]), ((0, -1, 0), [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)]),
         ((0, 0, 1), [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]), ((0, 0, -1), [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)])]


def boxes(plan):
    """Every solid of the unit as (name, material, x, y, z, sx, sy, sz, extras) in plan metres, z up."""
    w, d, t, h = plan["ancho"], plan["fondo"], plan["terraza"], plan["altura_libre"]
    out = [("Piso", "piso", 0, 0, -.02, w, d, .02, None), ("Terraza", "deck", 0, -t, -.02, w, t, .02, None),
           ("Muro lateral", "muro", 0, 0, 0, SIDE, d, h, None), ("Muro lateral", "muro", w - SIDE, 0, 0, SIDE, d, h, None),
           ("Ventanal", "vidrio", SIDE, 0, 0, w - 2 * SIDE, GLASS, h, None)]
    entry = next(q for q in plan["puertas"] if q["habitacion"] == "Acceso")
    out += [("Muro de fondo", "muro", SIDE, d - BACK, 0, entry["x0"] - SIDE, BACK, h, None),
            ("Muro de fondo", "muro", entry["x1"], d - BACK, 0, w - SIDE - entry["x1"], BACK, h, None)]
    out += [("Muro", "muro", a, b, 0, c - a, e - b, h, None) for a, b, c, e in plan["muros"]]
    out += [(i["nombre"], i["material"], i["x"], i["y"], i["z"], i["ancho"], i["largo"], i["alto"],
             dict(habitacion=i["habitacion"], ancho_m=i["ancho"], largo_m=i["largo"], alto_m=i["alto"]))
            for i in plan["muebles"]]
    return out


def glb(plan):
    """glTF 2.0 binary in metres, Y up. One node per solid so a library object can replace it later."""
    pos = [v for _, quad in FACES for v in quad]
    nor = [n for n, _ in FACES for _ in range(4)]
    idx = [b + o for b in range(0, 24, 4) for o in (0, 1, 2, 0, 2, 3)]
    blob = b"".join(struct.pack("<3f", *v) for v in pos) + b"".join(struct.pack("<3f", *v) for v in nor)
    blob += struct.pack("<36H", *idx)
    used = sorted({b[1] for b in boxes(plan)})
    doc = dict(asset=dict(version="2.0", generator="Verdugo Digital 3D compose"), scene=0,
               buffers=[dict(byteLength=len(blob))],
               bufferViews=[dict(buffer=0, byteOffset=0, byteLength=288, target=34962),
                            dict(buffer=0, byteOffset=288, byteLength=288, target=34962),
                            dict(buffer=0, byteOffset=576, byteLength=72, target=34963)],
               accessors=[dict(bufferView=0, componentType=5126, count=24, type="VEC3", min=[0, 0, 0], max=[1, 1, 1]),
                          dict(bufferView=1, componentType=5126, count=24, type="VEC3"),
                          dict(bufferView=2, componentType=5123, count=36, type="SCALAR")],
               materials=[], meshes=[], nodes=[])
    for i, name in enumerate(used):
        r, g, b, a = PALETTE[name]
        mat = dict(name=name, pbrMetallicRoughness=dict(baseColorFactor=[r, g, b, a], metallicFactor=.6 if name == "metal" else 0,
                                                        roughnessFactor=.12 if name == "vidrio" else .7))
        if a < 1:
            mat.update(alphaMode="BLEND", doubleSided=True)
        doc["materials"].append(mat)
        doc["meshes"].append(dict(name=name, primitives=[dict(attributes=dict(POSITION=0, NORMAL=1), indices=2, material=i)]))
    for name, mat, x, y, z, sx, sy, sz, extra in boxes(plan):
        node = dict(name=name, mesh=used.index(mat), translation=[round(x, 4), round(z, 4), round(-(y + sy), 4)],
                    scale=[round(sx, 4), round(sz, 4), round(sy, 4)])
        if extra:
            node["extras"] = extra
        doc["nodes"].append(node)
    doc["nodes"].append(dict(name=f"Interior {plan['tipo']}", children=list(range(len(doc["nodes"]))),
                             extras=dict(unidades="m", conceptual=True)))
    doc["scenes"] = [dict(nodes=[len(doc["nodes"]) - 1])]
    head = json.dumps(doc, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    head += b" " * (-len(head) % 4)
    return (struct.pack("<4sIII4s", b"glTF", 2, 28 + len(head) + len(blob), len(head), b"JSON") + head
            + struct.pack("<I4s", len(blob), b"BIN\0") + blob)


def dxf(plan, path):
    import ezdxf
    from ezdxf import units
    from ezdxf.enums import TextEntityAlignment
    doc = ezdxf.new("R2010", setup=True)
    doc.units = units.M
    msp = doc.modelspace()
    for layer, color in (("MUROS", 7), ("MOBILIARIO", 8), ("VANOS", 3), ("TEXTO", 7), ("COTAS", 1), ("TERRAZA", 5)):
        doc.layers.add(layer, color=color)
    rect = lambda a, b, c, e, layer: msp.add_lwpolyline([(a, b), (c, b), (c, e), (a, e)], close=True,
                                                        dxfattribs=dict(layer=layer))
    w, d, t = plan["ancho"], plan["fondo"], plan["terraza"]
    for _, mat, x, y, _, sx, sy, _, extra in boxes(plan):
        if mat in ("muro", "vidrio") and not extra:
            rect(x, y, x + sx, y + sy, "MUROS")
    rect(0, -t, w, 0, "TERRAZA")
    for i in plan["muebles"]:
        rect(i["x"], i["y"], i["x"] + i["ancho"], i["y"] + i["largo"], "MOBILIARIO")
    for q in plan["puertas"]:
        rect(q["x0"], q["y0"], q["x1"], q["y1"], "VANOS")
    for r in plan["habitaciones"]:
        msp.add_text(f"{r['nombre']} {r['area_m2']:.1f} m2", height=.16,
                     dxfattribs=dict(layer="TEXTO")).set_placement(((r["x0"] + r["x1"]) / 2, (r["y0"] + r["y1"]) / 2),
                                                                   align=TextEntityAlignment.MIDDLE_CENTER)
    style = dict(dimtxt=.2, dimasz=.15, dimexe=.08, dimexo=.05, dimdec=2, dimlfac=1)
    msp.add_linear_dim(base=(0, d + .8), p1=(0, d), p2=(w, d), override=style, dxfattribs=dict(layer="COTAS")).render()
    msp.add_linear_dim(base=(-.8, 0), p1=(0, 0), p2=(0, d), angle=90, override=style, dxfattribs=dict(layer="COTAS")).render()
    msp.add_linear_dim(base=(-.8, -t), p1=(0, -t), p2=(0, 0), angle=90, override=style, dxfattribs=dict(layer="COTAS")).render()
    doc.saveas(path)


def drawing(plan, path):
    """Planta amueblada en PNG para revisar en el teléfono."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    w, d, t = plan["ancho"], plan["fondo"], plan["terraza"]
    fig, ax = plt.subplots(figsize=(6.4, 6.4 * (d + t + 2.4) / (w + 2.2)), dpi=170)
    ax.add_patch(Rectangle((0, -t), w, t, fc="#efe9df", ec="#8b8377", lw=.6))
    ax.add_patch(Rectangle((0, 0), w, d, fc="#fbfaf7", ec="none"))
    for _, mat, x, y, _, sx, sy, _, extra in boxes(plan):
        if mat == "muro" and not extra:
            ax.add_patch(Rectangle((x, y), sx, sy, fc="#1c1b19", ec="none"))
        elif mat == "vidrio" and not extra:
            ax.add_patch(Rectangle((x, y), sx, sy, fc="#9fc3c8", ec="none"))
    tone = dict(madera="#c9b49a", textil="#ded9cf", lino="#ffffff", piedra="#bdbcb8", metal="#8d8d8f",
                ceramica="#ffffff", vidrio="#9fc3c8", vegetal="#8fae8b")
    for i in sorted(plan["muebles"], key=lambda q: q["z"]):
        ax.add_patch(Rectangle((i["x"], i["y"]), i["ancho"], i["largo"], fc=tone[i["material"]], ec="#3a3833", lw=.45))
    for r in plan["habitaciones"]:
        cx, cy = (r["x0"] + r["x1"]) / 2, r["y1"] - .32
        ax.text(cx, cy, r["nombre"], ha="center", va="center", fontsize=6.4, color="#1c1b19",
                bbox=dict(fc="#fbfaf7", ec="none", pad=1.2, alpha=.86))
        ax.text(cx, cy - .3, f"{r['area_m2']:.1f} m²", ha="center", va="center", fontsize=5.4, color="#5d5a53",
                bbox=dict(fc="#fbfaf7", ec="none", pad=.8, alpha=.86))
    ax.text(w / 2, -t + .22, f"Terraza {w * t:.1f} m²", ha="center", va="center", fontsize=6, color="#5d5a53")
    for a, b, label, vertical in ((0, w, f"{w:.2f} m", False), (0, d, f"{d:.2f} m", True), (-t, 0, f"{t:.2f} m", True)):
        if vertical:
            ax.annotate("", (-.55, a), (-.55, b), arrowprops=dict(arrowstyle="|-|", lw=.6, color="#5d5a53", mutation_scale=3))
            ax.text(-.75, (a + b) / 2, label, rotation=90, ha="center", va="center", fontsize=5.6, color="#5d5a53")
        else:
            ax.annotate("", (a, d + .55), (b, d + .55), arrowprops=dict(arrowstyle="|-|", lw=.6, color="#5d5a53", mutation_scale=3))
            ax.text((a + b) / 2, d + .82, label, ha="center", va="center", fontsize=5.6, color="#5d5a53")
    ax.text(w / 2, -t - .55, "Vista al frente", ha="center", va="center", fontsize=5.6, color="#5d5a53")
    ax.set_xlim(-1.2, w + .5)
    ax.set_ylim(-t - .9, d + 1.2)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.savefig(path, bbox_inches="tight", pad_inches=.12, facecolor="white", metadata={"Software": None})
    plt.close(fig)


def overview(site, path):
    """Planta de conjunto en PNG."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Polygon
    front = site["terreno"]["frente"]
    deep = max(y for _, y in site["terreno"]["poligono"])
    fig, ax = plt.subplots(figsize=(7.2, 7.2 * (deep + 14) / (front + 6)), dpi=170)
    ax.add_patch(Rectangle((-3, -11), front + 6, 11, fc="#cfe1e4", ec="none"))
    ax.text(front / 2, -5.5, "Mar", ha="center", va="center", fontsize=8, color="#48686d")
    ax.add_patch(Polygon(site["terreno"]["poligono"], closed=True, fc="#f3eee4", ec="#3a3833", lw=.8))
    for q in site["alberca"]:
        ax.add_patch(Rectangle((q["x"][0], q["y"][0]), q["x"][1] - q["x"][0], q["y"][1] - q["y"][0], fc="#7fbcc4", ec="#3a3833", lw=.5))
    for key, label in (("amenidades", "Club de playa"), ("lobby", "Lobby")):
        q = site[key]
        ax.add_patch(Rectangle((q["x"][0], q["y"][0]), q["x"][1] - q["x"][0], q["y"][1] - q["y"][0], fc="#d9cdb8", ec="#3a3833", lw=.5))
        ax.text(sum(q["x"]) / 2, sum(q["y"]) / 2, label, ha="center", va="center", fontsize=5.6, color="#1c1b19")
    for u in site["condos"]:
        x0, x1 = u["x"]
        ax.add_patch(Rectangle((x0, u["terraza_desde"]), x1 - x0, u["y"][0] - u["terraza_desde"], fc="#e3d6c0", ec="#3a3833", lw=.4))
        ax.add_patch(Rectangle((x0, u["y"][0]), x1 - x0, u["y"][1] - u["y"][0], fc="#ffffff", ec="#1c1b19", lw=.7))
        ax.text((x0 + x1) / 2, sum(u["y"]) / 2, f"Módulo {u['n']}", ha="center", va="center", fontsize=5.2, color="#1c1b19")
    ax.annotate("", (0, deep + 2.2), (front, deep + 2.2), arrowprops=dict(arrowstyle="|-|", lw=.6, color="#5d5a53", mutation_scale=3))
    ax.text(front / 2, deep + 3.6, f"{front:.1f} m", ha="center", va="center", fontsize=6, color="#5d5a53")
    ax.annotate("", (front + 2.2, 0), (front + 2.2, deep), arrowprops=dict(arrowstyle="|-|", lw=.6, color="#5d5a53", mutation_scale=3))
    ax.text(front + 3.6, deep / 2, f"{deep:.1f} m", rotation=90, ha="center", va="center", fontsize=6, color="#5d5a53")
    ax.set_xlim(-3, front + 5)
    ax.set_ylim(-11, deep + 5)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.savefig(path, bbox_inches="tight", pad_inches=.1, facecolor="white", metadata={"Software": None})
    plt.close(fig)


def inventory(site, plan, p):
    out = io.StringIO()
    rows = csv.writer(out, lineterminator="\n")
    rows.writerow(["departamento", "modulo", "nivel", "tipo", "recamaras", "interior_bruto_m2", "interior_util_m2",
                   "terraza_m2", "estatus", "precio_mxn"])
    X0, Y0, X1, Y1 = plan["util"]
    for level in range(1, p["niveles"] + 1):
        for u in site["condos"]:
            rows.writerow([f"{level}{u['n']:02d}", u["n"], level, plan["tipo"], p["recamaras"],
                           f"{p['ancho'] * p['fondo']:.2f}", f"{(X1 - X0) * (Y1 - Y0):.2f}",
                           f"{p['ancho'] * p['terraza']:.2f}", "disponible", ""])
    return out.getvalue()


def compose(text, name="Conjunto"):
    """Everything derived from the request, in memory. Raises BriefError with a usable message."""
    from estate import Estate, report
    got, unknown = interpret(text)
    p, notes, missing = resolve(got)
    site = masterplan(p, name)
    checked = Estate.model_validate_json(json.dumps(site))
    review = report(checked)
    if review["advertencias"]:
        raise BriefError("El conjunto generado tiene traslapes. Ajusta las medidas del pedido.")
    plan = interior(p)
    errors = audit(plan)
    if errors:
        raise BriefError("La planta no cumple: " + "; ".join(errors[:3]))
    asked = sorted(set(got["entregas"]))
    program = dict(estado="propuesta", ejecutado=False, unidades="m", interpretado=p,
                   fragmentos_sin_interpretar=len(unknown), supuestos=notes,
                   reparto=dict(modulos=p["modulos"], niveles=p["niveles"], departamentos=p["departamentos"]),
                   medidas=dict(frente_m=site["terreno"]["frente"], fondo_m=site["terreno"]["poligono"][2][1],
                                terreno_m2=review["terreno_m2"], huella_m2=review["huella_union_m2"], altura_m=review["altura_m"]),
                   entregas=[dict(pedido=k, etapa=STAGES[k][0], origen=STAGES[k][1], nota=STAGES[k][2]) for k in asked],
                   faltan=missing,
                   limites=["Conjunto y plantas conceptuales. Requieren revisión profesional antes de usarse en obra o venta.",
                            "El mobiliario son volúmenes paramétricos con medidas reales, sin modelado fotorrealista.",
                            "La cadena lleva un registro de inventario por módulo. inventario.csv lleva uno por departamento.",
                            "Sin escaleras, elevadores, pasillos ni estacionamiento. El esquema de la cadena no los tiene.",
                            "El compositor no ejecuta la cadena. site.json queda validado contra el esquema y sin traslapes."],
                   comprobaciones=dict(esquema="estate.Estate", traslapes=0, planta=dict(errores=0, holguras_m=plan["holguras_m"],
                                       habitaciones=len(plan["habitaciones"]), muebles=len(plan["muebles"]))))
    return dict(site=site, plan=plan, program=program, unknown=unknown, inventory=inventory(site, plan, p))


def produce(text, folder, name):
    """Write the proposal. The folder must be new so an earlier version is never replaced."""
    result = compose(text, name)
    folder.mkdir(parents=True, exist_ok=False)
    plan, kind = result["plan"], result["plan"]["tipo"]
    dump = lambda obj: json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    (folder / "site.json").write_text(dump(result["site"]))
    (folder / "programa.json").write_text(dump(result["program"]))
    (folder / "inventario.csv").write_text(result["inventory"])
    (folder / f"interior-{kind}.json").write_text(dump(plan))
    (folder / f"interior-{kind}.glb").write_bytes(glb(plan))
    dxf(plan, folder / f"interior-{kind}.dxf")
    drawing(plan, folder / f"interior-{kind}.png")
    overview(result["site"], folder / "conjunto.png")
    files = {q.name: sha256(q.read_bytes()).hexdigest() for q in sorted(folder.iterdir())}
    manifest = dict(stage="compose", published=False, sha256=files,
                    versions={n: version(n) for n in ("pydantic", "shapely", "ezdxf", "matplotlib")},
                    result=dict(departamentos=result["program"]["reparto"]["departamentos"], tipo=kind,
                                sin_interpretar=len(result["unknown"])))
    (folder / "manifest.json").write_text(dump(manifest))
    return dict(carpeta=str(folder), departamentos=manifest["result"]["departamentos"],
                modulos=result["program"]["reparto"]["modulos"], niveles=result["program"]["reparto"]["niveles"],
                sin_interpretar=result["unknown"], faltan=result["program"]["faltan"],
                siguiente=f"n3d product --project {folder.name} --source out/_pedidos/{folder.name}/site.json --demo-terrain")
