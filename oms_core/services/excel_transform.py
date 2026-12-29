"""Excel → JSON con el esquema v3 congelado.

Contrato: `docs/ESQUEMA_OBSERVACION.md` (ESQUEMA-NUEVO-v3).

Árbol de identificación (ronda del dueño):
  N0  ha de ser un Excel legible (.xlsm/.xlsx/.xls/.xltm);
  N1  ha de tener hojas Z — sin Z no se procesa (solo CLI o no-observación);
  N2  las hojas CLI se toman si existen (el nombre exacto gana sobre el
      sufijado); sin CLI los tres bloques salen vacíos pero completos;
  N3  el layout de cada hoja CLI se detecta por SU CABECERA (nunca por el
      nombre del archivo ni por la estación);
  N4  las hojas Z se leen por ETIQUETA (rótulo arriba, valor abajo).
"""

from __future__ import annotations

import datetime as _dt
import sqlite3
import datetime
import re
import unicodedata
from pathlib import Path
from typing import Any

from python_calamine import CalamineWorkbook

SCHEMA_VERSION = "ESQUEMA-NUEVO-v3"

HORAS_SINOP = ("06Z", "09Z", "12Z", "15Z", "18Z", "21Z", "00Z", "03Z")
HORAS_24 = tuple(str(h) for h in range(1, 25))
PROFUNDIDADES = ("5", "10", "15", "20", "25", "50", "100")
FENOMENOS = ("granizo", "ventarron", "neblina", "trueno", "relampago",
             "rocio", "polvo", "calima", "niebla", "tornado")
DATOS_SINOP = ("ts", "th", "pres_est", "p3", "p24", "Tmax", "Tmin",
               "Tmax_24h", "Tmin_24h", "LL", "LL_24h")
GRUPOS_BASE = ("YYGGiw", "IrIXHVV", "Nddff", "7wwW1W2", "8NhCLCMCH",
               "0CSDLDMDH", "1snTxTxTx", "2snTnTnTn", "3Ejjj", "5EEEjE",
               "5nFnFnFn", "56DLDMDH", "6RRRtr", "7R24R24R24R24",
               "555", "29UUU",
               # AAXX de la fila 9: temperatura seca y punto de rocío. Antes se
               # mapeaban a los grupos de extremos diarios (Tx/Tn) y colisionaban
               # con ellos, así que se perdían los dos.
               "1snTTT", "2snTdTdTd",
               # 58/59: precipitación de 24 h. Sin este grupo la lluvia del día
               # no existe para el Resumen.
               "58/59P24P24P24")

Z_RE = re.compile(r"^\d{4}Z$")
CLI_RE = re.compile(r"^(3074|4074|5074)")
VACIOS = {"", "9", "9 ", " 9", "0", "0.0", "333", "555", "/", ".", "//./", "-"}

SYNOP_LABELS = {
    "yyggiw": "YYGGiw", "irixhvv": "IrIXHVV", "nddff": "Nddff",
    "7www1w2": "7wwW1W2", "8nhclcmch": "8NhCLCMCH", "0csdldmdh": "0CSDLDMDH",
    "1snttt": "1snTTT", "1sntxtxtx": "1snTxTxTx",
    "2sntdtdtd": "2snTdTdTd", "2sntdtdt": "2snTdTdTd", "2sntdtd": "2snTdTdTd",
    "2sntntntn": "2snTnTnTn",
    # El rótulo conserva la barra al normalizar: "58/59 P24P24P24".
    "58/59p24p24p24": "58/59P24P24P24", "58/59p24p24p2": "58/59P24P24P24",
    "58/59p24p24": "58/59P24P24P24", "58/59p24": "58/59P24P24P24",
    "5859p24p24p24": "58/59P24P24P24", "5859p24p24p2": "58/59P24P24P24",
    "5859p24p24": "58/59P24P24P24", "5859p24": "58/59P24P24P24",
    "3ejjj": "3Ejjj", "5eeejee": "5EEEjE", "5eeeje": "5EEEjE",
    "5nfnfnfn": "5nFnFnFn", "56dldmdh": "56DLDMDH",
    "6rrrtr": "6RRRtr", "7r24r24r24r": "7R24R24R24R24",
    "7r24r24r24r24": "7R24R24R24R24", "555": "555", "29uuu": "29UUU",
}
DATOS_LABELS = {
    "ts": "ts", "th": "th", "presest": "pres_est", "presestacion": "pres_est",
    "p3": "p3", "p24": "p24", "tmax": "Tmax", "tmin": "Tmin",
    "tmax24h": "Tmax_24h", "tmax24": "Tmax_24h",
    "tmin24h": "Tmin_24h", "tmin24": "Tmin_24h",
    "ll": "LL", "ll24h": "LL_24h", "ll24": "LL_24h",
}


def _norm(texto: Any) -> str:
    # Sin acentos: la planilla escribe «T Máx.» y la tabla de rótulos usa
    # «tmax»; con el acento pegado el rótulo nunca coincidía.
    sin_acentos = "".join(
        c for c in unicodedata.normalize("NFKD", str(texto or ""))
        if not unicodedata.combining(c)
    )
    return re.sub(r"[\s.°º:_()]+", "", sin_acentos).lower()


def _texto(valor: Any) -> str:
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return str(int(valor)) if float(valor).is_integer() else str(valor)
    texto = str(valor if valor is not None else "").strip()
    if texto.endswith(".0") and texto[:-2].isdigit():
        texto = texto[:-2]
    return texto


