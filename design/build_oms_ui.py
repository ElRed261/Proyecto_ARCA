"""Genera el guion de FigCraft con las 6 pantallas de OMS (desktop 1440x900).

Base de diseño: tokens extraídos del código fuente de ArtCraft
(crates/ui-egui/src/theme.rs, ui3 light) + acentos de módulo de OMS +
estructura del espejo sandbox (barra superior, riel, barra de estado).

Ciclo:
    python3 build_oms_ui.py
    figcraft-cli run /tmp/oms_full.json --out design/oms.figcraft
    figcraft-cli export --out /tmp/oms_shots design/oms.figcraft
"""

from __future__ import annotations

import json

W, H = 1440, 900
RAIL = 220
BAR = 44          # barra superior
PIE = 28          # barra de estado

# --- tokens ArtCraft (theme.rs, light) ---
FONDO = "#F5F5F5"           # canvas
BLANCO = "#FFFFFF"          # panel
TEXTO = "#1E1E1E"
MEDIO = "#6E6E6E"
TENUE = "#848484"
LINEA = "#E6E6E6"
LINEA_FUERTE = "#D9D9D9"
CAMPO = "#F5F5F5"           # campo gris-lleno, sin borde
BAR_TABS = "#E8E8E8"
OK = "#087D4F"
OK_SUAVE = "#E0FBF1"
MAL = "#F24822"
MAL_SUAVE = "#FDEBE7"
AVISO = "#A75B00"
AVISO_SUAVE = "#FFF3D6"

# --- acentos de módulo OMS ---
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

