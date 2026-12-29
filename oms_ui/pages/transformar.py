"""Transformar — submódulo admin de conversión Excel → JSON.

Solo para el rol administrador. El destino es la sección ``synop`` del
directorio de datos del OMS (la misma raíz que la app ya usa para las
observaciones). Flujo: elegir carpeta → el árbol de identificación
(``oms_core.services.excel_transform``) procesa cada Excel → reporte por
archivo (resultado, estación, fecha, modelo del 3074 y JSON escrito). Los
días que ya existen no se tocan salvo que se marque ``Sobrescribir``.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from oms_core.services import excel_transform

#: prefijo del resultado → color de la fila del reporte
COLOR_RESULTADO = (
    ("procesado", "$ok_fuerte"),
    ("ya_existía", "$ambar"),
    ("descartado", "$tenue"),
)

def _qss(plantilla: str) -> str:
    """Resuelve una plantilla QSS con la paleta del tema aplicado (S1)."""
    from string import Template

    from oms_ui import theme as _theme

    return Template(plantilla).substitute(_theme.palette_actual())

PAGE_QSS = """
QFrame#tCard { background: $superficie; border: 1px solid $borde; border-radius: 0; }
QLabel#tTitle { font-size: 34px; font-weight: 300; color: $texto; }
QLabel#tSub { color: $suave; font-size: 13px; }
QLabel#tChip { background: transparent; border-radius: 0; padding: 0 6px;
               color: $texto; font-weight: 600; }
QLineEdit { background: $superficie; border: 1px solid $borde;
            border-radius: 0; padding: 4px 8px; color: $texto_alt; }
QTreeWidget { background: $superficie; color: $texto; font-size: 12px;
              border: 1px solid $borde; border-radius: 0;
              alternate-background-color: $panel_alt;
              selection-background-color: $texto_alt; selection-color: $superficie; }
QTreeWidget::item { padding: 3px; }
QPushButton#tPrimary { background: $verde; color: $banda_texto; border: none;
                       border-radius: 0; padding: 9px 20px; font-weight: 600; }
QPushButton#tPrimary:hover { background: $verde_hover; }
QPushButton#tSecondary { background: $superficie; color: $texto_alt;
                         border: 1px solid $borde_input; border-radius: 0;
                         padding: 8px 16px; font-weight: 600; }
QHeaderView::section { background: $panel_alt; color: $suave; border: none;
                       border-bottom: 1px solid $borde; padding: 6px;
                       font-weight: 600; }