def _normalizar_presion(valor: Any) -> str:
    """Presión de estación en hPa completos.

    El grupo `4PPPP` trae sólo las cuatro cifras finales: `0175` es 1017,5, no
    17,5. Por convención, un valor por debajo de 500 hPa es una presión
    truncada y se le repone el millar.
    """
    try:
        numero = float(str(valor).replace(",", ".").strip())
    except (TypeError, ValueError):
        return str(valor)
    if 0 < numero < 500:
        numero += 1000.0
    return f"{numero:g}"


def _vacio(valor: Any) -> str:
    return "" if _texto(valor) in VACIOS else _texto(valor)


def _numero_de_lluvia(valor: Any) -> str:
    """Lluvia sin la unidad pegada; un código como «INAP» se conserva.

    La planilla escribe «0.5 mm», «2.8mm», «0,0» o «0.0M.M.». Se toma el número
    y se descarta la unidad; si la casilla trae un código (INAP = inapreciable)
    no es un número y se deja tal cual para no perder el dato.
    """
    texto = _texto(valor)
    m = _NUMERO_CON_UNIDAD.match(texto)
    if not m:
        return _vacio(texto)
    return _vacio(m.group(1).replace(",", "."))


# ==========================================================================
# ESQUEMA V3 — el documento completo siempre
# ==========================================================================


def documento_vacio(estacion: str = "", fecha: str = "") -> dict[str, Any]:
    fen = dict(tiempo_presente="", **{k: False for k in FENOMENOS})
    return {
        "schema_version": SCHEMA_VERSION,
        "meta": {"estacion": estacion, "fecha": fecha, "actualizado": ""},
        "synop": {
            h: {"observador": "",
                "datos": {k: "" for k in DATOS_SINOP},
                "grupos": {
                    **{k: "" for k in GRUPOS_BASE},
                    **{f"8NsChshs_{i}": "" for i in range(1, 7)},
                    **{f"9spspsp_{i}": "" for i in range(1, 25)},
                }}
            for h in HORAS_SINOP
        },
        "cli": {
            "3074": {
                h: {
                    "viento_dir": "", "viento_vel": "", "pres_alti": "",
                    "temp_seco": "", "temp_humedo": "", "visibilidad": "",
                    "fenomenos": dict(fen),
                }
                for h in HORAS_24
            },
            "4074": {h: {"observador": "", "nubosidad": ""} for h in HORAS_24},
            "5074": {
                "piche": "", "tanque_c": "", "evaporigrafo": "",
                "subsuelo": {p: {"f1": "", "f2": "", "f3": ""}
                             for p in PROFUNDIDADES},
                "notas": "", "iniciales_obs": "",
                "iniciales_grupos": {h: "" for h in ("2", "8", "14", "20")},
                "fenomenos": [],
            },
        },
    }




def fecha_del_nombre(nombre: str) -> str:
    """La fecha del NOMBRE del archivo, sin adivinarla a ojillo.

    Reglas del dueño: los nombres raros traen un dígito de más (``MDSD013052024``
    → 13/05/2024, ``154042025`` → 15/04/2025, ``MDBH17092026`` → 17/09/2026).
    Con 8 dígitos se valida directo; con 9 se prueba quitando UN dígito (de
    derecha a izquierda porque el sobrante suele ir al final) y entre las
    fecha real-mente válidas (año 1990-2100) se prefiere la de día ambiguo
    resuelto (dígito de día ≥ 13 no puede ser un mes), y luego el año mayor.
    """
    cifras = "".join(re.findall(r"\d", Path(nombre).stem))

    def valida(crudo: str) -> str | None:
        if len(crudo) != 8:
            return None
        dia, mes, anio = int(crudo[:2]), int(crudo[2:4]), int(crudo[4:])
        try:
            fecha = _dt.date(anio, mes, dia)
        except ValueError:
            return None
        if not 1990 <= anio <= 2100:
            return None
        return fecha.isoformat()

    directo = valida(cifras[-8:])
    if directo:
        return directo
    if len(cifras) == 9:
        primera_validez = ""
        for i in range(8, -1, -1):                  # el sobrante suele ir al final
            iso = valida(cifras[:i] + cifras[i + 1:])
            if not iso:
                continue
            dia = int(iso[8:10])
            primera_validez = primera_validez or iso
            if dia >= 13:               # un día >12 no puede ser un mes: sin ambigüedad
                return iso
        return primera_validez
    return ""


def _debajo(hoja: list[list[Any]], fila: int, col: int) -> str:
    """El valor de los grupos AAXX vive en la celda justo debajo del rótulo."""
    if fila + 1 >= len(hoja) or col >= len(hoja[fila + 1]):
        return ""
    return _vacio(hoja[fila + 1][col])


_NUMERO = re.compile(r"^[-+]?\d+(?:[.,]\d+)?$")
#: La casilla de lluvia llega con la unidad pegada («0.5 mm», «2.8mm», «0.0M.M.»).
_NUMERO_CON_UNIDAD = re.compile(r"^([-+]?\d+(?:[.,]\d+)?)")
_BANDA_CALCULOS = "calculosdeestacion"
#: Claves de datos que son presiones en hPa completos.
_CLAVES_PRESION = ("pres_est", "p3", "p24")
_CLAVES_24H = {"Tmax": "Tmax_24h", "Tmin": "Tmin_24h", "LL": "LL_24h"}


def _es_dato(celda: Any) -> bool:
    """¿La celda es un valor y no un rótulo ni una cabecera?"""
    if celda is None or isinstance(celda, bool):
        return False
    if isinstance(celda, (int, float)):
        return True
    return bool(_NUMERO.match(str(celda).strip()))


