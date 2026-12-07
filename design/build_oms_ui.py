"""Genera el guion de FigCraft con las 6 pantallas de OMS (desktop 1440x900).

Salida: /tmp/oms_full.json (JSON lines). Ejecutar con:
    figcraft-cli run /tmp/oms_full.json --out design/oms.figcraft
"""

from __future__ import annotations

import json

W, H = 1440, 900
RAIL = 220

# Tokens del sistema (linea grafica OMS)
FONDO = "#F6F9FC"
BLANCO = "#FFFFFF"
TEXTO = "#0D1B2A"
MEDIO = "#4A5B70"
TENUE = "#7B8A9D"
LINEA = "#E3EAF2"

ACENTO = "#034885"          # Panel / Sinóptico
ACENTO_SUAVE = "#E8F0F7"
NARANJA = "#EA580C"         # Auditoría
NARANJA_SUAVE = "#FEF0E6"
VIOLETA = "#7C3AED"         # Resumen
VIOLETA_SUAVE = "#F3E8FF"
AMBAR = "#D97706"           # Transformar
AMBAR_SUAVE = "#FEF3C7"
TEAL = "#0F766E"            # Configuración
TEAL_SUAVE = "#CCFBF1"
OK = "#16A34A"
OK_SUAVE = "#ECFDF5"
MAL = "#DC2626"
MAL_SUAVE = "#FEF2F2"

MODULOS = [
    ("Panel", ACENTO, "P"),
    ("Sinóptico", ACENTO, "S"),
    ("Auditoría", NARANJA, "A"),
    ("Resumen", VIOLETA, "R"),
    ("Transformar", AMBAR, "T"),
    ("Configuración", TEAL, "C"),
]


def T(t, x, y, size=13, w=400, color=TEXTO, tnum=False, align=None):
    props = {"fontSize": size, "fontWeight": w, "fill": color}
    if tnum:
        props["features"] = {"tnum": True}
    if align:
        props["textAlign"] = align
    return {"type": "text", "text": t, "x": x, "y": y, "props": props}


def R(x, y, w, h, fill=None, radius=0, stroke=None, sw=1):
    props = {}
    if fill:
        props["fill"] = fill
    if radius:
        props["cornerRadius"] = radius
    if stroke:
        props["stroke"] = stroke
        props["strokeWeight"] = sw
    return {"type": "rectangle", "x": x, "y": y, "width": w, "height": h,
            "props": props}


def CIR(x, y, d, fill):
    return {"type": "ellipse", "x": x, "y": y, "width": d, "height": d,
            "props": {"fill": fill}}


def LETRA(g, x, y, d, fill, size=13, color="#FFFFFF"):
    """Cuadrado de módulo con la inicial."""
    return [
        R(x, y, d, d, fill=fill, radius=8),
        T(g, x, y + (d - size) / 2 - 1, size, 700, color),
    ]


def toggle(x, y, on=True, color=TEAL):
    if on:
        return [R(x, y, 40, 22, fill=color, radius=11),
                CIR(x + 21, y + 3, 16, BLANCO)]
    return [R(x, y, 40, 22, fill="#CBD5E1", radius=11),
            CIR(x + 3, y + 3, 16, BLANCO)]


def boton(texto, x, y, color, primario=True):
    """Botón con texto centrado mediante auto layout."""
    est = 8 * len(texto) + 32
    props = {"layout": "horizontal", "mainAlign": "center", "crossAlign": "center",
             "cornerRadius": 8, "sizingH": "fixed", "sizingV": "fixed"}
    if primario:
        props["fill"] = color
        texto_props = {"fontSize": 13, "fontWeight": 700, "fill": "#FFFFFF"}
    else:
        props["fill"] = BLANCO; props["stroke"] = LINEA; props["strokeWeight"] = 1
        texto_props = {"fontSize": 13, "fontWeight": 600, "fill": MEDIO}
    return {"type": "frame", "x": x, "y": y, "width": est, "height": 42,
            "name": f"botón {texto}", "props": props,
            "children": [{"type": "text", "text": texto, "props": texto_props}]}