MODULOS = [
    ("Panel", ACENTO, ACENTO_SUAVE, "P"),
    ("Sinóptico", ACENTO, ACENTO_SUAVE, "S"),
    ("Auditoría", NARANJA, NARANJA_SUAVE, "A"),
    ("Resumen", VIOLETA, VIOLETA_SUAVE, "R"),
    ("Transformar", AMBAR, AMBAR_SUAVE, "T"),
    ("Configuración", TEAL, TEAL_SUAVE, "C"),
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


def boton(texto, x, y, color, primario=True):
    """Botón ArtCraft: texto centrado; primario con acento, secundario plano."""
    est = 8 * len(texto) + 32
    props = {"layout": "horizontal", "mainAlign": "center",
             "crossAlign": "center", "cornerRadius": 8,
             "sizingH": "fixed", "sizingV": "fixed"}
    if primario:
        props["fill"] = color
        tx = {"fontSize": 13, "fontWeight": 600, "fill": "#FFFFFF"}
    else:
        props["fill"] = BLANCO
        props["stroke"] = LINEA
        props["strokeWeight"] = 1
        tx = {"fontSize": 13, "fontWeight": 500, "fill": TEXTO}
    return {"type": "frame", "x": x, "y": y, "width": est, "height": 36,
            "name": f"botón {texto}", "props": props,
            "children": [{"type": "text", "text": texto, "props": tx}]}


def campo(texto, x, y, w, h=36, fill=CAMPO):
    """Campo ArtCraft: gris-lleno sin borde."""
    return [R(x, y, w, h, fill=fill, radius=6),
            T(texto, x + 12, y + 9, 13, 500, MEDIO)]


def toggle(x, y, on=True, color=TEAL):
    if on:
        return [R(x, y, 40, 22, fill=color, radius=11),
                CIR(x + 21, y + 3, 16, BLANCO)]
    return [R(x, y, 40, 22, fill=LINEA_FUERTE, radius=11),
            CIR(x + 3, y + 3, 16, BLANCO)]


def tarjeta(x, y, w, h, children=None, radius=10):
    return {"type": "frame", "x": x, "y": y, "width": w, "height": h,
            "name": "tarjeta",
            "props": {"fill": BLANCO, "stroke": LINEA, "strokeWeight": 1,
                      "cornerRadius": radius, "clip": True},
            "children": children or []}


def armazon(activo: int, titulo: str, sub: str, botones_, color) -> list:
    """Barra superior + riel + contenido + barra de estado (espejo sandbox)."""
    ch = [
        # barra superior: acento suave del módulo activo, OMS centrado
        R(0, 0, W, BAR, fill=MODULOS[activo][2]),
        T("OMS", W // 2 - 24, 14, 15, 800, TEXTO),
        # riel
        R(0, BAR, RAIL, H - BAR - PIE, fill=BLANCO, stroke=None),
        R(RAIL - 1, BAR, 1, H - BAR - PIE, fill=LINEA),
    ]
    # botón Contraer
    ch.append(R(14, BAR + 14, 192, 34, fill=BLANCO, stroke=LINEA, radius=8))
    ch.append(T("☰", 26, BAR + 22, 13, 500, MEDIO))
    ch.append(T("Contraer", 46, BAR + 22, 12, 500, MEDIO))

    y = BAR + 72
    for i, (nombre, col, suave, letra) in enumerate(MODULOS):
        if i == activo:
            ch.append(R(8, y - 8, 204, 40, fill=suave, radius=8))
            ch.append(R(8, y - 8, 3, 40, fill=col, radius=2))
        ch.append(T(letra, 24, y, 13, 800 if i == activo else 700,
                    col if i == activo else TENUE))
        ch.append(T(nombre, 52, y + 1, 13, 700 if i == activo else 500,
                    TEXTO if i == activo else MEDIO))
        y += 50

    # barra de estado
    ch.append(R(0, H - PIE, W, PIE, fill=BLANCO))
    ch.append(R(0, H - PIE, W, 1, fill=LINEA))
    ch.append(T(f"{MODULOS[activo][0]} · sesión auditor", 20, H - 21, 11, 400,
                TENUE))
    ch.append(T("admin@arca.rd", W - 130, H - 21, 11, 400, TENUE))

    # cabecera de contenido
    ch += [T(titulo, 252, BAR + 24, 20, 800, TEXTO),
           T(sub, 252, BAR + 54, 12, 400, MEDIO)]
    xb = W - 52
    for texto, primario in reversed(botones_):
        b = boton(texto, 0, BAR + 18, color, primario)
        b["x"] = xb - b["width"]
        xb -= b["width"] + 10
        ch.append(b)
    return ch


# ---------------------------------------------------------------- 01 Panel --
def panel():
    color = ACENTO
    ch = armazon(0, "Panel principal", "Resumen del estado del sistema",
                 [("Generar", False), ("Nueva observación", True)], color)

    kpis = [
        ("15", "Estaciones activas", "3 nuevas esta semana", OK, OK_SUAVE),
        ("2.554", "Observaciones del mes", "+12 % vs. mes anterior", OK, OK_SUAVE),
        ("98,2 %", "Completitud de datos", "-0,4 pts vs. mes anterior", MAL, MAL_SUAVE),
    ]
    x = 252
    for valor, rotulo, delta, dc, ds in kpis:
        ch.append(tarjeta(x, 124, 368, 124, [
            T(rotulo, 20, 16, 11, 500, MEDIO),
            T(valor, 20, 36, 32, 800, tnum=True),
            R(20, 82, 192, 26, fill=ds, radius=7),
            T(delta, 32, 87, 11, 600, dc),
        ]))
        x += 388

    ch.append(T("Módulos", 252, 268, 13, 700, MEDIO))
    desc = {
        "Panel": "Estado global y accesos rápidos",
        "Sinóptico": "Captura de observaciones por hora",
        "Auditoría": "Revisión y marcas de calidad",
        "Resumen": "Reportes mensuales, gráficas y exportación",
        "Transformar": "De planillas Excel a SYNOP",
        "Configuración": "Preferencias, rutas y usuarios",
    }
    for i, (nombre, col, suave, letra) in enumerate(MODULOS):
        cx = 252 + (i % 3) * 388
        cy = 296 + (i // 3) * 120
        ch.append(tarjeta(cx, cy, 368, 104, [
            R(20, 20, 40, 40, fill=suave, radius=10),
            T(letra, 33, 32, 16, 800, col),
            T(nombre, 76, 22, 14, 700),
            T(desc[nombre], 76, 46, 11, 400, MEDIO),
            T("›", 340, 40, 16, 400, TENUE),
        ]))

    ch.append(T("Actividad reciente", 252, 572, 13, 700, MEDIO))
    act = [
        ("Observación guardada", "Central · 06Z de ayer", "08:41", OK),
        ("Resumen generado", "78486 · Agosto 2025", "09:12", VIOLETA),
        ("Planillas convertidas", "Higüero · 27 días", "Ayer 18:40", AMBAR),
        ("Auditoría marcada", "Punta Cana · 3 grupos", "Ayer 16:02", NARANJA),
    ]
    caja = tarjeta(252, 600, 1144, 4 * 52 + 8)
    dentro, y = [], 4
    for titulo, detalle, hora, col in act:
        dentro += [CIR(20, y + 18, 8, col),
                   T(titulo, 40, y + 12, 13, 600),
                   T(detalle, 250, y + 13, 11, 400, MEDIO),
                   T(hora, 1050, y + 13, 11, 400, MEDIO, tnum=True)]
        if y < 4 * 52 - 44:
            dentro.append(R(20, y + 47, 1104, 1, fill=LINEA))
        y += 52
    caja["children"] = dentro
    ch.append(caja)
    return ch


# ------------------------------------------------------------ 02 Sinóptico --
def sinoptico():
    color = ACENTO
    ch = armazon(1, "Sinóptico", "78486 · Central — 27 de marzo de 2026",
                 [("Guardar", True)], color)

    ch.append(T("Hora", 252, 128, 11, 500, MEDIO))
    x = 252
    for h in ("00Z", "03Z", "06Z", "09Z", "12Z", "15Z", "18Z", "21Z"):
        activa = h == "12Z"
        ch.append(R(x, 146, 56, 34, fill=color if activa else BLANCO,
                    stroke=None if activa else LINEA, radius=8))
        ch.append(T(h, x, 154, 12, 700 if activa else 500,
                    "#FFFFFF" if activa else MEDIO, tnum=True))
        x += 64

    grupos = [
        ("Identificación", ["ii", "iRixhVV", "N CdDf2", "dd ff"]),
        ("Presión", ["PPPPTT", "pppp", "apppp"]),
        ("Temperatura", ["1snTTT", "2snTdTdTd", "3PjPjPj"]),
        ("Humedad", ["8EcChEw", "UddUfUf"]),
        ("Suelo y precipitación", ["6RRRtr", "7R24R24", "58/59P24"]),
        ("Nubes y viento", ["8NhCLCMCH", "9GGgg", "dd ff"]),
    ]
    caja = tarjeta(252, 208, 1144, 452)
    dentro, y = [], 20
    for nombre, celdas in grupos:
        dentro.append(R(20, y, 240, 48, fill=ACENTO_SUAVE, radius=8))
        dentro.append(T(nombre, 36, y + 16, 12, 700, ACENTO))
        x = 280
        for celda in celdas:
            dentro.append(R(x, y, 200, 48, fill=CAMPO, radius=6))
            dentro.append(T(celda, x + 14, y + 16, 13, 500, TEXTO, tnum=True))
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
            T(detalle, 20, 36, 11, 400, MEDIO),
            T("Abrir ›", 272, 24, 12, 600, color),
        ]))
    return ch