def _valor_debajo(hoja: list[list[Any]], fila: int, col: int,
                  *, salto_max: int = 6) -> str:
    """Valor del bloque «Cálculos de Estación».

    La planilla deja el dato 3 filas debajo del rótulo (dos filas vacías o de
    fórmulas de apoyo en medio); «Pres. Est.» es la excepción y va 1 fila
    debajo. Se baja saltando filas vacías hasta el primer dato: cualquier texto
    que no sea número es otro rótulo y cierra el bloque.
    """
    for salto in range(1, salto_max + 1):
        i = fila + salto
        if i >= len(hoja) or col >= len(hoja[i]):
            return ""
        celda = hoja[i][col]
        if _es_dato(celda):
            return _vacio(celda)
        if str(celda if celda is not None else "").strip():
            return ""
    return ""


def _fila_banda(hoja: list[list[Any]]) -> int | None:
    """La banda de cabeceras que abre el bloque («Cálculos de Estación»)."""
    for i, fila in enumerate(hoja):
        if any(_norm(c) == _BANDA_CALCULOS for c in fila):
            return i
    return None


def _cabecera_de_columna(fila: list[Any], col: int) -> str:
    """Cabecera que cubre la columna: la última celda con texto a su izquierda."""
    for c in range(min(col, len(fila) - 1), -1, -1):
        texto = _norm(fila[c])
        if texto:
            return texto
    return ""


def _clave_con_24h(hoja: list[list[Any]], banda: int | None, col: int,
                   clave: str) -> str:
    """`T Máx.`, `T Min.` y `LL` están dos veces en la planilla: la columna
    bajo la cabecera «Máx. / Min. (24 H)» trae la variante de 24 horas."""
    if banda is None or clave not in _CLAVES_24H:
        return clave
    if "24" in _cabecera_de_columna(hoja[banda], col):
        return _CLAVES_24H[clave]
    return clave


# ==========================================================================
# Proceso A — hojas Z → synop (por etiqueta)
# ==========================================================================


def _slot(base: str) -> str | None:
    """Nombre de hoja → hora sinóptica.

    Las planillas nombran las hojas de dos formas: ``HHMMZ`` (1200Z, 1500Z) y
    ceros a la izquierda (0006Z, 0009Z, 0003Z). Leer sólo los dos primeros
    dígitos colapsaba 0006Z, 0009Z y 0003Z en 00Z, así que las horas de
    madrugada se perdían o se mezclaban con la de medianoche.
    """
    m = re.match(r"^(\d{2})(\d{2})Z$", base)
    if not m:
        return None
    primera, segunda = int(m.group(1)), int(m.group(2))
    if segunda == 0:
        hora = primera           # 1200Z → 12, 0000Z → 0
    elif primera == 0:
        hora = segunda           # 0006Z → 6, 0009Z → 9, 0003Z → 3
    else:
        hora = primera           # HHMM con minutos: se queda la hora
    nombre = f"{hora:02d}Z"
    return nombre if nombre in HORAS_SINOP else None


#: Nombre de carpeta del mes → número. El RAW se organiza `<est>/<año>/<Mes>`.
_MESES_CARPETA = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10,
    "noviembre": 11, "diciembre": 12,
}


def mes_de_carpeta(ruta: Path) -> int | None:
    """Mes que declara la carpeta donde vive el archivo."""
    for padre in ruta.parents[:3]:
        valor = _MESES_CARPETA.get(str(padre.name).strip().lower())
        if valor:
            return valor
    return None


def _es_codigo_de_estacion(texto: str, validos: set[str] | None) -> bool:
    """¿El texto es un código de estación de verdad?

    Numéricos `78xxx` siempre; alfanuméricos sólo si están en la tabla de
    estaciones (`validos`). Sin esa lista, un rótulo de la planilla como `AAXX`
    pasaba por estación y creaba una carpeta que no existe.
    """
    if not texto:
        return False
    forma_ok = bool(re.fullmatch(r"78\d{3}|[A-Z]{3,5}", texto))
    if not forma_ok:
        return False
    if validos is None:
        return True
    # Con la tabla a mano, el código tiene que existir: si no, se crean carpetas
    # de estaciones fantasma (78458, AAXX, CATEY…).
    return texto in validos