def riel(activo: int, x0: int) -> list:
    """Riel lateral con el módulo activo (0-5)."""
    ch = [R(0, 0, RAIL, H, fill=BLANCO, stroke=LINEA),
          T("OMS", 24, 28, 20, 800, ACENTO)]
    y = 96
    for i, (nombre, color, letra) in enumerate(MODULOS):
        if i == activo:
            ch.append(R(8, y - 8, 204, 40, fill=SUAVES[i], radius=8))
            ch.append(R(8, y - 8, 3, 40, fill=color, radius=2))
        ch.extend(
            [c for c in LETRA(letra, 20, y, 24, color, size=12)]
            if i == activo else LETRA(letra, 20, y, 24, color, size=12))
        ch.append(T(nombre, 56, y + 3, 13, 800 if i == activo else 500,
                    color if i == activo else MEDIO))
        y += 52
    ch.append(T("admin@arca.rd", 24, H - 36, 11, 400, TENUE))
    return ch


SUAVES = [ACENTO_SUAVE, ACENTO_SUAVE, NARANJA_SUAVE, VIOLETA_SUAVE,
          AMBAR_SUAVE, TEAL_SUAVE]


def cabecera(titulo, sub, botones, color):
    """Título + subtítulo + acciones a la derecha. botones: [(texto, primario)]"""
    ch = [T(titulo, 252, 28, 20, 800, TEXTO),
          T(sub, 252, 58, 12, 400, TENUE)]
    xb = W - 52
    for texto, primario in reversed(botones):
        b = boton(texto, 0, 24, color, primario)
        ancho = b["width"]
        b["x"] = xb - ancho
        xb -= ancho + 10
        ch.append(b)
    return ch


def tarjeta(x, y, w, h, children=None, radius=12):
    return {"type": "frame", "x": x, "y": y, "width": w, "height": h,
            "name": "tarjeta",
            "props": {"fill": BLANCO, "stroke": LINEA, "strokeWeight": 1,
                      "cornerRadius": radius, "clip": True},
            "children": children or []}