"""

CHIPS = (("procesados", "Procesados"), ("ya_existia", "Ya existía"),
         ("descartados", "Descartados"), ("sin_cli", "Sin CLI (bloques vacíos)"))


def destino_synop(conn: sqlite3.Connection) -> Path:
    """La sección synop del directorio de datos que el OMS ya usa.

    ``resolve_base_dir`` ya devuelve «raíz + synop» (la misma base que el
    navegador de la Auditoría); el conversor escribe ahí directamente."""
    from oms_core.services.audit import resolve_base_dir
    return resolve_base_dir(conn)


class _Conversion(QThread):
    """Convierte la carpeta fuera del hilo de UI.

    Antes `_on_transform` llamaba al servicio en el hilo principal y sostenía la
    ventana con `processEvents()`: con 148 archivos la app se congelaba.
    """

    terminado = Signal(object)
    fallo = Signal(str)

    def __init__(self, carpeta: str, destino: Path, sobrescribir: bool,
                 estaciones, codigos_validos=None, parent=None,
                 db_path: str | None = None) -> None:
        super().__init__(parent)
        self._carpeta = carpeta
        self._destino = destino
        self._sobrescribir = sobrescribir
        # Sin esta lista, un rótulo de la planilla (AAXX, CATEY) se guardaba
        # como estación y creaba carpetas que no existen.
        self._codigos_validos = codigos_validos
        self._estaciones = estaciones
        # La base también guarda el día convertido: la Auditoría lee de SQLite,
        # no del árbol de JSON. La conexión se abre en este hilo (una conexión
        # de SQLite no cruza de hilo).
        self._db_path = db_path

    def run(self) -> None:  # noqa: D102 - contrato de QThread
        conn = None
        try:
            if self._db_path:
                from oms_core.db.connection import connect
                conn = connect(self._db_path)
            reporte = excel_transform.convertir_carpeta(
                self._carpeta, self._destino,
                sobrescribir=self._sobrescribir,
                estaciones=self._estaciones,
                codigos_validos=self._codigos_validos,
                conn=conn,
            )
        except Exception as exc:  # noqa: BLE001 - el fallo viaja a la UI
            self.fallo.emit(str(exc))
            return
        finally:
            if conn is not None:
                conn.close()
        self.terminado.emit(reporte)


class _DropZone(QFrame):
    """Zona de arrastre punteada del sandbox: acepta una carpeta del SO."""

    carpeta_soltada = Signal(str)

    def dragEnterEvent(self, evento) -> None:  # noqa: N802 - API de Qt
        if evento.mimeData().hasUrls():
            evento.acceptProposedAction()

    def dropEvent(self, evento) -> None:  # noqa: N802 - API de Qt
        for url in evento.mimeData().urls():
            ruta = url.toLocalFile()
            if ruta and Path(ruta).is_dir():
                self.carpeta_soltada.emit(ruta)
                evento.acceptProposedAction()
                return


class TransformarPage(QWidget):
    """Carpeta completa → documentos v3 en el dato OMS, con reporte en vivo."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        super().__init__()
        self._conn = conn  # destino_synop lo necesita al convertir
        self.setObjectName("transformPage")
        page = QVBoxLayout(self)
        page.setContentsMargins(32, 24, 32, 16)
        page.setSpacing(12)
        self.setStyleSheet(_qss(PAGE_QSS))

        cabecera = QHBoxLayout()
        cabecera.setSpacing(12)
        textos = QVBoxLayout()
        textos.setSpacing(2)
        titulo = QLabel("Transformar")
        titulo.setObjectName("tTitle")
        sub = QLabel("De planillas Excel a SYNOP")
        sub.setObjectName("tSub")
        textos.addWidget(titulo)
        textos.addWidget(sub)
        cabecera.addLayout(textos)
        cabecera.addStretch(1)
        page.addLayout(cabecera)

        zona = _DropZone()
        zona.setObjectName("tDrop")
        zona.setAcceptDrops(True)
        zona.setStyleSheet(_qss(
            "QFrame#tDrop { background: $panel; border: 1px dashed $borde_input;"
            " border-radius: 0; }"
        ))
        zona.carpeta_soltada.connect(
            lambda ruta: self.folder_edit.setText(ruta)
        )
        page.addWidget(zona)
        centro = QVBoxLayout(zona)
        centro.setContentsMargins(24, 28, 24, 28)
        centro.setSpacing(8)
        titulo_zona = QLabel("Arrastrá acá la carpeta del mes")
        titulo_zona.setAlignment(Qt.AlignmentFlag.AlignCenter)
        titulo_zona.setStyleSheet(_qss(
            "background: transparent; color: $texto;"
            "font-size: 15px; font-weight: 600;"
        ))
        centro.addWidget(titulo_zona)
        ayuda = QLabel("Se detecta estación y período desde los archivos")
        ayuda.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ayuda.setStyleSheet(_qss(
            "background: transparent; color: $suave; font-size: 12px;"
        ))
        centro.addWidget(ayuda)
        fila_ruta = QHBoxLayout()
        fila_ruta.addStretch(1)
        self.folder_edit = QLineEdit()
        self.folder_edit.setPlaceholderText("Ruta de la carpeta de Excel…")
        self.folder_edit.setFixedWidth(520)
        fila_ruta.addWidget(self.folder_edit)
        elegir = QPushButton("Elegir carpeta")
        elegir.setObjectName("tPrimary")
        elegir.clicked.connect(self._on_elegir)
        fila_ruta.addWidget(elegir)
        fila_ruta.addStretch(1)
        centro.addLayout(fila_ruta)

        acciones = QHBoxLayout()
        acciones.setSpacing(14)
        self.overwrite = QCheckBox("Sobrescribir los días que ya existen")
        self.overwrite.setStyleSheet(_qss("color: $texto; font-weight: 600;"))
        from oms_ui.widgets import boton_cabecera

        self.run_button = boton_cabecera(
            "Analizar", primario=True, rol="verde"
        )
        self.run_button.setObjectName("tPrimary")
        self.run_button.clicked.connect(self._on_transform)
        cabecera.addWidget(self.run_button, 0, Qt.AlignmentFlag.AlignTop)
        acciones.addWidget(self.overwrite)
        acciones.addStretch(1)
        page.addLayout(acciones)

        self.destino_label = QLabel(f"Destino: {destino_synop(conn)}")
        self.destino_label.setObjectName("tSub")

        chips = QHBoxLayout()
        chips.setSpacing(8)
        self.chips: dict[str, QLabel] = {}
        for clave, etiqueta in CHIPS:
            chip = QLabel(f"{etiqueta}: 0")
            chip.setObjectName("tChip")
            self.chips[clave] = chip
            chips.addWidget(chip)
        chips.addStretch(1)
        page.addLayout(chips)

        titulo_res = QLabel("Resultado del análisis")
        titulo_res.setStyleSheet(_qss(
            "background: transparent; color: $texto;"
            "font-size: 17px; font-weight: 600;"
        ))
        self._conteo_label = QLabel("")
        self._conteo_label.setStyleSheet(_qss(
            "background: transparent; color: $suave; font-size: 12px;"
        ))
        fila_res = QHBoxLayout()
        fila_res.addWidget(titulo_res)
        fila_res.addStretch(1)
        fila_res.addWidget(self._conteo_label)
        page.addLayout(fila_res)

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setStyleSheet(_qss(
            "QTreeWidget { background: $superficie; border: none;"
            " font-size: 13px; }"
            "QTreeWidget::item { padding: 6px 4px; border-bottom: 1px solid $panel; }"
        ))
        self.tree.setColumnCount(6)
        self.tree.setHeaderLabels(["Archivo", "Resultado", "Estación", "Fecha",
                                   "Modelo", "JSON"])
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for indice in range(1, 6):
            self.tree.header().setSectionResizeMode(
                indice, QHeaderView.ResizeMode.ResizeToContents)
        page.addWidget(self.tree, 1)

        titulo_reg = QLabel("Registro")
        titulo_reg.setStyleSheet(_qss(
            "background: transparent; color: $texto;"
            "font-size: 17px; font-weight: 600;"
        ))
        page.addWidget(titulo_reg)
        registro = QFrame()
        registro.setObjectName("tRegistro")
        registro.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        registro.setStyleSheet(_qss(
            "QFrame#tRegistro { background: $panel; border: 1px solid $borde;"
            " border-radius: 0; }"
        ))
        reg_layout = QVBoxLayout(registro)
        reg_layout.setContentsMargins(12, 10, 12, 10)
        self.estado = QLabel("")
        self.estado.setObjectName("tSub")
        reg_layout.addWidget(self.destino_label)
        reg_layout.addWidget(self.estado)
        reg_layout.addStretch(1)
        page.addWidget(registro)

    # ----------------------------------------------------------- interacción

    def _on_elegir(self) -> None:
        elegida = QFileDialog.getExistingDirectory(
            self, "Elegir la carpeta de Excel",
            self.folder_edit.text() or str(Path.home()))
        if elegida:
            self.folder_edit.setText(elegida)

    def _on_transform(self) -> None:
        carpeta = self.folder_edit.text().strip()
        if not carpeta or not Path(carpeta).is_dir():
            self.estado.setText("Elegí una carpeta válida primero.")
            return
        self.estado.setText("Convirtiendo…")
        self.run_button.setEnabled(False)
        self._hilo = _Conversion(
            carpeta,
            destino_synop(self._conn),
            self.overwrite.isChecked(),
            excel_transform.buscador_estaciones(self._conn),
            codigos_validos=self._codigos_de_la_base(),
            parent=self,
            db_path=self._ruta_de_base(),
        )
        self._hilo.terminado.connect(self._on_convertido)
        self._hilo.fallo.connect(self._on_fallo)
        self._hilo.finished.connect(lambda: self.run_button.setEnabled(True))
        self._hilo.start()

    def _ruta_de_base(self) -> str:
        """Archivo de la base abierta, para que el hilo abra la suya."""
        try:
            for _seq, _nombre, archivo in self._conn.execute(
                "PRAGMA database_list"
            ).fetchall():
                if archivo:
                    return str(archivo)
        except Exception:  # noqa: BLE001 - sin base, el hilo convierte igual
            pass
        return ""

    def _codigos_de_la_base(self) -> set[str]:
        """Códigos de estación que existen en la base: la única lista válida."""
        try:
            return {str(fila[0]) for fila in self._conn.execute("SELECT id FROM stations")}
        except Exception:  # noqa: BLE001 - sin base, la validación por forma
            return set()

    def _on_convertido(self, reporte: object) -> None:
        self.mostrar_reporte(reporte or {})

    def _on_fallo(self, mensaje: str) -> None:
        self.estado.setText(f"No se pudo convertir: {mensaje}")

    # ------------------------------------------------------------ estructura

    def mostrar_reporte(self, reporte: dict[str, Any]) -> None:
        """Pinta el reporte de ``convertir_carpeta`` (probado por las tests)."""
        self.tree.clear()
        for fila in reporte.get("filas") or []:
            item = QTreeWidgetItem([
                str(fila.get("archivo", "")),
                str(fila.get("resultado", "")),
                str(fila.get("estacion", "")),
                str(fila.get("fecha", "")),
                str(fila.get("modelo") or "—"),
                str(fila.get("json", "")),
            ])
            for prefijo, hexcolor in COLOR_RESULTADO:
                if fila.get("resultado", "").startswith(prefijo):
                    item.setForeground(1, QColor(_qss(hexcolor)))
                    break
            self.tree.addTopLevelItem(item)
        resumen = reporte.get("resumen") or {}
        for clave, chip in self.chips.items():
            etiqueta = dict(CHIPS)[clave]
            chip.setText(f"{etiqueta}: {resumen.get(clave, 0)}")
        self.estado.setText(f"Total de archivos evaluados: {resumen.get('total', 0)}")
        self._conteo_label.setText(f"{resumen.get('total', 0)} archivos")


__all__ = ["TransformarPage", "destino_synop"]