def read_synop(bases: dict[str, list[list[Any]]],
               doc: dict[str, Any],
               codigos_validos: set[str] | None = None) -> tuple[str, str]:
    estacion = ""
    fechas: dict[str, str] = {}
    for base, hoja in sorted(bases.items()):
        nombre_slot = _slot(base)
        if nombre_slot is None or len(hoja) < 6:
            continue
        slot = doc["synop"][nombre_slot]
        # La fila con AA XX lleva a su derecha estación y fecha (contenido).
        for fila in hoja[:12]:
            prefijo = [_norm(c) for c in (fila[:6] if len(fila) > 6 else fila)]
            if "aaxx" not in prefijo[:4]:
                continue
            for celda in fila:
                if isinstance(celda, (datetime.date, datetime.datetime)):
                    fechas.setdefault(base, celda.strftime("%Y-%m-%d"))
                elif re.fullmatch(r"\d{4}-\d{2}-\d{2}.*", _texto(celda)):
                    fechas.setdefault(base, _texto(celda)[:10])
                elif not estacion and _es_codigo_de_estacion(
                    _texto(celda).strip(), codigos_validos
                ):
                    # Sólo códigos reales: aceptar cualquier palabra en mayúscula
                    # convirtió rótulos como AAXX, CATEY o MDBH en estaciones.
                    estacion = _texto(celda).strip()
            break
        spsp = nubes = 0
        vistos: set[str] = set()
        banda = _fila_banda(hoja)
        for i in range(3, len(hoja)):
            fila = hoja[i]
            ancho = min(len(fila), 12)
            for j in range(ancho):
                etiqueta = _norm(fila[j])
                if not etiqueta:
                    continue
                # Los rótulos de grupo viven en la grilla AAXX, arriba de la
                # banda «Cálculos de Estación». Debajo de esa banda hay
                # etiquetas de apoyo repetidas (p. ej. 8NsChs de la hoja de
                # cálculo) que no son grupos sinópticos.
                en_grilla = banda is None or i < banda
                if en_grilla and etiqueta.startswith("9sp") and spsp < 24:
                    spsp += 1
                    slot["grupos"][f"9spspsp_{spsp}"] = _debajo(hoja, i, j)
                elif en_grilla and etiqueta.startswith("8nsch") and nubes < 6:
                    nubes += 1
                    slot["grupos"][f"8NsChshs_{nubes}"] = _debajo(hoja, i, j)
                elif en_grilla and etiqueta in SYNOP_LABELS and etiqueta not in vistos:
                    vistos.add(etiqueta)
                    slot["grupos"][SYNOP_LABELS[etiqueta]] = _debajo(hoja, i, j)
                elif etiqueta in DATOS_LABELS and len(str(fila[j])) < 22:
                    clave = _clave_con_24h(hoja, banda, j, DATOS_LABELS[etiqueta])
                    valor = _valor_debajo(hoja, i, j)
                    if valor and not slot["datos"][clave]:
                        slot["datos"][clave] = _normalizar_presion(valor) \
                            if clave in _CLAVES_PRESION else valor
        # observador: la fila con "Observador", nombre en la misma celda o abajo
        for i, fila in enumerate(hoja[:8]):
            primero = fila[0] if fila else ""
            if _norm(primero) == "observador":
                nombre = _vacio(fila[1]) if len(fila) > 1 else ""
                slot["observador"] = nombre or _debajo(hoja, i, 0)
                break
    fecha = ""
    if fechas:
        fecha = fechas.get("1200Z") or max(
            set(fechas.values()), key=list(fechas.values()).count)
    return estacion, fecha


# ==========================================================================
# Proceso B — hojas CLI (modelo por cabecera)
# ==========================================================================


def buscador_estaciones(conn: sqlite3.Connection) -> Any:
    """Carpeta → código de estación, de la lista de estaciones del OMS.

    Barahona, Higuero / El Higüero, Las Americas / Las américas, Central /
    Central-Descargas, El Catey / Catey… La comparación se libera de acentos y
    cap yHO tolera que la carpeta lleve palabra extra ("Central-Descargas"→
    Central, "El Catey"→ Catey).
    """
    import unicodedata
    def norm(texto: str) -> str:
        sin = unicodedata.normalize("NFD", texto.lower())
        return "".join(c for c in sin if unicodedata.category(c) != "Mn")
    # El repo espera filas con nombre; se restaura LA FÁBRICA ORIGINAL del
    # llamador al salir (la app tiene conexiones con sqlite3.Row y romperla
    # mató el Cargar Observación en caliente).
    original = conn.row_factory
    try:
        conn.row_factory = sqlite3.Row
        from oms_core.services.stations import get_stations
        candidatos = sorted(
            ((norm(st.name), st.id, len(norm(st.name)))
             for st in get_stations(conn, include_inactive=True)),
            key=lambda par: -par[2])
    finally:
        conn.row_factory = original
    def _busca(carpeta: str) -> str:
        clave = norm(carpeta)
        # La carpeta puede llamarse por código (MDCY, 78486) en vez de por
        # nombre: sin esto, un corpus organizado por código no se convertía.
        for nombre, codigo, _largo in candidatos:
            if clave == norm(codigo):
                return codigo
        for nombre, codigo, _largo in candidatos:
            if clave == nombre:
                return codigo
        for nombre, codigo, _largo in candidatos:
            if nombre in clave:
                return codigo
        for nombre, codigo, _largo in candidatos:
            if clave in nombre:
                return codigo
        return ""
    return _busca


def _pos_hora_local(hoja: list[list[Any]]) -> tuple[int, int]:
    """(fila, columna 0-based) del rótulo HORA LOCAL, o (-1, -1)."""
    for i in range(0, min(len(hoja), 10)):
        for j, celda in enumerate(hoja[i][:4]):
            if _norm(celda) == "horalocal":
                return i + 1, j
    return -1, -1


def _fila_primera_hora(hoja: list[list[Any]]) -> int:
    """1-based: la fila cuyo col A contiene la hora 1; 0 si no existe."""
    for i in range(4, min(len(hoja), 30)):
        if _texto(hoja[i][0]) in ("1", "1.0"):
            return i + 1
    return 0


def detectar_modelo_3074(hoja: list[list[Any]]) -> str | None:
    fila_cap, col = _pos_hora_local(hoja)
    if fila_cap == -1:
        return None
    if col == 1:                       # HORA LOCAL en la columna B → corrida
        return "V4"
    # V1 compacta: primera hora en la fila 9. V3 ancha (dígitos sueltos): en la 10.
    primera = _fila_primera_hora(hoja)
    if primera == 9:
        return "V1"
    if primera == 10:
        return "V3"
    return None


def _letra(hoja: list[list[Any]], fila1: int, letra: str) -> Any:
    """Celda 1-based por letra de columna, tolerante a filas cortas."""
    from openpyxl.utils import column_index_from_string
    col = column_index_from_string(letra) - 1
    if 1 <= fila1 <= len(hoja) and col < len(hoja[fila1 - 1]):
        return hoja[fila1 - 1][col]
    return ""