# ---------------------------------------------------------------- 01 Panel --
def panel():
    ch = riel(0, 0)
    ch += cabecera("Panel principal", "Resumen del estado del sistema",
                   [("Generar", False), ("Nueva observación", True)], ACENTO)

    kpis = [
        ("15", "Estaciones activas", "3 nuevas esta semana", OK, OK_SUAVE),
        ("2.554", "Observaciones del mes", "+12 % vs. mes anterior", OK, OK_SUAVE),
        ("98,2 %", "Completitud de datos", "-0,4 pts vs. mes anterior", MAL, MAL_SUAVE),
    ]
    x = 252
    for valor, rotulo, delta, dc, ds in kpis:
        ch.append(tarjeta(x, 100, 368, 128, [
            T(rotulo, 20, 18, 11, 600, TENUE),
            T(valor, 20, 40, 32, 800, tnum=True),
            R(20, 86, 190, 26, fill=ds, radius=7),
            T(delta, 32, 91, 11, 600, dc),
        ]))
        x += 388

    ch.append(T("Módulos", 252, 264, 13, 700, MEDIO))
    desc = {
        "Panel": "Estado global y accesos rápidos",
        "Sinóptico": "Captura de observaciones por hora",
        "Auditoría": "Revisión y marcas de calidad",
        "Resumen": "Reportes mensuales, gráficas y exportación",
        "Transformar": "De planillas Excel a SYNOP",
        "Configuración": "Preferencias, rutas y usuarios",
    }
    for i, (nombre, color, letra) in enumerate(MODULOS):
        cx = 252 + (i % 3) * 388
        cy = 292 + (i // 3) * 124
        ch.append(tarjeta(cx, cy, 368, 108, [
            *LETRA(letra, 20, 20, 40, color, size=16),
            T(nombre, 76, 24, 14, 700),
            T(desc[nombre], 76, 48, 11, 400, TENUE),
            T("›", 340, 42, 16, 400, TENUE),
        ]))

    ch.append(T("Actividad reciente", 252, 576, 13, 700, MEDIO))
    act = [
        ("Observación guardada", "Central · 06Z de ayer", "08:41", OK),
        ("Resumen generado", "78486 · Agosto 2025", "09:12", VIOLETA),
        ("Planillas convertidas", "Higüero · 27 días", "Ayer 18:40", AMBAR),
        ("Auditoría marcada", "Punta Cana · 3 grupos", "Ayer 16:02", NARANJA),
    ]
    caja = tarjeta(252, 604, 1144, 4 * 52 + 8)
    dentro, y = [], 4
    for titulo, detalle, hora, color in act:
        dentro += [CIR(20, y + 18, 8, color),
                   T(titulo, 40, y + 12, 13, 600),
                   T(detalle, 250, y + 13, 11, 400, TENUE),
                   T(hora, 1050, y + 13, 11, 400, TENUE, tnum=True)]
        if y < 4 * 52 - 44:
            dentro.append(R(20, y + 47, 1104, 1, fill=LINEA))
        y += 52
    caja["children"] = dentro
    ch.append(caja)
    return ch


# ------------------------------------------------------------ 02 Sinóptico --
def sinoptico():
    ch = riel(1, 0)
    ch += cabecera("Sinóptico", "78486 · Central — 27 de marzo de 2026",
                   [("Guardar", True)], ACENTO)

    # horas del turno
    ch.append(T("Hora", 252, 104, 11, 600, TENUE))
    horas = ["00Z", "03Z", "06Z", "09Z", "12Z", "15Z", "18Z", "21Z"]
    x = 252
    for h in horas:
        activa = h == "12Z"
        ch.append(R(x, 124, 56, 34, fill=ACENTO if activa else BLANCO,
                    stroke=None if activa else LINEA, radius=8))
        ch.append(T(h, x, 132, 12, 700 if activa else 500,
                    "#FFFFFF" if activa else MEDIO, tnum=True))
        x += 64

    # grilla de grupos SYNOP (orden del formulario)
    grupos = [
        ("Identificación", ["ii", "iRixhVV", "N CdDf2", "dd ff"]),
        ("Presión", ["PPPPTT", "pppp", "apppp"]),
        ("Temperatura", ["1snTTT", "2snTdTdTd", "3PjPjPj"]),
        ("Humedad", ["8EcChEw", "UddUfUf"]),
        ("Suelo y precipitación", ["6RRRtr", "7R24R24", "58/59P24"]),
        ("Nubes y viento", ["8NhCLCMCH", "9GGgg", "dd ff"]),
    ]
    caja = tarjeta(252, 184, 1144, 460)
    dentro, y = [], 20
    for nombre, celdas in grupos:
        dentro.append(R(20, y, 240, 48, fill=ACENTO_SUAVE, radius=8))
        dentro.append(T(nombre, 36, y + 16, 12, 700, ACENTO))
        x = 280
        for celda in celdas:
            dentro.append(R(x, y, 200, 48, fill=BLANCO, stroke=LINEA, radius=8))
            dentro.append(T(celda, x + 14, y + 16, 13, 500, MEDIO, tnum=True))
            x += 216
        y += 72
    caja["children"] = dentro
    ch.append(caja)

    ch.append(T("Instrumentales (CLI)", 252, 684, 13, 700, MEDIO))
    for i, (num, detalle) in enumerate(
            [("CLI 3074", "24 horas · viento y visibilidad"),
             ("CLI 4074", "24 horas · nubosidad y tiempo presente"),
             ("CLI 5074", "8 horas · fenómenos")]):
        x = 252 + i * 388
        ch.append(tarjeta(x, 712, 368, 64, [
            T(num, 20, 12, 13, 700),
            T(detalle, 20, 36, 11, 400, TENUE),
            T("Abrir ›", 268, 24, 12, 600, ACENTO),
        ]))
    return ch


# ------------------------------------------------------------- 03 Auditoría --
def auditoria():
    ch = riel(2, 0)
    ch += cabecera("Auditoría", "Central — Septiembre 2026",
                   [("Exportar", False), ("Auditar día", True)], NARANJA)

    # calendario del mes
    ch.append(T("Septiembre 2026", 252, 110, 15, 700))
    leyenda = [("con observación", OK), ("con marcas", MAL), ("sin datos", "#CBD5E1")]
    x = 1100
    for nombre, color in reversed(leyenda):
        ch.append(CIR(x, 116, 10, color))
        ch.append(T(nombre, x + 16, 112, 11, 400, TENUE))
        x -= 130

    for d, dia in enumerate(("L", "M", "M", "J", "V", "S", "D")):
        ch.append(T(dia, 252 + d * 46 + 16, 148, 11, 600, TENUE))
    estados = [("ok", 21), ("marcada", 5), ("vacia", 4)]
    calendario = tarjeta(252, 172, 322, 330)
    dentro, y = [], 16
    for semana in range(5):
        for d in range(7):
            n = semana * 7 + d
            if n >= 30:
                continue
            estado = "vacia" if n >= 26 else ("marcada" if n in (7, 11, 19) else "ok")
            color = {"ok": OK_SUAVE, "marcada": MAL_SUAVE,
                     "vacia": "#EEF2F6"}[estado]
            borde = {"ok": OK, "marcada": MAL, "vacia": LINEA}[estado]
            dentro.append(R(16 + d * 44, y, 34, 34, fill=color, stroke=borde,
                            radius=8))
            dentro.append(T(str(n + 1), 16 + d * 44, y + 9, 12, 600, tnum=True,
                            color=TEXTO))
        y += 44
    calendario["children"] = dentro
    ch.append(calendario)

    # hallazgos del día
    ch.append(T("27 de septiembre — 12Z", 620, 176, 14, 700))
    hallazgos = [
        ("Presión estación", "1017,5 hPa", "coherente con el grupo 4PPPP", OK),
        ("Temperatura seca", "31,8 °C", "duplicada en 1snTTT", OK),
        ("Visibilidad", "9999", "sin tiempo presente asociado", MAL),
        ("Nubosidad media", "7/8", "menor a la del grupo N", MAL),
    ]
    for i, (campo, valor, nota, color) in enumerate(hallazgos):
        y = 208 + i * 68
        ch.append(tarjeta(620, y, 776, 56, [
            CIR(20, 20, 10, color),
            T(campo, 40, 8, 13, 600),
            T(nota, 40, 30, 11, 400, TENUE),
            T(valor, 620, 18, 14, 700, tnum=True),
        ]))
    return ch


# ---------------------------------------------------------------- 04 Resumen --
def resumen():
    ch = riel(3, 0)
    ch += cabecera("Resumen mensual", "Historial de reportes generados",
                   [("Cargar mes", True)], VIOLETA)

    ch += [T("Historial", 252, 104, 13, 800, VIOLETA),
           R(252, 126, 66, 2, fill=VIOLETA),
           T("Tabla", 342, 104, 13, 600, TENUE),
           T("Gráficos", 394, 104, 13, 600, TENUE),
           R(220, 132, 1220, 1, fill=LINEA)]

    ch += [T("Central", 252, 160, 13, 700, MEDIO),
           T("2 resúmenes", 1306, 162, 11, 400, TENUE)]

    fila1 = [R(18, 20, 32, 32, fill=VIOLETA_SUAVE, radius=8),
             T("▤", 26, 26, 14, 400, VIOLETA),
             T("Agosto 2025", 66, 24, 14, 600),
             T("Resumen mensual del período · 31 días", 66, 47, 11, 400, TENUE),
             T("›", 1108, 24, 16, 400, TENUE),
             R(18, 72, 1108, 1, fill=LINEA),
             R(18, 88, 32, 32, fill=VIOLETA_SUAVE, radius=8),
             T("▤", 26, 94, 14, 400, VIOLETA),
             T("Junio 2025", 66, 92, 14, 600),
             T("Resumen mensual del período · 30 días", 66, 115, 11, 400, TENUE),
             T("›", 1108, 92, 16, 400, TENUE)]
    ch.append(tarjeta(252, 188, 1144, 148, children=fila1))
    ch.append(T("2 resúmenes en 1 estación", 252, 856, 11, 400, TENUE))
    return ch


# ----------------------------------------------------------- 05 Transformar --
def transformar():
    ch = riel(4, 0)
    ch += cabecera("Transformar", "De planillas Excel a observaciones SYNOP",
                   [("Analizar", True)], AMBAR)

    zona = tarjeta(252, 104, 1144, 168, [
        R(0, 0, 1144, 168, fill=AMBAR_SUAVE, radius=12),
        R(236, 20, 672, 128, fill=BLANCO, stroke=AMBAR, radius=10),
        T("Arrastrá acá la carpeta del mes", 412, 52, 15, 700),
        T("Se detecta estación y período desde los archivos", 424, 80, 11,
          400, TENUE),
        T("Elegir carpeta", 492, 108, 13, 700, AMBAR),
    ])
    ch.append(zona)

    ch.append(T("Resultado del análisis", 252, 312, 13, 700, MEDIO))
    filas = [
        ("INDOMET_Estacion_Central_Jun-2025.xlsx", "Central · Junio 2025",
         "30 días · 17 series", OK),
        ("ONOM_Estacion_Central_ago-2025.xlsx", "Central · Agosto 2025",
         "31 días · 17 series", OK),
        ("INDOMET_sep-2026_3_estaciones.xlsx", "3 estaciones · Septiembre 2026",
         "87 días · 17 series", AMBAR),
    ]
    caja = tarjeta(252, 340, 1144, 3 * 56 + 12)
    dentro, y = [], 6
    for archivo, detalle, resumen, color in filas:
        dentro += [CIR(20, y + 22, 10, color),
                   T(archivo, 40, y + 8, 12, 600, tnum=True),
                   T(detalle, 40, y + 32, 11, 400, TENUE),
                   T(resumen, 960, y + 20, 11, 600, MEDIO, tnum=True)]
        dentro.append(R(20, y + 51, 1104, 1, fill=LINEA))
        y += 56
    caja["children"] = dentro
    ch.append(caja)

    ch.append(T("Registro", 252, 556, 13, 700, MEDIO))
    ch.append(tarjeta(252, 584, 1144, 200, [
        T("› leer carpeta: 3 libros, 118 hojas", 20, 16, 11, 400, TENUE, tnum=True),
        T("› decodificar grupos: 1.884 filas", 20, 40, 11, 400, TENUE, tnum=True),
        T("› validar períodos: carpeta manda sobre fecha interna", 20, 64, 11,
          400, OK, tnum=True),
        T("› escribir JSON: 3.215 documentos en /tmp/corpus_nuevo", 20, 88, 11,
          400, TENUE, tnum=True),
        T("› listo: 12 s", 20, 112, 11, 600, AMBAR, tnum=True),
    ]))
    return ch


# --------------------------------------------------------- 06 Configuración --
def configuracion():
    ch = riel(5, 0)
    ch += cabecera("Configuración", "Preferencias del sistema y rutas de datos",
                   [("Guardar", True)], TEAL)

    secciones = [
        ("General", [
            ("Idioma", "Español (Latinoamérica)", None),
            ("Tema", "Claro · oscuro según el sistema", None),
        ]),
        ("Datos", [
            ("Carpeta de observaciones", "~/Documentos/OMS/synop", "sin estado"),
            ("Carpeta de planillas", "~/Documentos/OMS/RAW", "sin estado"),
            ("Sobrescribir al reconvertir", "Reemplaza los JSON existentes",
             True),
            ("Mantener respaldo", "Copia de seguridad antes de escribir", True),
        ]),
        ("Usuarios", [
            ("Sesión activa", "admin@arca.rd — auditor", None),
        ]),
    ]
    y = 104
    for titulo, filas_cfg in secciones:
        ch.append(T(titulo, 252, y, 13, 700, MEDIO))
        y += 28
        dentro, yy = [], 0
        for item in filas_cfg:
            rotulo, detalle, estado = item
            dentro += [T(rotulo, 20, yy + 14, 13, 600),
                       T(detalle, 20, yy + 38, 11, 400, TENUE)]
            if estado == "sin estado":
                dentro.append(T("Editar", 1064, yy + 20, 12, 600, TEAL))
            elif estado is not None:
                dentro += toggle(1044, yy + 17, on=estado, color=TEAL)
            if yy < (len(filas_cfg) - 1) * 64:
                dentro.append(R(20, yy + 62, 1104, 1, fill=LINEA))
            yy += 64
        ch.append(tarjeta(252, y, 1144, len(filas_cfg) * 64 + 8,
                          children=dentro))
        y += len(filas_cfg) * 64 + 36
    return ch


# ------------------------------------------------------------------- ensamblar --
def main():
    comandos = []
    pantalla = [("01 Panel", panel), ("02 Sinóptico", sinoptico),
                ("03 Auditoría", auditoria), ("04 Resumen", resumen),
                ("05 Transformar", transformar), ("06 Configuración", configuracion)]
    for i, (nombre, builder) in enumerate(pantalla):
        frame = {"type": "frame", "x": 100 + i * (W + 120), "y": 100,
                 "width": W, "height": H, "name": nombre,
                 "props": {"fill": FONDO, "clip": True},
                 "children": builder()}
        comandos.append({"command": "node.create", "params": frame})
    with open("/tmp/oms_full.json", "w", encoding="utf-8") as f:
        for c in comandos:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print("guion:", len(comandos), "frames")


if __name__ == "__main__":
    main()