# ------------------------------------------------------------- 03 Auditoría --
def auditoria():
    color = NARANJA
    ch = armazon(2, "Auditoría", "Central — Septiembre 2026",
                 [("Exportar", False), ("Auditar día", True)], color)

    ch.append(T("Septiembre 2026", 252, 132, 15, 700))
    x = 1100
    for nombre, col in reversed([("con observación", OK), ("con marcas", MAL),
                                 ("sin datos", LINEA_FUERTE)]):
        ch.append(CIR(x, 138, 10, col))
        ch.append(T(nombre, x + 16, 134, 11, 400, MEDIO))
        x -= 132

    for d, dia in enumerate(("L", "M", "M", "J", "V", "S", "D")):
        ch.append(T(dia, 268 + d * 44, 170, 11, 500, MEDIO))
    calendario = tarjeta(252, 192, 322, 324)
    dentro, y = [], 16
    for semana in range(5):
        for d in range(7):
            n = semana * 7 + d
            if n >= 30:
                continue
            estado = "vacia" if n >= 26 else ("marcada" if n in (7, 11, 19)
                                              else "ok")
            fill = {"ok": OK_SUAVE, "marcada": MAL_SUAVE, "vacia": CAMPO}[estado]
            borde = {"ok": OK, "marcada": MAL, "vacia": LINEA}[estado]
            dentro.append(R(16 + d * 44, y, 34, 34, fill=fill, stroke=borde,
                            radius=8))
            dentro.append(T(str(n + 1), 16 + d * 44 + 12, y + 10, 12, 600,
                            tnum=True))
        y += 44
    calendario["children"] = dentro
    ch.append(calendario)

    ch.append(T("27 de septiembre — 12Z", 620, 198, 14, 700))
    hallazgos = [
        ("Presión estación", "1017,5 hPa", "coherente con el grupo 4PPPP", OK),
        ("Temperatura seca", "31,8 °C", "duplicada en 1snTTT", OK),
        ("Visibilidad", "9999", "sin tiempo presente asociado", MAL),
        ("Nubosidad media", "7/8", "menor a la del grupo N", MAL),
    ]
    for i, (campo_, valor, nota, col) in enumerate(hallazgos):
        y = 230 + i * 68
        ch.append(tarjeta(620, y, 776, 56, [
            CIR(20, 22, 10, col),
            T(campo_, 40, 10, 13, 600),
            T(nota, 40, 32, 11, 400, MEDIO),
            T(valor, 620, 20, 14, 700, tnum=True),
        ]))
    return ch