FEN_COLS = dict(granizo="P", ventarron="Q", neblina="R", trueno="S",
                relampago="T", rocio="U", polvo="V", calima="W",
                niebla="X", tornado="Y")
FEN_COLS_V4 = dict(granizo="Q", ventarron="R", neblina="S", trueno="T",
                   relampago="U", rocio="V", polvo="W", calima="X",
                   niebla="Y", tornado="Z")


def _columna_por_rotulo(hoja: list[list[Any]], rotulos: tuple[str, ...]) -> str | None:
    """Letra de la columna cuyo encabezado coincide con alguno de los rótulos.

    La hoja 3074 tiene dos plantillas y el detector puede equivocarse: buscar el
    rótulo («DIR.», «VEL.», «Altímetro») es más fiable que una tabla fija, que es
    la que hacía leer la dirección como velocidad.
    """
    from openpyxl.utils import get_column_letter

    buscados = {_norm(r) for r in rotulos}
    for fila in hoja[:10]:
        for indice, celda in enumerate(fila):
            if _norm(celda) in buscados:
                return get_column_letter(indice + 1)
    return None


def read_lluvias(hoja: list[list[Any]], doc: dict[str, Any]) -> None:
    """Lluvia por hora desde la hoja FORMULAS, columna «Lluvias».

    Los ocho valores de debajo de ese rótulo son las lecturas de las ocho horas
    sinópticas, en su orden. Es la fuente que el dueño señala como verdadera: la
    lluvia del día se acumula de 15Z a 12Z del día siguiente.
    """
    for i, fila in enumerate(hoja[:20]):
        for j, celda in enumerate(fila[:20]):
            if _norm(celda) != "lluvias":
                continue
            for desplazamiento, hora in enumerate(HORAS_SINOP):
                fila_dato = i + 1 + desplazamiento
                if fila_dato >= len(hoja) or j >= len(hoja[fila_dato]):
                    continue
                valor = _numero_de_lluvia(hoja[fila_dato][j])
                if valor:
                    doc["synop"][hora]["datos"]["LL"] = valor
            return


def read_cli3074(hoja: list[list[Any]], doc: dict[str, Any],
                 modelo: str) -> None:
    if modelo == "V4":
        filas, col_hora, fen_cols = 10, 1, FEN_COLS_V4
        cols = {"viento_dir": "M", "viento_vel": "N", "pres_alti": "E",
                "temp_seco": "H", "temp_humedo": "I", "visibilidad": "O",
                "hay_tp": "P"}
        for campo, rotulos in (
            ("viento_dir", ("DIR.", "DIR", "DIRECCION", "DIRECCIÓN")),
            ("viento_vel", ("VEL.", "VEL", "VELOCIDAD")),
            ("pres_alti", ("Altímetro", "Altimetro", "ALTÍMETRO")),
            ("temp_seco", ("SECO", "TERMOMETRO SECO", "TERMÓMETRO SECO")),
            ("temp_humedo", ("HUMEDO", "HÚMEDO", "BULBO HUMEDO")),
            ("visibilidad", ("VISIBILIDA", "VISIBILIDAD")),
            ("hay_tp", ("TIEMPO PRE", "TIEMPO PRESENTE")),
        ):
            hallada = _columna_por_rotulo(hoja, rotulos)
            if hallada:
                cols[campo] = hallada
    else:                              # V1 (y V2, mismo layout)
        if modelo != "V1":
            return
        filas, col_hora, fen_cols = 9, 0, FEN_COLS
        # Mapa verificado contra la hoja: C=Estación, D=NMM, E=Altímetro,
        # H=Termómetro seco, I=Húmedo, J=Pto rocío, K=T vap, L=HR,
        # M=DIR, N=VEL (m/s), O=Visibilidad, P=Tiempo presente.
        # Antes se leía L (HR) como velocidad y M (DIR) como altímetro.
        cols = {"viento_dir": "M", "viento_vel": "N", "pres_alti": "E",
                "temp_seco": "H", "temp_humedo": "I", "visibilidad": "O",
                "hay_tp": "P"}
        # El rótulo manda sobre la tabla: si la plantilla trae encabezados, se
        # resuelven las columnas por su nombre.
        for campo, rotulos in (
            ("viento_dir", ("DIR.", "DIR", "DIRECCION", "DIRECCIÓN")),
            ("viento_vel", ("VEL.", "VEL", "VELOCIDAD")),
            ("pres_alti", ("Altímetro", "Altimetro", "ALTÍMETRO")),
            ("temp_seco", ("SECO", "TERMOMETRO SECO", "TERMÓMETRO SECO")),
            ("temp_humedo", ("HUMEDO", "HÚMEDO", "BULBO HUMEDO")),
            ("visibilidad", ("VISIBILIDA", "VISIBILIDAD")),
            ("hay_tp", ("TIEMPO PRE", "TIEMPO PRESENTE")),
        ):
            hallada = _columna_por_rotulo(hoja, rotulos)
            if hallada:
                cols[campo] = hallada
    for hora in range(1, 25):
        fila = filas + hora - 1
        if fila > len(hoja):
            break
        marca = _texto(_letra(hoja, fila, "A" if col_hora == 0 else "B"))
        if marca not in (str(hora), f"{hora}.0"):
            continue
        slot = doc["cli"]["3074"][str(hora)]
        for campo in ("viento_dir", "viento_vel", "pres_alti",
                      "temp_seco", "temp_humedo", "visibilidad"):
            slot[campo] = _vacio(_letra(hoja, fila, cols[campo]))
        slot["fenomenos"]["tiempo_presente"] = _vacio(
            _letra(hoja, fila, cols["hay_tp"]))
        for feno, letra in fen_cols.items():
            valor = _texto(_letra(hoja, fila, letra))
            slot["fenomenos"][feno] = valor in ("1", "1.0", "SI", "si", "Sí")


def read_cli4074(hoja: list[list[Any]], doc: dict[str, Any]) -> None:
    """4074 del esquema: nubosidad por hora (N total) y observador.

    La marca de la hora local está en la columna **B** y la nubosidad total (N,
    en octavos) en la **C**; leer la marca en la A dejaba la hoja entera sin
    leer, y el Resumen sin nubosidad.
    """
    for fila in range(1, min(len(hoja) + 1, 40)):
        marca = _texto(_letra(hoja, fila, "B"))
        if not re.fullmatch(r"\d{1,2}(\.0)?", marca):
            continue
        hora = int(float(marca))
        if not 1 <= hora <= 24:
            continue
        doc["cli"]["4074"][str(hora)]["observador"] = _vacio(
            _letra(hoja, fila, "X"))
        doc["cli"]["4074"][str(hora)]["nubosidad"] = _vacio(
            _letra(hoja, fila, "C"))


def _hora_junta(horas: Any, minutos: Any) -> str:
    h, m = _texto(horas), _texto(minutos)
    if isinstance(horas, datetime.time):
        return horas.strftime("%H:%M")
    if not h and not m:
        return ""
    if re.fullmatch(r"\d{1,2}(\.0)?", h) and re.fullmatch(r"\d{1,2}(\.0)?", m or "0"):
        return f"{int(float(h)):02d}:{int(float(m or 0)):02d}"
    return f"{h} {m}".strip()


def _letra_des(hoja: list[list[Any]], fila1: int, des: int, letra: str) -> Any:
    from openpyxl.utils import column_index_from_string, get_column_letter
    destino = column_index_from_string(letra) + des
    return _letra(hoja, fila1, get_column_letter(destino))


def read_cli5074(hoja: list[list[Any]], doc: dict[str, Any]) -> None:
    des = _pos_hora_local(hoja)[1]     # 0 en Central, 1 en las corridas
    slot = doc["cli"]["5074"]

    # piche / tanque C / evaporígrafo: rótulos fila 18, valores fila 20
    slot["piche"] = _vacio(_letra_des(hoja, 20, des, "AF"))
    slot["tanque_c"] = _vacio(_letra_des(hoja, 20, des, "AH"))
    slot["evaporigrafo"] = _vacio(_letra_des(hoja, 20, des, "AL"))

    # subsuelo: profundidades fila 12, valores filas 13/14/15
    for letra in ("AF", "AI", "AL", "AM", "AO", "AQ", "AT"):
        prof = _texto(_letra_des(hoja, 12, des, letra))
        if prof in PROFUNDIDADES:
            slot["subsuelo"][prof] = {
                "f1": _vacio(_letra_des(hoja, 13, des, letra)),
                "f2": _vacio(_letra_des(hoja, 14, des, letra)),
                "f3": _vacio(_letra_des(hoja, 15, des, letra)),
            }

    # iniciales: grandes (AM19 aprox) y por grupo (fila 18, cols I/N/S/X)
    slot["iniciales_obs"] = _vacio(_letra_des(hoja, 19, des, "AM"))
    for hora, letra in zip(("2", "8", "14", "20"), ("I", "N", "S", "X")):
        slot["iniciales_grupos"][hora] = _vacio(_letra_des(hoja, 18, des, letra))

    # notas: el bloque de texto bajo la fila 22 (columnas B..Y)
    textos = []
    for fila in hoja[21:35]:
        for celda in fila[:25]:
            valor = _texto(celda)
            if valor and len(valor) > 2 and not valor.replace(".", "").isdigit():
                textos.append(valor)
    slot["notas"] = " ".join(textos).strip()

    # fenómenos: lista escalable desde la fila 26
    for fila in range(26, min(len(hoja) + 1, 42)):
        registro = {
            "hora": _hora_junta(_letra_des(hoja, fila, des, "Z"),
                                _letra_des(hoja, fila, des, "AB")),
            "raf_dir": _vacio(_letra_des(hoja, fila, des, "AD")),
            "raf_vel": _vacio(_letra_des(hoja, fila, des, "AF")),
            "intensidad": _vacio(_letra_des(hoja, fila, des, "AH")),
            "fenomeno": _vacio(_letra_des(hoja, fila, des, "AI")),
            "inicio": _hora_junta(_letra_des(hoja, fila, des, "AK"), ""),
            "final": _hora_junta(_letra_des(hoja, fila, des, "AM"), ""),
            "duracion": _vacio(_letra_des(hoja, fila, des, "AP")),
            "iniciales": _vacio(_letra_des(hoja, fila, des, "AT")),
        }
        if any(registro.values()):
            slot["fenomenos"].append(registro)


def _cuenta_datos(hoja: list[list[Any]], desde: int) -> int:
    """Celdas con dato en el bloque de 24 filas de hora."""
    total = 0
    for fila in hoja[desde - 1: desde + 23]:
        total += sum(1 for c in fila if _texto(c) not in ("", "0.0", "0")
                     and str(c).strip())
    return total