# ---------------------------------------------------------------- 04 Resumen --
def resumen():
    color = VIOLETA
    ch = armazon(3, "Resumen mensual", "Historial de reportes generados",
                 [("Cargar mes", True)], color)

    ch += [T("Historial", 252, 124, 13, 700, color),
           R(252, 146, 66, 2, fill=color),
           T("Tabla", 342, 124, 13, 500, TENUE),
           T("Gráficos", 396, 124, 13, 500, TENUE),
           R(220, 152, W - 220, 1, fill=LINEA)]

    ch += [T("Central", 252, 180, 13, 700, MEDIO),
           T("2 resúmenes", 1306, 182, 11, 400, MEDIO)]

    fila = [R(18, 20, 32, 32, fill=VIOLETA_SUAVE, radius=8),
            T("▤", 27, 27, 14, 400, color),
            T("Agosto 2025", 66, 24, 14, 600),
            T("Resumen mensual del período · 31 días", 66, 47, 11, 400, MEDIO),
            T("›", 1104, 24, 16, 400, TENUE),
            R(18, 72, 1108, 1, fill=LINEA),
            R(18, 88, 32, 32, fill=VIOLETA_SUAVE, radius=8),
            T("▤", 27, 95, 14, 400, color),
            T("Junio 2025", 66, 92, 14, 600),
            T("Resumen mensual del período · 30 días", 66, 115, 11, 400, MEDIO),
            T("›", 1104, 92, 16, 400, TENUE)]
    ch.append(tarjeta(252, 208, 1144, 148, children=fila))
    return ch