def _elegir(cli: dict[str, list[list[Any]]], base: str, detector) -> tuple[Any, Any]:
    """Libros con `3074` Y `3074(1)`: el nombre exacto no siempre es el bueno.

    Gana la hoja candidata con más celdas con dato en su rejilla de horas; en
    empate, el nombre exacto."""
    candidatas: list[tuple[str, list[list[Any]]]] = []
    for nombre, filas in cli.items():
        if nombre.split("(")[0].strip() == base:
            candidatas.append((nombre, filas))
    if len(candidatas) == 1:
        return candidatas[0][1], detector(candidatas[0][1])
    mejor = max(enumerate(candidatas),
                key=lambda par: (_cuenta_datos(par[1][1], 9), -par[0]),
                default=(0, (None, None)))
    hoja = mejor[1][1]
    return hoja, detector(hoja)


# ==========================================================================
# Orquestación — el árbol de identificación
# ==========================================================================


def analizar(ruta: str | Path, *,
             estaciones: Any = None,
             codigos_validos: set[str] | None = None) -> dict[str, Any]:
    ruta = Path(ruta)
    rep: dict[str, Any] = {"archivo": ruta.name, "ruta": str(ruta)}
    if Path(ruta).suffix.lower() not in (".xlsm", ".xlsx", ".xls", ".xltm"):
        rep["resultado"] = "descartado: no es un Excel"
        return rep
    try:
        wb = CalamineWorkbook.from_path(str(ruta))
        contenido = {n: wb.get_sheet_by_name(n).to_python()
                     for n in wb.sheet_names}
    except Exception as exc:
        rep["resultado"] = f"descartado: ilegible ({type(exc).__name__})"
        return rep

    rep["hojas"] = wb.sheet_names
    bases: dict[str, list[list[Any]]] = {}
    cli: dict[str, list[list[Any]]] = {}
    duplicadas: list[str] = []
    for nombre, filas in contenido.items():
        base = nombre.split("(")[0].strip()
        if Z_RE.match(base):
            if base in bases:
                duplicadas.append(nombre)
            else:
                bases[base] = filas
        m = CLI_RE.match(base)
        if m and base not in cli:
            cli[base] = filas
    rep["hojas_z"] = sorted(bases)
    rep["hojas_cli"] = sorted(cli)
    rep["hojas_duplicadas"] = duplicadas or None

    if not bases:                     # N1: la condición es tener hojas Z
        rep["resultado"] = ("descartado: solo CLI, no es una observación" if cli
                            else "descartado: no es una observación")
        return rep

    doc = documento_vacio()
    estacion, fecha = read_synop(bases, doc, codigos_validos)
    rep["metadatos"] = "contenido"
    if not estacion and estaciones is not None:
        # La estación vive en los nombres de carpeta (Barahona → 78482…),
        # desde la carpeta del archivo hacia arriba.
        for padre in ruta.parents[:6]:
            codigo = estaciones(padre.name)
            if codigo:
                estacion = codigo
                rep["metadatos"] = "carpeta de estación"
                break
    if not fecha:
        fecha = fecha_del_nombre(ruta.name)
        if fecha:
            rep["metadatos"] = "nombre del archivo"
    if fecha:
        # La celda FECHA del formulario se equivoca (04/09 escrito 2026-04-09):
        # si el mes no es el de la carpeta, manda el nombre del archivo.
        mes_carpeta = mes_de_carpeta(ruta)
        if mes_carpeta is not None and int(fecha[5:7]) != mes_carpeta:
            desde_nombre = fecha_del_nombre(ruta.name)
            if desde_nombre and int(desde_nombre[5:7]) == mes_carpeta:
                fecha = desde_nombre
        anio = int(fecha[:4])
        hoy = datetime.date.today().year
        if not (2000 <= anio <= hoy + 1):
            # Año imposible en el contenido (1900, 2114…): manda el nombre.
            desde_nombre = fecha_del_nombre(Path(ruta).name)
            if desde_nombre and 2000 <= int(desde_nombre[:4]) <= hoy + 1:
                fecha = desde_nombre
            else:
                rep["resultado"] = f"descartado: año imposible ({anio})"
                return rep
    rep["estacion"] = estacion
    rep["fecha"] = fecha
    if not estacion or not fecha:
        rep["resultado"] = "descartado: sin estación o fecha legible"
        return rep
    doc["meta"]["estacion"] = estacion
    doc["meta"]["fecha"] = fecha
    doc["meta"]["actualizado"] = datetime.datetime.now().astimezone(
        ).isoformat(timespec="seconds")

    if cli.get("3074"):
        hoja, modelo = _elegir(cli, "3074", detectar_modelo_3074)
        rep["modelo_3074"] = modelo if modelo else "n.a."
        if hoja is not None and modelo:
            read_cli3074(hoja, doc, modelo)
    hoja = _elegir(cli, "4074", lambda h: None)[0]
    if hoja is not None:
        read_cli4074(hoja, doc)
    hoja = _elegir(cli, "5074", lambda h: None)[0]
    if hoja is not None:
        read_cli5074(hoja, doc)
    # Lluvia por hora: la hoja FORMULAS trae la columna «Lluvias».
    formulas = contenido.get("FORMULAS") if isinstance(contenido, dict) else None
    if formulas:
        read_lluvias(formulas, doc)

    rep["resultado"] = "procesado"
    rep["documento"] = doc
    return rep


def contenido(doc: dict[str, Any]) -> dict[str, int]:
    def llenos(bloque: Any) -> int:
        total = 0
        if isinstance(bloque, dict):
            for v in bloque.values():
                total += llenos(v)
        elif isinstance(bloque, list):
            total += len(bloque)
        elif bloque is True:
            total += 1
        elif bloque not in ("", None, False):
            total += 1
        return total

    return {
        "synop": llenos(doc["synop"]),
        "3074": llenos(doc["cli"]["3074"]),
        "4074": llenos(doc["cli"]["4074"]),
        "5074": llenos(doc["cli"]["5074"]),
    }


def escribir(reporte: dict[str, Any], destino: Path) -> Path | None:
    doc = reporte.get("documento")
    if not doc or not doc["meta"]["estacion"] or not doc["meta"]["fecha"]:
        return None
    fecha = doc["meta"]["fecha"]
    carpeta = destino / doc["meta"]["estacion"] / fecha[:4] / fecha[5:7]
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / (doc["meta"]["estacion"] + fecha[8:10] + fecha[5:7]
                      + fecha[:4] + ".json")
    from oms_core.services.atomic_io import escribir_json_atomico

    escribir_json_atomico(ruta, doc, indent=1)
    return ruta


# ==========================================================================
# Conversión por carpeta (submódulo admin)
# ==========================================================================


def ruta_destino(doc: dict[str, Any], destino_root: Path) -> Path | None:
    """El path donde escribiría ``escribir()`` sin escribir."""
    fecha = doc["meta"]["fecha"]
    if not doc["meta"]["estacion"] or not fecha:
        return None
    nombre = (doc["meta"]["estacion"] + fecha[8:10] + fecha[5:7] + fecha[:4]
              + ".json")
    return destino_root / doc["meta"]["estacion"] / fecha[:4] / fecha[5:7] / nombre


def convertir_carpeta(carpeta: str | Path, destino_root: str | Path,
                      *, sobrescribir: bool = False,
                      estaciones: Any = None,
                      codigos_validos: set[str] | None = None,
                      conn: sqlite3.Connection | None = None) -> dict[str, Any]:
    """Convierte los Excel de ``carpeta`` a documentos v3 en ``destino_root``.

    Recorre ``*.xlsm/.xlsx/.xls/.xltm`` recursivamente (las copias
    ``.pdf``/``.txt`` se ignoran de raíz), aplica el árbol de identificación a
    cada uno y escribe en ``{destino_root}/synop/<estación>/<año>/<mes>/``.

    Sin ``sobrescribir``, un día que ya existe se reporta como ``ya_existía``
    y no se toca (nunca se reemplaza a ciegas). Un archivo malo nunca lanza:
    su fila del reporte lleva el motivo.

    ``conn`` es la base del OMS: cuando se pasa, cada día escrito se guarda
    también en ``summary_logs``. La aplicación (Auditoría, Sinóptico, Resumen)
    lee de SQLite, no del árbol: sin este paso el día convertido no se ve.
    """
    carpeta = Path(carpeta)
    resumen = {"procesados": 0, "sin_cli_yaml": 0, "descartados": 0,
               "ya_existia": 0, "total": 0, "en_base": 0, "base_fallida": 0}
    del resumen["sin_cli_yaml"]
    resumen["sin_cli"] = 0
    sin_cli = 0
    filas: list[dict[str, Any]] = []
    if not carpeta.is_dir():
        resumen["error"] = f"la carpeta no existe: {carpeta}"
        return {"resumen": resumen, "filas": filas}
    extensiones = {".xlsm", ".xlsx", ".xls", ".xltm"}
    candidatos = sorted(ruta for ruta in carpeta.rglob("*")
                        if ruta.is_file() and ruta.suffix.lower() in extensiones)
    resumen["total"] = len(candidatos)
    destino_root = Path(destino_root)
    for ruta in candidatos:
        rep = analizar(ruta, estaciones=estaciones,
                       codigos_validos=codigos_validos)
        doc = rep.get("documento")
        fila = {
            "archivo": ruta.name,
            "resultado": rep["resultado"],
            "estacion": rep.get("estacion") or "",
            "fecha": rep.get("fecha") or "",
            "modelo": rep.get("modelo_3074") or ("—" if rep.get("documento")
                                                 and not rep.get("modelo_3074")
                                                 else ""),
            "json": "",
        }
        if not doc:
            resumen["descartados"] += 1
            filas.append(fila)
            continue
        objetivo = ruta_destino(doc, destino_root)
        if objetivo is not None and objetivo.exists() and not sobrescribir:
            fila["resultado"] = "ya_existía: no se tocó"
            fila["json"] = str(objetivo)
            resumen["ya_existia"] += 1
            filas.append(fila)
            continue
        bloque = len(_bloques_cli_vacios(doc))
        if not bloque:
            sin_cli += 1
        escribir(rep, destino_root)
        fila["json"] = str(objetivo or "")
        resumen["procesados"] += 1
        if conn is not None:
            from oms_core.services.corpus_import import registrar_documento
            try:
                registrar_documento(conn, doc, actor="transformacion-excel",
                                    reemplazar=True)
            except (sqlite3.Error, ValueError) as exc:
                # El JSON ya quedó escrito: la base se informa, no tumba el lote.
                fila["base"] = f"no registrado: {exc}"
                resumen["base_fallida"] += 1
            else:
                resumen["en_base"] += 1
        filas.append(fila)
    resumen["sin_cli"] = sin_cli
    return {"resumen": resumen, "filas": filas}


def _bloques_cli_vacios(doc: dict[str, Any]) -> list[str]:
    """Los bloques CLI que quedaron vacíos (advertencia del reporte)."""
    def lleno(bloque: Any) -> bool:
        if isinstance(bloque, dict):
            return any(lleno(v) for v in bloque.values())
        if isinstance(bloque, list):
            return len(bloque) > 0
        return bloque is True or bloque not in ("", None, False)
    return [k for k, v in doc["cli"].items() if not lleno(v)]