# ----------------------------------------------------------- 05 Transformar --
def transformar():
    color = AMBAR
    ch = armazon(4, "Transformar", "De planillas Excel a observaciones SYNOP",
                 [("Analizar", True)], color)

    ch.append(R(252, 124, 1144, 160, fill=AMBAR_SUAVE, radius=10))
    ch.append(R(388, 144, 872, 120, fill=BLANCO, stroke=AMBAR, radius=8))
    ch.append(T("Arrastrá acá la carpeta del mes", 660, 168, 15, 700))
    ch.append(T("Se detecta estación y período desde los archivos", 676, 196,
                11, 400, MEDIO))
    ch.append(T("Elegir carpeta", 744, 224, 13, 600, AMBAR))

    ch.append(T("Resultado del análisis", 252, 324, 13, 700, MEDIO))
    filas = [
        ("INDOMET_Estacion_Central_Jun-2025.xlsx", "Central · Junio 2025",
         "30 días · 17 series", OK),
        ("ONOM_Estacion_Central_ago-2025.xlsx", "Central · Agosto 2025",
         "31 días · 17 series", OK),
        ("INDOMET_sep-2026_3_estaciones.xlsx", "3 estaciones · Septiembre 2026",
         "87 días · 17 series", AVISO),
    ]
    caja = tarjeta(252, 352, 1144, 3 * 56 + 12)
    dentro, y = [], 6
    for archivo, detalle, resumen_, col in filas:
        dentro += [CIR(20, y + 22, 10, col),
                   T(archivo, 40, y + 8, 12, 600, tnum=True),
                   T(detalle, 40, y + 32, 11, 400, MEDIO),
                   T(resumen_, 960, y + 20, 11, 600, MEDIO, tnum=True)]
        dentro.append(R(20, y + 51, 1104, 1, fill=LINEA))
        y += 56
    caja["children"] = dentro
    ch.append(caja)

    ch.append(T("Registro", 252, 568, 13, 700, MEDIO))
    ch.append(tarjeta(252, 596, 1144, 180, [
        T("› leer carpeta: 3 libros, 118 hojas", 20, 16, 11, 400, MEDIO, tnum=True),
        T("› decodificar grupos: 1.884 filas", 20, 40, 11, 400, MEDIO, tnum=True),
        T("› validar períodos: carpeta manda sobre fecha interna", 20, 64, 11,
          400, OK, tnum=True),
        T("› escribir JSON: 3.215 documentos en /tmp/corpus_nuevo", 20, 88, 11,
          400, MEDIO, tnum=True),
        T("› listo: 12 s", 20, 112, 11, 600, AMBAR, tnum=True),
    ]))
    return ch


# --------------------------------------------------------- 06 Configuración --
def configuracion():
    color = TEAL
    ch = armazon(5, "Configuración", "Preferencias del sistema y rutas de datos",
                 [("Guardar", True)], color)

    secciones = [
        ("General", [
            ("Idioma", "Español (Latinoamérica)", "combo"),
            ("Tema", "Claro · oscuro según el sistema", "combo"),
        ]),
        ("Datos", [
            ("Carpeta de observaciones", "~/Documentos/OMS/synop", "campo"),
            ("Carpeta de planillas", "~/Documentos/OMS/RAW", "campo"),
            ("Sobrescribir al reconvertir", "Reemplaza los JSON existentes", True),
            ("Mantener respaldo", "Copia de seguridad antes de escribir", True),
        ]),
        ("Usuarios", [
            ("Sesión activa", "admin@arca.rd — auditor", "solo"),
        ]),
    ]
    y = 128
    for titulo, filas_cfg in secciones:
        ch.append(T(titulo, 252, y, 13, 700, MEDIO))
        y += 28
        dentro, yy = [], 0
        for item in filas_cfg:
            rotulo, detalle, estado = item
            dentro += [T(rotulo, 20, yy + 14, 13, 600),
                       T(detalle, 20, yy + 38, 11, 400, MEDIO)]
            if estado == "campo":
                dentro += campo(detalle, 700, yy + 12, 420)
            elif estado == "combo":
                dentro += campo(detalle, 700, yy + 12, 240)
                dentro.append(T("▾", 700 + 208, yy + 20, 12, 500, MEDIO))
            elif estado == "solo":
                pass
            else:
                dentro += toggle(1064, yy + 17, on=estado, color=color)
            if yy < (len(filas_cfg) - 1) * 64:
                dentro.append(R(20, yy + 62, 1104, 1, fill=LINEA))
            yy += 64
        ch.append(tarjeta(252, y, 1144, len(filas_cfg) * 64 + 8,
                          children=dentro))
        y += len(filas_cfg) * 64 + 36
    return ch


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
