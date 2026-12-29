"""AuditObservationPage — the oracle's audit sheet, replicated.

Port of ``OLD/.../audit/pages/AuditObservationPage.jsx``. The owner's complaint
was exact: the module existed but the window did not look like the oracle. This
is the oracle's own layout:

* header with the orange station pill, the calendar+date pill and the black
  "Auditoría de Datos Meteorológicos" title; on the right the observer/auditor
  card, the three CLI reference buttons and the emerald "Guardar Correcciones";
* the red "⚠ Observador no identificado" alert, with the protocol text;
* the hour bar: the active hour in ORANGE, the others slate, disabled when the
  hour has no data, with a red dot for errors and an emerald one for
  corrections;
* a 3/4 + 1/4 body: card "Secciones SYNOP OMM" (rows of 4 / 7 / 6 fields) and
  card "Cálculos e Instrumentales de Estación" (rows of 4 / 4 / 6 / 5 / 4),
  both clickable per field; on the right the orange gradient "Estado de
  Auditoría" card (Inconsistencias / Corregidos) and the "Marcas en este día"
  card with one block per mark: hour + field, type pill, note, author and the
  trash button, plus the corrected value when it exists;
* the two modals with the oracle's headers (slate for marking, emerald for the
  correction overlay).

The page keeps ONE stylesheet (properties for the cell states) because that is
what makes it build in ~0.08 s instead of ~0.5 s.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from oms_core.db.repositories.audit import MarkConflictError
from oms_core.services import access
from oms_core.services import audit as audit_service
from oms_core.services import document_map as dm
from oms_ui.icons import lucide_icon
from oms_ui.widgets import Franja

ORANGE = "$naranja_alt"
ORANGE_DARK = "$naranja_fuerte"
EMERALD = "$ok"

#: Service failures the status line can present (never crash the page).
_UI_ERRORS = (audit_service.AuditError, MarkConflictError, OSError, sqlite3.Error)

ERROR_TYPES = audit_service.ERROR_TYPES

#: The synoptic day starts at 06Z (the owner's own hour order, the same one the
#: observation sheet uses): auditing must not start at midnight.
AUDIT_HOURS: tuple[str, ...] = (
    "06Z", "09Z", "12Z", "15Z", "18Z", "21Z", "00Z", "03Z",
)

#: The SYNOP groups in the order the OMM manual prints them (Manual N°306,
#: FM 12 SYNOP): Sección 1 carries the main observation —
#: ``iRixhVV Nddff 1snTTT 2snTdTdTd 4PPPP 5appp 6RRRtR 7wwW1W2 8NhCLCMCH`` — and
#: Sección 3 (``333``) the supplementary groups. Auditing in that order is
#: auditing the message as the observer wrote it.
#: La grilla completa de observación (25 grupos), con las claves y los
#: rótulos del Sinóptico: el auditor marca sobre la misma grilla que se
#: captura, que es la forma del mockup. El import es perezoso para no
#: forzar el cargue de la página al importar este módulo al panel.
#: La grilla de auditoría sigue el orden del Sinóptico de arriba a abajo
#: (YYGGIw → 29UUU) y sólo lista **campos de entrada manual**: los derivados
#: (punto de rocío, tensión de vapor, humedad relativa, diferencia) los calcula
#: el servicio y no se marcan, igual que en la captura.
#:
#: Los grupos son funcionales: cada bloque del formulario tiene un significado
#: meteorológico propio; los 8Ns (nubosidad) no comparten grupo con los 9Sp.
def _secciones_synop():
    from oms_ui.pages.synoptic import _FIELD_LABELS as etiquetas

    et = dict(etiquetas)
    # El Sinóptico rotula los grupos del cierre como «9Sp est», que no es el
    # nombre del grupo: el 9SpSpSp es el mismo en toda la hoja.
    for clave in ("meteo_16_0", "meteo_16_1", "meteo_16_2", "meteo_16_3",
                  "meteo_16_4"):
        et[clave] = "9Sp SpSpSp"

    def fila(*claves: str) -> tuple[tuple[str, str], ...]:
        return tuple((clave, et.get(clave, clave)) for clave in claves)

    return (
        ("OBSERVACIÓN PRINCIPAL", fila(
            "meteo_2_1", "meteo_4_irixhvv", "meteo_4_1",
            "meteo_6_3", "meteo_6_4", "meteo_4_6",
        )),
        ("PRESIÓN Y TENDENCIA", fila(
            "pres_est", "pres_nmm", "p3", "p24", "correc_alt", "tend_car", "tend_dif",
        )),
        ("TEMPERATURA", fila(
            "ts", "th", "t_max", "t_min", "t_max_24h", "t_min_24h",
        )),
        ("SUELO Y PRECIPITACIÓN", fila(
            "meteo_6_2", "meteo_8_0", "meteo_8_1", "meteo_8_3", "meteo_8_4",
        )),
        ("NUBOSIDAD Y GRUPOS ESPECIALES", fila(
            "meteo_6_0", "meteo_8_5", "meteo_8_6",
            "meteo_10_0", "meteo_10_1",
            "meteo_12_0", "meteo_12_1",
            "meteo_14_0", "meteo_14_1",
            "meteo_10_2", "meteo_10_3", "meteo_10_4", "meteo_10_5", "meteo_10_6",
            "meteo_12_2", "meteo_12_3", "meteo_12_4", "meteo_12_5", "meteo_12_6",
            "meteo_14_2", "meteo_14_3", "meteo_14_4", "meteo_14_5", "meteo_14_6",
            "meteo_16_0", "meteo_16_1", "meteo_16_2", "meteo_16_3", "meteo_16_4",
        )),
    )

#: Bandas del grid del Sinóptico, copiadas 1:1 para que la hoja de auditoría
#: tenga la MISMA disposición (sólo cambia el acento a rust).
BANDAS_SINOP: tuple[tuple[str, int], ...] = (
    ("MiMiMjMj", 1), ("YYGGIw", 1), ("IIiii", 1), ("Fecha", 4),
    ("IrIXHVV", 1), ("Nddff", 1), ("1snTTT", 1), ("2snTdTdTd", 1),
    ("4PPPP", 1), ("5aPPP", 1), ("7wwW1W2", 1),
    ("8NhCLCMCH", 1), ("333", 1), ("0CSDLDMDH", 1), ("1snTxTxTx", 1),
    ("2snTnTnTn", 1), ("3Ejjj", 1), ("5EEEjE", 1),
    ("5nFnFnFn", 1), ("56DLDMDH", 1), ("58/59P24P24P24", 1),
    ("6RRRtr", 1), ("7R24R24R24R24", 1), ("8NsChshs", 1), ("8NsChshs", 1),
    ("8NsChshs", 1), ("8NsChshs", 1), *[("9SpSpSp", 1)] * 9,
    ("9SpSpSp", 1), ("555", 1), ("29UUU", 1),
)


def _norm(texto: str) -> str:
    """Normaliza un rótulo para comparar códigos OMM con etiquetas del main."""
    return "".join(
        ch for ch in texto.lower() if ch.isalnum()
    )

#: Campos que repiten el mismo dato en dos grupos del formulario: si el primero
#: trae valor, el segundo se desactiva (regla del dueño: el 0CS y el 56 son el
#: mismo contenido y marcar los dos no tiene sentido).
DUPLICADOS: tuple[tuple[str, str], ...] = (
    ("meteo_6_2", "meteo_8_1"),  # 0CS DL DM DH  →  56 DL DM DH
)


SYNOP_SECTIONS: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = _secciones_synop()


#: The oracle's row layout for the instrumentals card.
INSTRUMENT_ROWS: tuple[tuple[tuple[str, str], ...], ...] = (
    (
        ("ts", "Temp. Seca (Ts)"),
        ("th", "Temp. Húmeda (Th)"),
        ("punto_rocio", "Punto Rocío (Td)"),
        ("humedad_relativa", "Humedad Relativa (Hr)"),
    ),
    (
        ("pres_est", "Presión Estación (Pres_est)"),
        ("p3", "Presión 3h (P3)"),
        ("p24", "Presión 24h (P24)"),
        ("correc_alt", "Corrección por Altitud"),
    ),
    (
        ("t_max", "Temp. Máxima (Tx)"),
        ("t_min", "Temp. Mínima (Tn)"),
        ("t_max_24h", "Tx 24h"),
        ("t_min_24h", "Tn 24h"),
        ("ll", "Lluvia (LL)"),
        ("ll_24h", "Lluvia 24h (LL_24h)"),
    ),
    (
        ("pres_nmm", "Presión NMM"),
        ("tension_vapor", "Tensión Vapor"),
        ("diferencia", "Diferencia (Ts-Th)"),
        ("viento_dir", "Viento Dirección"),
        ("viento_vel", "Viento Velocidad"),
    ),
    (
        ("visibilidad", "Visibilidad (VV)"),
        ("tend_dif", "Tendencia Dif."),
        ("tend_car", "Tendencia Car"),
    ),
)

#: Field label -> the title the oracle prints. The observer is NOT a group: it
#: heads the SYNOP card on its own (owner round 31), because it is the datum the
#: auditor checks first.
FIELD_LABELS: dict[str, str] = {
    campo: title
    for _section, rows in SYNOP_SECTIONS
    for campo, title in rows
}
FIELD_LABELS.update(
    {campo: title for row in INSTRUMENT_ROWS for campo, title in row}
)
FIELD_LABELS["observador"] = "Nombre del Observador"

#: Derived values render read-only (recomputed by the service on load).
READONLY_FIELDS = frozenset(
    {"pres_nmm", "punto_rocio", "tension_vapor", "humedad_relativa", "diferencia"}
)

def _qss(plantilla: str) -> str:
    """Resuelve una plantilla QSS con la paleta del tema aplicado (S1)."""
    from string import Template

    from oms_ui import theme as _theme

    return Template(plantilla).substitute(_theme.palette_actual())

_PAGE_QSS = """
QWidget#auditPage { background-color: $superficie; }
QFrame#auditCard { background: $superficie; border: 1px solid $borde;
    border-radius: 0; }
QLabel#sectionTitle { color: $texto; font-size: 11px; font-weight: 600;
    background: transparent; border-bottom: 2px solid $rust; padding-bottom: 5px; }
QLabel#sectionHint { color: $tenue; font-size: 10px; font-weight: 600;
    }
QLabel#fieldLabel { color: $suave; font-size: 11px; font-weight: 600;
    background: transparent; }
QLabel#title { color: $texto; font-size: 34px; font-weight: 300; }
QLabel#pillOrange { background: $naranja; color: $superficie; font-weight: 600;
    font-size: 11px; border-radius: 0; padding: 4px 9px; }
QLabel#pillSlate { background: $borde; color: $texto; font-weight: 600;
    font-size: 11px; border-radius: 0; padding: 4px 9px; }
QLineEdit[state="plain"] { background: $superficie; border: 1px solid $borde;
    border-radius: 0; padding: 6px 8px; color: $texto; }
QLineEdit[state="mark"] { background: $error_suave; border: 2px solid $error;
    border-radius: 0; padding: 5px 7px; color: $error_fuerte; font-weight: 600; }
QLineEdit[state="fixed"] { background: $ok_fondo; border: 2px solid $ok;
    border-radius: 0; padding: 5px 7px; color: $ok_texto; font-weight: 600; }
QPushButton#hourActive { background: $rust; color: $sobre_acento; border: none;
    border-radius: 0; padding: 0 14px; font-weight: 600; }
QPushButton#hourIdle { background: $superficie; color: $texto; border: 1px solid $borde_input;
    border-radius: 0; padding: 0 12px; font-weight: 300; }
QPushButton#hourIdle:hover { background: $pestana; }
QPushButton#hourEmpty { background: $panel_alt; color: $borde_input; border: none;
    border-radius: 0; padding: 9px 14px; font-weight: 600; }
QPushButton#cliButton { background: $superficie; color: $texto;
    border: 1px solid $borde_input; border-radius: 0; padding: 0 8px;
    min-height: 30px; min-width: 0; font-weight: 600; font-size: 13px; }
QPushButton#cliButton:hover { background: $acento_fondo; color: $acento_texto;
    border-color: $acento; }
QPushButton#pendingButton { background: $naranja_fuerte; color: $sobre_acento; border: none;
    border-radius: 0; padding: 9px 16px; font-weight: 600; }
QPushButton#pendingButton:hover { background: $naranja; }
QPushButton#saveButton { background: $superficie; color: $texto; border: 1px solid $borde_input;
    border-radius: 0; padding: 9px 16px; font-weight: 600; }
QPushButton#saveButton:hover { border-color: $acento; color: $acento_texto; }
QPushButton#ghost { background: $superficie; color: $texto;
    border: 1px solid $borde_input; border-radius: 0; padding: 6px 12px; }
/* El viewport del scroll hereda el negro de la paleta por defecto: sin esto
   la tarjeta de marcas aparece como un rectángulo negro en tema oscuro. */
QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }
QPushButton#backButton { background: transparent; color: $suave;
    border: none; border-radius: 0; padding: 0; font-size: 20px; }
QPushButton#backButton:hover { background: $pestana; color: $texto; }
"""


def cli_reference_html(
    conn: sqlite3.Connection, station: str, fecha: str, module: str
) -> str:
    """The stored CLI sheet as an HTML table (oracle "CLI xxxx" reference)."""
    from oms_core.services import cli as cli_service

    block = cli_service.load_cli(conn, station, fecha, f"cli{module}")
    if not isinstance(block, dict) or not block:
        return "<p style='color:$suave_alt;'>Sin datos guardados para este CLI.</p>"
    rows = block.get("horas") if isinstance(block.get("horas"), dict) else block
    if not isinstance(rows, dict):
        return "<p style='color:$suave_alt;'>Formato de CLI no reconocido.</p>"
    columns: list[str] = []
    for row in rows.values():
        if isinstance(row, dict):
            for key, value in row.items():
                if value not in ("", None, False) and key not in columns:
                    columns.append(key)
    if not columns:
        return "<p style='color:$suave_alt;'>Sin datos guardados para este CLI.</p>"
    header = "".join(f"<th align='left'>{col}</th>" for col in columns)
    body = []
    for row_key in sorted(rows, key=lambda k: int(k) if str(k).isdigit() else 0):
        row = rows[row_key]
        if not isinstance(row, dict):
            continue
        cells = []
        for col in columns:
            value = row.get(col, "")
            if isinstance(value, dict):
                value = ", ".join(k for k, v in value.items() if v)
            cells.append(f"<td>{'' if value in (None, False) else value}</td>")
        body.append(f"<tr><td><b>{row_key}</b></td>{''.join(cells)}</tr>")
    return (
        "<table border='1' cellspacing='0' cellpadding='4' width='100%'>"
        f"<thead><tr><th>Fila</th>{header}</tr></thead>"
        f"<tbody>{''.join(body)}</tbody></table>"
    )


class CliPeekDialog(QDialog):
    """Read-only view of a stored CLI sheet."""

    def __init__(
        self,
        conn: sqlite3.Connection,
        station: str,
        fecha: str,
        module: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"CLI {module} — {station} · {fecha}")
        self.resize(780, 520)
        box = QVBoxLayout(self)
        viewer = QTextEdit()
        viewer.setReadOnly(True)
        viewer.setHtml(cli_reference_html(conn, station, fecha, module))
        box.addWidget(viewer)
        close = QPushButton("Cerrar")
        close.clicked.connect(self.accept)
        box.addWidget(close)


class MarkDialog(QDialog):
    """The oracle's MODAL 1: mark / edit / remove an error."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Opciones de Auditoría")
        self.setMinimumWidth(420)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        header = QLabel()
        header.setStyleSheet(_qss("background: $texto_alt; border-radius: 0;"))
        header_box = QVBoxLayout(header)
        header_box.setContentsMargins(14, 10, 14, 10)
        self.title_label = QLabel("")
        self.title_label.setStyleSheet(_qss(
            "color: $superficie; font-size: 16px; font-weight: 600;"
        ))
        header_box.addWidget(self.title_label)
        outer.addWidget(header)

        body = QWidget()
        form = QFormLayout(body)
        form.setContentsMargins(14, 12, 14, 12)
        self.current_label = QLabel("")
        self.current_label.setStyleSheet(_qss(
            "background: $panel_alt; border: 1px solid $borde; border-radius: 0;"
            "padding: 6px 8px; color: $texto;"
        ))
        form.addRow("Valor actual", self.current_label)
        self.type_combo = QComboBox()
        self.type_combo.addItems(ERROR_TYPES)
        form.addRow("Tipo de error", self.type_combo)
        self.group_label = QLabel("")
        form.addRow("Grupo del dato", self.group_label)
        self.note_edit = QTextEdit()
        self.note_edit.setMaximumHeight(80)
        form.addRow("Nota", self.note_edit)
        buttons = QHBoxLayout()
        # Un solo botón que alterna: marcar ↔ desmarcar (ON/OFF).
        self.save_button = QPushButton("Marcar")
        self.toggle_activo = False
        self.save_button.setStyleSheet(_qss(
            "background: $naranja_fuerte; color: $sobre_acento; border-radius: 0;"
            "padding: 8px 14px; font-weight: 600;"
        ))
        self.correction_button = QPushButton("Aplicar Corrección")
        self.correction_button.setStyleSheet(_qss(
            f"background: $ok_fondo; color: {EMERALD}; border: 1px solid $ok_borde;"
            "border-radius: 0; padding: 8px 14px; font-weight: 600;"
        ))
        self.remove_button = QPushButton("Quitar Marca")
        self.remove_button.hide()  # el ON/OFF lo reemplaza
        self.remove_button.setStyleSheet(_qss(
            "background: $error_suave; color: $error_fuerte; border: 1px solid $error_suave;"
            "border-radius: 0; padding: 8px 14px; font-weight: 600;"
        ))
        buttons.addWidget(self.save_button)
        buttons.addWidget(self.correction_button)
        form.addRow(buttons)
        outer.addWidget(body)


class CorrectionDialog(QDialog):
    """The oracle's MODAL 2: correction overlay."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Corrección Overlay")
        self.setMinimumWidth(420)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        header = QLabel()
        header.setStyleSheet(_qss(f"background: {EMERALD};"))
        header_box = QVBoxLayout(header)
        header_box.setContentsMargins(14, 10, 14, 10)
        pill = QLabel("CORRECCIÓN OVERLAY")
        pill.setStyleSheet(_qss(
            "background: $superficie; color: $ok_texto; border-radius: 0;"
            "padding: 1px 6px; font-size: 9px; font-weight: 600;"
        ))
        header_box.addWidget(pill, 0, Qt.AlignmentFlag.AlignLeft)
        self.title_label = QLabel("")
        self.title_label.setStyleSheet(_qss(
            "color: $superficie; font-size: 16px; font-weight: 600;"
        ))
        header_box.addWidget(self.title_label)
        outer.addWidget(header)

        body = QWidget()
        form = QFormLayout(body)
        form.setContentsMargins(14, 12, 14, 12)
        self.original_label = QLabel("")
        self.original_label.setStyleSheet(_qss(
            "background: $panel_alt; border: 1px solid $borde; border-radius: 0;"
            "padding: 6px 8px; color: $texto;"
        ))
        form.addRow("Valor original", self.original_label)
        self.value_edit = QLineEdit()
        form.addRow("Valor corregido", self.value_edit)
        self.justification_edit = QTextEdit()
        self.justification_edit.setMaximumHeight(70)
        form.addRow("Justificación", self.justification_edit)
        self.corrector_edit = QLineEdit()
        self.corrector_edit.setPlaceholderText("Quién corrige (corrector)")
        form.addRow("Corrector", self.corrector_edit)
        box = QDialogButtonBox()
        self.save_button = QPushButton("Aplicar Corrección")
        box.addButton(self.save_button, QDialogButtonBox.AcceptRole)
        form.addRow(box)
        outer.addWidget(body)


class AuditObservationPage(QWidget):
    """The oracle's audit sheet: sections, marks and the audit panel."""

    def __init__(
        self,
        conn: sqlite3.Connection,
        base_dir: str | Path,
        station: str,
        fecha: str,
        role: str = "admin",
        user_email: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.conn = conn
        self.base_dir = Path(base_dir)
        self.station = station
        self.fecha = fecha
        self.role = role
        self.user_email = user_email or "auditor@arca"
        self.denied = not access.can_access(role, "audit")

        # Arranca en la primera hora que esta estación realmente observa.
        self.horas_visibles = audit_service.horas_operadas(station)
        self.active_hour = self.horas_visibles[0]
        self.selected_campo: str | None = None
        self._data: dict | None = None
        #: Motivo por el que no se pudo abrir el día ('' cuando abrió bien).
        self._error_apertura: str = ""
        self.cells: dict[str, QLineEdit] = {}
        self.hour_buttons: dict[str, QPushButton] = {}
        self.hour_dots: dict[str, QLabel] = {}
        self.mark_blocks: list[QFrame] = []
        self.cli_buttons: dict[str, QPushButton] = {}

        self.setObjectName("auditPage")
        self.setStyleSheet(_qss(_PAGE_QSS))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(10)

        if self.denied:
            layout.addWidget(
                QLabel(
                    "Acceso denegado: la auditoría requiere rol admin o "
                    "control_calidad."
                )
            )
            self._denied_widgets()
            return

        self._build_header(layout)
        self._build_alert(layout)
        self._build_hours(layout)
        self._build_body(layout)
        self.status_label = QLabel("")
        self.status_label.setStyleSheet(_qss("color: $tenue; font-size: 11px;"))
        layout.addWidget(self.status_label)

        self.mark_dialog = MarkDialog(self)
        self.mark_dialog.save_button.clicked.connect(self._alternar_marca)
        self.mark_dialog.remove_button.clicked.connect(self.remove_mark)
        self.mark_dialog.correction_button.clicked.connect(self._open_correction)
        self.correction_dialog = CorrectionDialog(self)
        self.correction_dialog.save_button.clicked.connect(self.save_correction)
        self.cli_dialog: CliPeekDialog | None = None
        self._cli_views: dict[str, QWidget] = {}
        self._cli_vista: QWidget | None = None
        self._cli_dialog_layout: QVBoxLayout | None = None

        self.reload()

    # ---------------------------------------------------------------- header

    def _denied_widgets(self) -> None:
        self.back_button = QPushButton()
        self.close_button = QPushButton()
        self.state_label = QLabel("")
        self.marks_label = QLabel("")
        self.error_list = QWidget()
        self.export_button = QPushButton()
        self.to_correction_button = QPushButton()
        self.status_label = QLabel("")
        self.observer_banner = QLabel("")
        self.correction_dialog = CorrectionDialog(self)
        self.mark_dialog = MarkDialog(self)

    def _cerrar_dialogo(self) -> None:
        """El volver del sandbox: cierra la ventana de auditoria abierta."""
        from PySide6.QtWidgets import QDialog

        widget = self.parentWidget()
        while widget is not None and not isinstance(widget, QDialog):
            widget = widget.parentWidget()
        if widget is not None:
            widget.close()

    def _build_header(self, layout: QVBoxLayout) -> None:
        """Forma exacta del mockup: píldoras a la izquierda, tres botones y
        el estado a la derecha."""
        header = QHBoxLayout()
        left = QVBoxLayout()
        left.setSpacing(4)

        pills = QHBoxLayout()
        pills.setSpacing(6)
        station_pill = QLabel(f"ESTACIÓN {self.station}")
        station_pill.setObjectName("pillOrange")
        date_pill = QFrame()
        date_pill.setObjectName("pillSlate")
        date_row = QHBoxLayout(date_pill)
        date_row.setContentsMargins(6, 2, 8, 2)
        date_row.setSpacing(4)
        calendar_icon = QLabel()
        calendar_icon.setPixmap(
            lucide_icon("calendar", _qss("$texto"), 12).pixmap(12, 12)
        )
        year, month, day = self.fecha.split("-")
        self._fecha_corta = f"{day}/{month}/{year}"
        hora = getattr(self, "active_hour", "06Z")
        self.date_hour_label = QLabel(f"{self._fecha_corta} · {hora}")
        date_row.addWidget(calendar_icon)
        date_row.addWidget(self.date_hour_label)
        pills.addWidget(station_pill)
        pills.addWidget(date_pill)
        pills.addStretch(1)
        left.addLayout(pills)

        fila_titulo = QHBoxLayout()
        fila_titulo.setSpacing(12)
        self.audit_title = QLabel("Auditoría · Sinóptico")
        self.audit_title.setObjectName("title")
        fila_titulo.addWidget(self.audit_title)
        fila_titulo.addStretch(1)
        left.addLayout(fila_titulo)
        # La linea de conteos va bajo el titulo, como el detalle del sandbox.
        self.counts_label = QLabel("")
        self.counts_label.setStyleSheet(_qss(
            "color: $suave; font-size: 12px; background: transparent;"
        ))
        left.addWidget(self.counts_label)

        self.back_button = QPushButton("‹")
        self.back_button.setObjectName("backButton")
        self.back_button.setFixedSize(32, 32)
        self.back_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.back_button.setToolTip("Volver al calendario")
        self.back_button.clicked.connect(self._cerrar_dialogo)
        header.addWidget(self.back_button, 0, Qt.AlignmentFlag.AlignTop)
        header.addLayout(left, 1)

        right = QVBoxLayout()
        right.setSpacing(6)
        acciones = QHBoxLayout()
        acciones.setSpacing(6)
        from oms_ui.widgets import boton_cabecera

        self.pending_button = boton_cabecera(
            "Siguiente pendiente · 0", primario=True, rol="rust"
        )
        self.pending_button.setObjectName("pendingButton")
        self.pending_button.clicked.connect(self._siguiente_pendiente)
        acciones.addWidget(self.pending_button)
        self.export_button = boton_cabecera(
            "Guardar correcciones", primario=True, rol="rust"
        )
        self.export_button.setObjectName("saveButton")
        self.export_button.setIcon(
            lucide_icon("save", _qss("$sobre_acento"), 15)
        )
        self.export_button.clicked.connect(self.export_corrected)
        acciones.addWidget(self.export_button)
        self.close_button = boton_cabecera("Terminar auditoría")
        self.close_button.setObjectName("ghost")
        self.close_button.clicked.connect(self.toggle_audit_day)
        acciones.addWidget(self.close_button)
        right.addLayout(acciones)

        # El observador y el auditor se consultan, no se editan: una línea al
        # pie de los botones, como el subtítulo del mockup.
        fila_info = QHBoxLayout()
        fila_info.setSpacing(10)
        self.observer_label = QLabel("Observador: —")
        self.observer_label.setStyleSheet(_qss(
            "color: $suave_alt; font-size: 11px; font-weight: 600;"
            "background: transparent;"
        ))
        auditor_label = QLabel(f"Auditor: {self.user_email}")
        auditor_label.setStyleSheet(_qss(
            "color: $tenue; font-size: 11px; background: transparent;"
        ))
        fila_info.addStretch(1)
        fila_info.addWidget(self.observer_label)
        fila_info.addWidget(auditor_label)
        right.addLayout(fila_info)

        self.state_label = QLabel("")
        self.state_label.setStyleSheet(_qss("color: $suave_alt; font-size: 11px;"))
        self.state_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.cli_buttons: dict[str, QPushButton] = {}
        right.addWidget(self.state_label)

        header.addLayout(right, 0)
        layout.addLayout(header)

    def _build_alert(self, layout: QVBoxLayout) -> None:
        self.observer_banner = QLabel("")
        self.observer_banner.setWordWrap(True)
        self.observer_banner.setStyleSheet(_qss(
            "background: $error_suave; color: $error_fuerte; border: 1px solid $error_suave;"
            "border-radius: 0; padding: 10px 14px; font-size: 12px;"
        ))
        self.observer_banner.setVisible(False)
        layout.addWidget(self.observer_banner)

    def _build_hours(self, layout: QVBoxLayout) -> None:
        bar = QFrame()
        bar.setObjectName("auditCard")
        bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        bar.setObjectName("auditHoursBar")
        bar.setStyleSheet(
            "QFrame#auditHoursBar { background: transparent; border: none; }"
        )
        row = QHBoxLayout(bar)
        row.setContentsMargins(0, 2, 0, 6)
        row.setSpacing(6)
        # Una estación que abre a las 12Z no tiene casillas de 06Z/09Z: son
        # horas que no aplican, no casillas vacías con error.
        for hora in self.horas_visibles:
            holder = QWidget()
            holder.setObjectName("horaAuditCorr")
            holder.setStyleSheet(
                "QWidget#horaAuditCorr { background: transparent; border: none; }"
            )
            column = QVBoxLayout(holder)
            column.setContentsMargins(0, 0, 0, 0)
            column.setSpacing(3)
            dot = QLabel()
            dot.setFixedSize(6, 6)
            dot.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            dot.setStyleSheet(_qss(
                "background: transparent; border: 1px solid $borde;"
                "border-radius: 3px;"
            ))
            button = QPushButton(hora)
            button.setObjectName("hourIdle")
            button.setFixedHeight(30)
            button.setMinimumWidth(52)
            button.clicked.connect(lambda _=False, h=hora: self.set_hour(h))
            column.addWidget(button)
            column.addWidget(dot, 0, Qt.AlignmentFlag.AlignHCenter)
            self.hour_buttons[hora] = button
            self.hour_dots[hora] = dot
            row.addWidget(holder)
        row.addStretch(1)
        # Leyenda de estados del día, como el mockup.
        for estado, etiqueta in (
            ("$error", "marcado"), ("$ok", "corregido"), ("$borde", "limpio"),
        ):
            filete = QWidget()
            mini = QHBoxLayout(filete)
            mini.setContentsMargins(0, 0, 0, 0)
            mini.setSpacing(4)
            punto = QLabel()
            punto.setFixedSize(7, 7)
            punto.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            punto.setStyleSheet(_qss(f"background: {estado}; border-radius: 3px;"))
            texto = QLabel(etiqueta)
            texto.setStyleSheet(_qss(
                "color: $suave_alt; font-size: 10px; font-weight: 600;"
                "background: transparent;"
            ))
            mini.addWidget(punto)
            mini.addWidget(texto)
            row.addWidget(filete)
        layout.addWidget(bar)

    def _build_body(self, layout: QVBoxLayout) -> None:
        body = QHBoxLayout()
        body.setSpacing(12)

        left = QWidget()
        left_column = QVBoxLayout(left)
        left_column.setContentsMargins(0, 0, 0, 0)
        left_column.setSpacing(12)
        left_column.addWidget(self._synop_card())
        left_column.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(left)
        body.addWidget(scroll, 3)

        right = QVBoxLayout()
        right.setSpacing(12)
        right.addWidget(self._cli_card())
        right.addWidget(self._state_card())
        right.addWidget(self._marks_card(), 1)
        body.addLayout(right, 1)
        layout.addLayout(body, 1)

    def _card(self, title: str = "", hint: str = "") -> tuple[QFrame, QVBoxLayout]:
        card = QFrame()
        card.setObjectName("auditCard")
        column = QVBoxLayout(card)
        column.setContentsMargins(16, 12, 16, 14)
        column.setSpacing(10)
        if title:
            head = QHBoxLayout()
            label = QLabel(title)
            label.setObjectName("sectionTitle")
            head.addWidget(label, 1)
            if hint:
                hint_label = QLabel(hint.upper())
                hint_label.setObjectName("sectionHint")
                head.addWidget(hint_label, 0, Qt.AlignmentFlag.AlignVCenter)
            column.addLayout(head)
        return card, column

    def _field(self, campo: str, title: str) -> QWidget:
        holder = QWidget()
        holder.setObjectName("fieldHolder")
        holder.setStyleSheet(_qss("QWidget#fieldHolder { background: transparent; }"))
        column = QVBoxLayout(holder)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(3)
        label = QLabel(title)
        label.setObjectName("fieldLabel")
        label.setVisible(bool(title))
        cell = QLineEdit()
        cell.setProperty("state", "plain")
        cell.setReadOnly(campo not in READONLY_FIELDS)
        cell.setMinimumHeight(30)
        cell.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cell.setProperty("campo", campo)
        cell.setCursor(Qt.CursorShape.PointingHandCursor)
        cell.mousePressEvent = lambda event, c=campo: self.select_cell(c)
        column.addWidget(label)
        column.addWidget(cell)
        self.cells[campo] = cell
        return holder

    def _rows_grid(self, rows, columns: int = 4, rotulos: bool = True) -> QWidget:
        """A tidy grid: every row is a fixed number of equal columns.

        The oracle used per-row ``grid-cols-N`` counts (4, 7, 5...), which left
        the sheet ragged: fields of a 5-field row were narrower than the ones
        above them. Wrapping the same ORIGINAL ORDER into a constant column
        count keeps the sequence and makes the columns line up.
        """
        holder = QWidget()
        holder.setObjectName("rowsStrip")
        holder.setStyleSheet(_qss(
            "QWidget#rowsStrip, QWidget#rowsStrip > QWidget { background: transparent; }"
        ))
        grid = QGridLayout(holder)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(8 if not rotulos else 12)
        grid.setVerticalSpacing(8 if not rotulos else 10)
        index = 0
        for row in rows:
            for campo, title in row:
                if campo:
                    celda = self._field(campo, title if rotulos else "")
                else:
                    celda = QLineEdit()
                    celda.setReadOnly(True)
                    celda.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    celda.setStyleSheet(_qss(
                        "QLineEdit { background: $panel; border: 1px solid $borde;"
                        " border-radius: 0; padding: 0 6px; color: $suave; }"
                    ))
                grid.addWidget(celda, index // columns, index % columns)
                index += 1
        for column_index in range(columns):
            grid.setColumnStretch(column_index, 1)
        return holder

    def _synop_card(self) -> QFrame:
        """Copia 1:1 del grid del Sinóptico, en rust.

        Misma secuencia de bandas y mismas casillas que `SynopticPage`, con los
        campos de la observación (los dos módulos editan el mismo dato). Cambia
        solo el acento: azul oscuro → rust. Los estados de marca (rojo) y
        corrección (verde) se conservan porque cada casilla sigue saliendo de
        `self._field`.
        """
        card, column = self._card()
        column.addWidget(self._rotulo_seccion("SECCIONES SYNOP OMM"))

        observador_holder = self._field("__observador__", "Observador")
        observador = self.cells["__observador__"]
        observador.setObjectName("observerName")
        observador.setFixedWidth(260)
        observador.setStyleSheet(_qss(
            "QLineEdit#observerName { background: $superficie;"
            " border: 1px solid $borde_input;"
            " border-radius: 0; padding: 0 6px; color: $texto;"
            " font-size: 12px; font-weight: 600; }"
        ))
        column.addWidget(observador_holder)

        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(10)
        fila = [0]

        def banda(etiquetas: list[tuple[str, int]]) -> None:
            """Banda rust de 7 columnas con tramos, igual que el Sinóptico.

            Cada rótulo ocupa su tramo (``Fecha`` cruza 4), así la banda queda
            alineada con las casillas de abajo.
            """
            caja = QWidget()
            caja.setObjectName("bandaSinop")
            caja.setStyleSheet(_qss(
                "QWidget#bandaSinop { background: transparent; border: none; }"
            ))
            h = QGridLayout(caja)
            h.setContentsMargins(0, 0, 0, 0)
            h.setHorizontalSpacing(8)
            h.setVerticalSpacing(0)
            col = 0
            for texto, span in etiquetas:
                lbl = QLabel(texto)
                lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                lbl.setWordWrap(True)
                lbl.setStyleSheet(_qss(
                    "background: $rust; color: $sobre_acento;"
                    "font-size: 11px; font-weight: 600;"
                    "border: none; border-radius: 0; padding: 5px 0;"
                ))
                h.addWidget(lbl, 0, col, 1, span)
                col += span
            grid.addWidget(caja, fila[0], 0, 1, 7)
            fila[0] += 1

        def celdas(campos: list[str | None], textos: dict[int, str] | None = None,
                   spans: dict[int, int] | None = None) -> None:
            textos = textos or {}
            spans = spans or {}
            for col, campo in enumerate(campos):
                celda = (
                    self._campo_suelto(textos.get(col, "")) if not campo
                    else self._field(campo, "")
                )
                grid.addWidget(celda, fila[0], col, 1, spans.get(col, 1))
            fila[0] += 1

        banda([("MiMiMjMj", 1), ("YYGGIw", 1), ("IIiii", 1), ("Fecha", 4)])
        celdas([None, "meteo_2_1", None, None],
               textos={0: "AAXX", 2: self.station,
                       3: getattr(self, "_fecha_corta", self.fecha)},
               spans={3: 4})

        for etiquetas, campos in (
            (["IrIXHVV", "Nddff", "1snTTT", "2snTdTdTd", "4PPPP", "5aPPP",
              "7wwW1W2"],
             ["meteo_4_irixhvv", "meteo_4_1", "meteo_6_3", "meteo_6_4",
              None, None, "meteo_4_6"]),
            (["8NhCLCMCH", "333", "0CSDLDMDH", "1snTxTxTx", "2snTnTnTn",
              "3Ejjj", "5EEEjE"],
             ["meteo_6_0", None, "meteo_6_2", "meteo_6_5", "meteo_6_6",
              None, None]),
            (["5nFnFnFn", "56DLDMDH", "58/59P24P24P24", "6RRRtr",
              "7R24R24R24R24", "8NsChshs", "8NsChshs"],
             ["meteo_8_0", "meteo_8_1", None, "meteo_8_3", "meteo_8_4",
              "meteo_8_5", "meteo_8_6"]),
        ):
            banda([(e, 1) for e in etiquetas])
            celdas(campos, textos={5: "333"} if "333" in etiquetas else None)

        for etiquetas, campo_base in (
            (["8NsChshs", "8NsChshs"] + ["9SpSpSpSp"] * 5, 10),
            (["9SpSpSpSp"] * 7, 12),
            (["9SpSpSpSp"] * 7, 14),
        ):
            banda([(e, 1) for e in etiquetas])
            celdas([f"meteo_{campo_base}_{c}" for c in range(7)])

        banda([*[("9SpSpSpSp", 1)] * 5, ("555", 1), ("29UUU", 1)])
        celdas([f"meteo_16_{c}" for c in range(5)] + [None, None],
               textos={5: "555"})

        for col in range(7):
            grid.setColumnStretch(col, 1)
        column.addLayout(grid)

        # ---- Cálculos de Estación: la otra tarjeta del Sinóptico ----------
        # Misma disposición que el Sinóptico: encabezados de grupo con franja
        # corta y pares rótulo/campo en 7 columnas, pero con el rust del
        # módulo en lugar del azul oscuro. Las casillas siguen saliendo de
        # `_field`, así conservan marcas, correcciones y selección.
        calculos, col_calc = self._card()
        calc = QGridLayout()
        calc.setHorizontalSpacing(6)
        calc.setVerticalSpacing(8)
        for col in range(7):
            calc.setColumnStretch(col, 1)
        col_calc.addLayout(calc)

        def encabezado_calc(col: int, span: int, titulo: str) -> None:
            label = QLabel(titulo)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setWordWrap(True)
            label.setStyleSheet(_qss(
                "background: transparent; border: none; color: $texto;"
                "font-size: 13px; font-weight: 600;"
            ))
            ancho = QFontMetrics(label.font()).horizontalAdvance(titulo) + 4
            label.setFixedWidth(ancho)
            regla = Franja(_qss("$rust"), proporcion=1.0)
            regla.setFixedWidth(ancho)
            holder = QWidget()
            holder.setStyleSheet("background: transparent; border: none;")
            hl = QHBoxLayout(holder)
            hl.setContentsMargins(0, 0, 0, 0)
            hl.setSpacing(0)
            hl.addStretch(1)
            columna = QVBoxLayout()
            columna.setContentsMargins(0, 0, 0, 0)
            columna.setSpacing(2)
            columna.addWidget(label)
            columna.addWidget(regla)
            hl.addLayout(columna)
            hl.addStretch(1)
            calc.addWidget(holder, 0, col, 1, span)

        def clabel(row: int, col: int, texto: str) -> None:
            label = QLabel(texto)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setWordWrap(True)
            label.setStyleSheet(_qss(
                "background-color: $rust; color: $sobre_acento;"
                " font-weight: 600; font-size: 12px; padding: 4px 10px;"
                " border: none;"
            ))
            calc.addWidget(label, row, col)

        def cfield(row: int, col: int, campo: str) -> None:
            calc.addWidget(self._field(campo, ""), row, col)

        encabezado_calc(0, 2, "Cálculos de Estación")
        encabezado_calc(2, 1, "Presión de la Estación")
        encabezado_calc(3, 1, "P 3 Horas")
        encabezado_calc(4, 1, "P 24 Horas")
        encabezado_calc(5, 1, "Máx. / Mín.")
        encabezado_calc(6, 1, "Máx. / Mín. 24 H")

        # Columna izquierda: rótulo a la izquierda, campo a la derecha.
        for row, texto, campo in (
            (1, "Ts.", "ts"),
            (2, "Pr.", "punto_rocio"),
            (3, "Th.", "th"),
            (4, "Tv.", "tension_vapor"),
            (5, "Dif.", "diferencia"),
            (6, "Hr.", "humedad_relativa"),
        ):
            clabel(row, 0, texto)
            cfield(row, 1, campo)

        # Presión de la Estación: rótulo arriba, campo debajo (misma columna).
        for row, texto, campo in (
            (1, "Pres. Est.", "pres_est"),
            (3, "Correc. Alt.", "correc_alt"),
            (5, "Pres. NMM", "pres_nmm"),
            (7, "Tend. Car.", "tend_car"),
            (9, "Tend. Dif.", "tend_dif"),
        ):
            clabel(row, 2, texto)
            cfield(row + 1, 2, campo)

        # P 3 Horas y P 24 Horas: el campo editable. El servicio de auditoría
        # no calcula los derivados Let./Dif. que el Sinóptico sí muestra.
        clabel(1, 3, "P 3")
        cfield(2, 3, "p3")
        clabel(1, 4, "P 24")
        cfield(2, 4, "p24")

        # Máx./Mín. y su gemela de 24 h, con la lluvia en cada una.
        for col, filas in (
            (5, ((1, "T Máx.", "t_max"), (3, "T Mín.", "t_min"),
                 (5, "LL", "ll"))),
            (6, ((1, "T Máx. 24 H", "t_max_24h"),
                 (3, "T Mín. 24 H", "t_min_24h"),
                 (5, "LL 24 H", "ll_24h"))),
        ):
            for row, texto, campo in filas:
                clabel(row, col, texto)
                cfield(row + 1, col, campo)

        # Selector propio: un `background/border` suelto se hereda a los hijos
        # y les borra el borde de sus casillas (bug ya conocido).
        envoltorio = QWidget()
        envoltorio.setObjectName("hojaAuditoria")
        envoltorio.setStyleSheet(_qss(
            "QWidget#hojaAuditoria { background: transparent; border: none; }"
        ))
        v = QVBoxLayout(envoltorio)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(12)
        v.addWidget(card)
        v.addWidget(calculos)
        return envoltorio

    def _campo_suelto(self, texto: str) -> QLineEdit:
        """Casilla de solo lectura del grid (constantes y metadatos)."""
        celda = QLineEdit(texto)
        celda.setReadOnly(True)
        celda.setAlignment(Qt.AlignmentFlag.AlignCenter)
        celda.setStyleSheet(_qss(
            "QLineEdit { background: $panel; border: 1px solid $borde;"
            " border-radius: 0; padding: 0 6px; color: $suave; }"
        ))
        return celda

    def _rotulo_seccion(self, texto: str) -> QLabel:
        """Rótulo de sección de la hoja (filete rust), reutilizable."""
        rotulo = QLabel(texto)
        rotulo.setStyleSheet(_qss(
            "background: transparent; color: $texto; font-size: 11px;"
            "font-weight: 600;"
            "border-bottom: 2px solid $rust; padding-bottom: 5px;"
        ))
        return rotulo

    def _banda_campos(self, campos: list[tuple[str, str]]) -> QWidget:
        """Banda rust con el nombre de cada campo, alineada a 7 columnas."""
        banda = QWidget()
        banda.setStyleSheet("background: transparent; border: none;")
        bh = QHBoxLayout(banda)
        bh.setContentsMargins(0, 0, 0, 0)
        bh.setSpacing(8)
        for _campo, titulo_campo in campos:
            lbl = QLabel(titulo_campo)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setWordWrap(True)
            lbl.setStyleSheet(_qss(
                "background: $rust; color: $sobre_acento;"
                "font-size: 11px; font-weight: 600;"
                "border: none; border-radius: 0; padding: 5px 0;"
            ))
            bh.addWidget(lbl, 1)
        # Los campos que faltan hasta 7 quedan en blanco (misma grilla).
        for _ in range(7 - len(campos)):
            bh.addWidget(QWidget(), 1)
        return banda

    def _cli_card(self) -> QFrame:
        """Consulta de las vistas CLI, en su propia tarjeta."""
        card, column = self._card("Vistas CLI")
        fila = QHBoxLayout()
        fila.setSpacing(8)
        for module in ("3074", "4074", "5074"):
            button = QPushButton(f"CLI {module}")
            button.setObjectName("cliButton")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setToolTip(f"Abrir el CLI {module} del día")
            button.clicked.connect(
                lambda _=False, m=module: self.show_cli_reference(m)
            )
            fila.addWidget(button, 1)
            self.cli_buttons[module] = button
        column.addLayout(fila)
        return card

    def _state_card(self) -> QFrame:
        """Cola de pendientes (mockup): tres conteos con su píldora."""
        card, column = self._card("Cola de pendientes")
        self.marks_value = QLabel("0")
        self.corrections_value = QLabel("0")
        self.sin_revisar_value = QLabel("0")
        filas = (
            ("Marcas sin corregir", self.marks_value, "$error_suave", "$error_texto"),
            ("Correcciones por aprobar", self.corrections_value, "$ok_fondo", "$ok_texto"),
            ("Campos sin revisar", self.sin_revisar_value, "$panel", "$suave"),
        )
        for texto, valor, fondo, tinta in filas:
            fila = QWidget()
            renglon = QHBoxLayout(fila)
            renglon.setContentsMargins(0, 0, 0, 0)
            renglon.setSpacing(6)
            etiqueta = QLabel(texto)
            etiqueta.setStyleSheet(_qss(
                "color: $texto; font-size: 11px; font-weight: 600;"
                "background: transparent;"
            ))
            valor.setStyleSheet(_qss(
                f"background: {fondo}; color: {tinta}; border-radius: 0;"
                "padding: 1px 9px; font-size: 11px; font-weight: 600;"
            ))
            renglon.addWidget(etiqueta, 1)
            renglon.addWidget(valor)
            column.addWidget(fila)
        hint = QLabel("Click en un campo marca o corrige; la cola ordena el día.")
        hint.setWordWrap(True)
        hint.setStyleSheet(_qss("color: $tenue; font-size: 10px; background: transparent;"))
        column.addWidget(hint)
        return card

    def _marks_card(self) -> QFrame:
        card, column = self._card("Historial del campo")
        self.marks_label = QLabel("")
        self.marks_label.setStyleSheet(_qss("color: $tenue; font-size: 11px;"))
        column.addWidget(self.marks_label)
        self.marks_host = QWidget()
        self.marks_layout = QVBoxLayout(self.marks_host)
        self.marks_layout.setContentsMargins(0, 0, 0, 0)
        # Filas de lista: el aire lo da el padding de cada fila y su filete.
        self.marks_layout.setSpacing(0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(self.marks_host)
        column.addWidget(scroll, 1)
        self.to_correction_button = QPushButton("Aplicar Corrección")
        self.to_correction_button.setObjectName("ghost")
        self.to_correction_button.clicked.connect(self.open_correction_dialog)
        column.addWidget(self.to_correction_button)
        self.empty_marks = QLabel("Sin marcas de error registradas.")
        self.empty_marks.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_marks.setStyleSheet(_qss("color: $tenue; font-size: 11px;"))
        column.addWidget(self.empty_marks)
        self.error_list = self.marks_host  # name kept for callers/tests
        return card

    # ------------------------------------------------------------------ data

    def reload(self) -> None:
        self._refresh_audit_state()
        try:
            self._data = audit_service.load_observation_with_audit(
                self.conn, self.station, self.fecha
            )
        except audit_service.AuditError as exc:
            # El aviso va arriba, donde se mira, y no en el pie de 11 px: un
            # día que no se pudo abrir se leía como «no hay datos».
            self._error_apertura = str(exc)
            self.observer_banner.setText(f"No se pudo abrir el día: {exc}")
            self.observer_banner.setVisible(True)
            self.status_label.setText(str(exc))
            for button in self.hour_buttons.values():
                button.setEnabled(False)
            return
        self._error_apertura = ""
        self.observer_banner.setVisible(False)
        hours = [
            h
            for h in AUDIT_HOURS
            if isinstance(self._data["observation"].get(h), dict)
            and any(
                k not in ("station_id", "observador", "nombre_observador")
                for k in self._data["observation"][h]
            )
        ]
        for hora, button in self.hour_buttons.items():
            button.setEnabled(hora in hours)
        if self.active_hour not in hours:
            self.active_hour = hours[0] if hours else "06Z"
        self._refresh_grid()
        self._refresh_marks()

    def set_hour(self, hora: str) -> None:
        if hora in self.hour_buttons and not self.hour_buttons[hora].isEnabled():
            return
        self.active_hour = hora
        # La píldora de fecha muestra la hora activa, como el mockup.
        self.date_hour_label.setText(f"{self._fecha_corta} · {self.active_hour}")
        self._refresh_grid()

    def _hour_view(self) -> dict:
        if self._data is None:
            return {}
        view = self._data["observation"].get(self.active_hour)
        return view if isinstance(view, dict) else {}

    def _marks_for(self, hora: str, campo: str) -> dict | None:
        if self._data is None:
            return None
        for mark in self._data["error_marks"]:
            if mark["hora"] == hora and mark["campo"] == campo:
                return mark
        return None

    def _correction_for(self, hora: str, campo: str) -> dict | None:
        if self._data is None:
            return None
        for corr in self._data["corrections"]:
            if corr["hora"] == hora and corr["campo"] == campo:
                return corr
        return None

    def _refresh_grid(self) -> None:
        view = self._hour_view()
        for campo, cell in self.cells.items():
            value = view.get(campo, "")
            cell.setText("" if value is None else str(value))
            mark = self._marks_for(self.active_hour, campo)
            corr = self._correction_for(self.active_hour, campo)
            if mark is not None:
                state = "mark"
                tip = f"Error: {mark['tipo_error']}"
                if mark.get("nota"):
                    tip += f" — {mark['nota']}"
            elif corr is not None:
                state, tip = "fixed", f"Corregido: {corr['valor_corregido']}"
            else:
                state, tip = "plain", FIELD_LABELS.get(campo, campo)
            cell.setProperty("state", state)
            cell.setToolTip(tip)
            celda = self.cells.get(campo)
            if celda is not None:
                celda.setVisible(True)
            style = cell.style()
            style.unpolish(cell)
            style.polish(cell)
        self._aplicar_duplicados()
        self._refresh_hour_buttons()
        self._refresh_observer_alert()

    def _aplicar_duplicados(self) -> None:
        """Desactiva el campo repetido cuando el original ya trae dato."""
        vista = self._hour_view()
        for original, repetido in DUPLICADOS:
            primero = self.cells.get(original)
            segundo = self.cells.get(repetido)
            if primero is None or segundo is None:
                continue
            tiene = str(vista.get(original) or "").strip() not in ("", "9", "0")
            segundo.setEnabled(not tiene)
            segundo.setToolTip(
                f"Se completa en {FIELD_LABELS.get(original, original)}"
                if tiene else FIELD_LABELS.get(repetido, repetido)
            )

    def _refresh_hour_buttons(self) -> None:
        marks = self._data["error_marks"] if self._data else []
        corrections = self._data["corrections"] if self._data else []
        for hora, button in self.hour_buttons.items():
            active = hora == self.active_hour
            if not button.isEnabled():
                button.setObjectName("hourEmpty")
            elif active:
                button.setObjectName("hourActive")
            else:
                button.setObjectName("hourIdle")
            style = button.style()
            style.unpolish(button)
            style.polish(button)
            dot = self.hour_dots[hora]
            if any(m["hora"] == hora for m in marks):
                color = "$error"
            elif any(c["hora"] == hora for c in corrections):
                color = "$ok"
            else:
                color = "transparent"
            dot.setStyleSheet(_qss(f"background: {color}; border-radius: 3px;"))

    def _refresh_observer_alert(self) -> None:
        # Si el día no se pudo abrir, el aviso de error manda: el de observador
        # no tiene sentido sobre una grilla que no cargó y lo pisaba.
        if self._error_apertura:
            return
        view = self._hour_view()
        has_data = any(
            key not in ("station_id", "observador", "nombre_observador")
            and value not in ("", None)
            for key, value in view.items()
        )
        observer = str(view.get("observador") or "").strip()
        missing = has_data and not observer
        self.observer_label.setText(
            f"Observador: {observer or '—'}" + ("  ⚠ SIN NOMBRE" if missing else "")
        )
        celda = self.cells.get("__observador__")
        if celda is not None:
            celda.setText(observer or "")
        self.observer_label.setStyleSheet(_qss(
            "color: $error_fuerte; font-size: 11px; font-weight: 600;"
            if missing
            else "color: $suave_alt; font-size: 11px; font-weight: 600;"
        ))
        self.observer_banner.setText(
            "⚠ Observador no identificado\n"
            "Esta observación no registra el nombre del observador de turno. "
            "Según el protocolo, toda observación DEBE incluir la identificación "
            "del personal responsable. Se recomienda marcar este dato como error "
            'de tipo "Falta de datos".'
        )
        self.observer_banner.setVisible(missing)

    def _siguiente_pendiente(self) -> None:
        """Salta a la siguiente marca sin corregir, hora tras hora."""
        if not self._data:
            return
        pendientes = [
            (AUDIT_HOURS.index(m["hora"]), m["campo"])
            for m in self._data["error_marks"]
        ]
        pendientes.sort()
        if not pendientes:
            self.state_label.setText("Sin marcas pendientes: día limpio")
            return
        actual = None
        if self.selected_campo is not None:
            actual = (AUDIT_HOURS.index(self.active_hour), self.selected_campo)
        siguiente = next(
            ((h, c) for (h, c) in pendientes if (h, c) > actual) if actual else None,
            None,
        )
        hora, campo = siguiente or pendientes[0]  # vuelve al inicio al agotar
        self.set_hour(AUDIT_HOURS[hora])
        self.select_cell(campo)

    def _refresh_marks(self) -> None:
        for block in self.mark_blocks:
            block.setParent(None)
            block.deleteLater()
        self.mark_blocks = []
        if self._data is None:
            self.marks_label.setText("")
            return
        marks = self._data["error_marks"]
        corrections = self._data["corrections"]
        self.marks_value.setText(str(len(marks)))
        self.corrections_value.setText(str(len(corrections)))
        self.sin_revisar_value.setText(
            str(sum(
                1 for c, w in self.cells.items()
                if c != "__observador__" and w.property("state") == "plain"
            ))
        )
        self.pending_button.setText(f"Siguiente pendiente · {len(marks)}")
        self.counts_label.setText(
            f"{len(marks)} marcas sin corregir · "
            f"{len(corrections)} correcciones por aprobar · "
            f"{self.sin_revisar_value.text()} campos por revisar"
        )
        self.empty_marks.setVisible(not marks)
        self.marks_label.setText(
            f"{len(marks)} inconsistencia(s) · {len(corrections)} corrección(es)"
            if marks
            else ""
        )
        for mark in marks:
            self.marks_layout.addWidget(self._mark_block(mark))
        self.marks_layout.addStretch(1)

    def _mark_block(self, mark: dict) -> QFrame:
        """Fila del historial con la forma de lista de Windows: texto
        principal, metadatos y acción al extremo, separada por un filete
        inferior (sin tarjeta gris ni cita entre comillas)."""
        block = QFrame()
        block.setObjectName("markRow")
        block.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        block.setStyleSheet(_qss(
            "QFrame#markRow { background: $superficie; border: none;"
            " border-bottom: 1px solid $borde; border-radius: 0; }"
        ))
        corr = self._correction_for(mark["hora"], mark["campo"])
        row = QHBoxLayout(block)
        row.setContentsMargins(0, 9, 0, 9)
        row.setSpacing(8)

        dot = QLabel()
        dot.setFixedSize(7, 7)
        dot.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        dot.setStyleSheet(_qss(
            f"background: {'$ok' if corr is not None else '$error'};"
            " border: none; border-radius: 3px;"
        ))
        row.addWidget(
            dot, 0,
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft,
        )

        textos = QVBoxLayout()
        textos.setContentsMargins(0, 0, 0, 0)
        textos.setSpacing(2)
        title = QLabel(
            f"{mark['hora']} · {FIELD_LABELS.get(mark['campo'], mark['campo'])}"
        )
        title.setStyleSheet(_qss(
            "color: $texto; font-size: 13px; font-weight: 600;"
            " background: transparent; border: none;"
        ))
        textos.addWidget(title)

        tipo = str(mark.get("tipo_error") or "")
        autor = str(mark.get("marcado_por") or "").split("@")[0]
        meta_partes = [p for p in (tipo, f"Por: {autor}" if autor else "") if p]
        meta = QLabel(" · ".join(meta_partes))
        meta.setStyleSheet(_qss(
            "color: $suave; font-size: 11px; background: transparent;"
            " border: none;"
        ))
        textos.addWidget(meta)

        if mark.get("nota"):
            note = QLabel(str(mark["nota"]))
            note.setWordWrap(True)
            note.setStyleSheet(_qss(
                "color: $suave; font-size: 12px; background: transparent;"
                " border: none;"
            ))
            textos.addWidget(note)
        if corr is not None:
            corrected = QLabel(f"Corregido: {corr['valor_corregido']}")
            corrected.setStyleSheet(_qss(
                "color: $ok_texto; font-size: 12px; font-weight: 600;"
                " background: transparent; border: none;"
            ))
            textos.addWidget(corrected)
        row.addLayout(textos, 1)

        trash = QPushButton()
        trash.setFixedSize(24, 24)
        trash.setCursor(Qt.CursorShape.PointingHandCursor)
        trash.setIcon(lucide_icon("trash-2", _qss("$error"), 13))
        trash.setStyleSheet(_qss(
            "QPushButton { border: none; background: transparent; padding: 0;"
            " min-width: 0; }"
            "QPushButton:hover { background: $error_suave; }"
        ))
        trash.setToolTip("Eliminar marca")
        trash.clicked.connect(lambda _=False, mid=mark["id"]: self._remove_mark_id(mid))
        row.addWidget(
            trash, 0,
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight,
        )
        self.mark_blocks.append(block)
        return block

    # ----------------------------------------------------------------- flows

    def select_cell(self, campo: str) -> None:
        self.selected_campo = campo
        mark = self._marks_for(self.active_hour, campo)
        dialog = self.mark_dialog
        dialog.title_label.setText(
            f"{self.active_hour} · {FIELD_LABELS.get(campo, campo)}"
        )
        dialog.current_label.setText(str(self._hour_view().get(campo, "")))
        dialog.group_label.setText(dm.group_for_field(campo))
        if mark is not None:
            index = dialog.type_combo.findText(mark["tipo_error"])
            if index >= 0:
                dialog.type_combo.setCurrentIndex(index)
            dialog.note_edit.setPlainText(mark.get("nota") or "")
            dialog.save_button.setText("Desmarcar")
        else:
            dialog.type_combo.setCurrentIndex(0)
            dialog.note_edit.setPlainText("")
            dialog.save_button.setText("Marcar")
        dialog.show()

    def _open_correction(self) -> None:
        self.mark_dialog.hide()
        self.open_correction_dialog()

    def open_correction_dialog(self) -> None:
        campo = self.selected_campo
        if campo is None:
            self.status_label.setText("Elegí una celda primero.")
            return
        dialog = self.correction_dialog
        dialog.title_label.setText(
            f"{self.active_hour} · {FIELD_LABELS.get(campo, campo)}"
        )
        current = self._hour_view().get(campo, "")
        existing = self._correction_for(self.active_hour, campo)
        dialog.original_label.setText("" if current is None else str(current))
        dialog.value_edit.setText(
            existing["valor_corregido"]
            if existing
            else ("" if current is None else str(current))
        )
        dialog.justification_edit.setPlainText(
            existing["justificacion"] if existing else ""
        )
        dialog.corrector_edit.setText(self.user_email)
        dialog.show()

    def _alternar_marca(self) -> None:
        """ON/OFF: si el campo ya está marcado en esta hora, lo desmarca."""
        campo = self.selected_campo
        if campo is None:
            return
        if self._marks_for(self.active_hour, campo) is not None:
            self.remove_mark()
        else:
            self.save_mark()

    def save_mark(self) -> None:
        campo = self.selected_campo
        if campo is None:
            return
        try:
            audit_service.mark_error(
                self.conn,
                role=self.role,
                station_id=self.station,
                fecha=self.fecha,
                hora=self.active_hour,
                campo=campo,
                tipo_error=self.mark_dialog.type_combo.currentText(),
                marcado_por=self.user_email,
                nota=self.mark_dialog.note_edit.toPlainText() or None,
            )
        except _UI_ERRORS as exc:
            self.status_label.setText(str(exc))
            return
        # Se queda abierto: marcar es iterativo y cerrarlo obliga a reabrirlo.
        self.status_label.setText("Marca guardada.")
        self.reload()

    def remove_mark(self) -> None:
        campo = self.selected_campo
        mark = None if campo is None else self._marks_for(self.active_hour, campo)
        if mark is None:
            return
        self.mark_dialog.hide()
        self._remove_mark_id(mark["id"])

    def _remove_mark_id(self, mark_id: int) -> None:
        try:
            audit_service.unmark_error(self.conn, role=self.role, mark_id=mark_id)
        except _UI_ERRORS as exc:
            self.status_label.setText(str(exc))
            return
        self.status_label.setText("Marca quitada.")
        self.reload()

    def save_note(self) -> None:
        campo = self.selected_campo
        mark = None if campo is None else self._marks_for(self.active_hour, campo)
        if mark is None:
            self.status_label.setText("Elegí una celda marcada para anotarla.")
            return
        try:
            audit_service.update_mark_note(
                self.conn,
                role=self.role,
                mark_id=mark["id"],
                nota=self.mark_dialog.note_edit.toPlainText() or None,
            )
        except _UI_ERRORS as exc:
            self.status_label.setText(str(exc))
            return
        self.status_label.setText("Nota actualizada.")
        self.reload()

    def save_correction(self) -> None:
        """Propose + approve in one click (the oracle's single button)."""
        campo = self.selected_campo
        if campo is None:
            return
        current = self._hour_view().get(campo, "")
        try:
            correction = audit_service.propose_correction(
                self.conn,
                role=self.role,
                station_id=self.station,
                fecha=self.fecha,
                hora=self.active_hour,
                campo=campo,
                valor_original="" if current is None else str(current),
                valor_corregido=self.correction_dialog.value_edit.text(),
                justificacion=self.correction_dialog.justification_edit.toPlainText(),
                corregido_por=(
                    self.correction_dialog.corrector_edit.text().strip()
                    or self.user_email
                ),
            )
            audit_service.approve_correction(
                self.conn,
                role=self.role,
                correction_id=correction["id"],
                aprobado_por=self.user_email,
            )
        except _UI_ERRORS as exc:
            self.status_label.setText(str(exc))
            return
        self.correction_dialog.hide()
        self.status_label.setText("Corrección aplicada (overlay activo).")
        self.reload()

    def export_corrected(self) -> None:
        try:
            path = audit_service.export_corrected_json(
                self.conn, self.base_dir, self.station, self.fecha, role=self.role
            )
        except _UI_ERRORS as exc:
            self.status_label.setText(str(exc))
            return
        self.status_label.setText(f"Correcciones exportadas: {path}")

    def show_cli_reference(self, module: str) -> None:
        """Abre la hoja CLI real del día en una ventana de la auditoría.

        La ventana permite pasar entre los tres CLI y, desde las horas de
        observación, volver a la hoja en esa hora. El botón de volver es un
        solo símbolo '<' (el propio botón del CLI, sin texto adicional).
        """
        modulo = str(module).replace("cli", "")
        if self.cli_dialog is None:
            dialog = QDialog(self)
            box = QVBoxLayout(dialog)
            box.setContentsMargins(0, 0, 0, 0)
            box.setSpacing(0)
            self.cli_dialog = dialog
            self._cli_dialog_layout = box
            self._cli_views = {}
            self._cli_vista = None
            # Tamaño práctico: cabe en la pantalla del puesto. Sin esto el
            # mínimo de los botones del QDialog (min-width 96px) lo estiraba
            # a ~2039 px y dejaba los datos fuera de la pantalla.
            pantalla = self.screen().availableGeometry() if self.screen() else None
            ancho = 1500 if pantalla is None else min(1500, pantalla.width() - 80)
            alto = 900 if pantalla is None else min(900, pantalla.height() - 80)
            dialog.resize(max(ancho, 1100), max(alto, 640))
            self.cli_dialog.setWindowTitle(
                f"CLI {modulo} — {self.station} · {self.fecha}"
            )
        self._mostrar_cli_en_dialogo(modulo)
        self.cli_dialog.show()
        self.cli_dialog.raise_()
        self.cli_dialog.activateWindow()

    def _mostrar_cli_en_dialogo(self, module: str) -> None:
        modulo = str(module).replace("cli", "")
        if modulo not in ("3074", "4074", "5074") or self.cli_dialog is None:
            return
        box = self._cli_dialog_layout
        if self._cli_vista is not None:
            box.removeWidget(self._cli_vista)
            self._cli_vista.hide()
        vista = self._cli_views.get(modulo)
        if vista is None:
            from oms_ui.pages import cli3074, cli4074, cli5074

            clases = {
                "3074": cli3074.Cli3074View,
                "4074": cli4074.Cli4074View,
                "5074": cli5074.Cli5074View,
            }
            vista = clases[modulo](self.conn, station=self.station, fecha=self.fecha)
            vista.back_requested.connect(self._cerrar_dialogo_cli)
            vista.switch_requested.connect(self._mostrar_cli_en_dialogo)
            vista.synop_hour_requested.connect(self._ir_a_hora_de_auditoria)
            vista.back_button.setToolTip("Volver a la auditoría")
            self._cli_views[modulo] = vista
        box.addWidget(vista, 1)
        vista.show()
        self._cli_vista = vista
        self.cli_dialog.setWindowTitle(
            f"CLI {modulo} — {self.station} · {self.fecha}"
        )

    def _cerrar_dialogo_cli(self) -> None:
        if self.cli_dialog is not None:
            self.cli_dialog.close()

    def _ir_a_hora_de_auditoria(self, hora: str) -> None:
        """El botón de hora del CLI vuelve a la hoja de auditoría en esa hora."""
        if hora not in AUDIT_HOURS:
            return
        boton = self.hour_buttons.get(hora)
        self._cerrar_dialogo_cli()
        if boton is not None and not boton.isEnabled():
            self.status_label.setText(
                f"La hora {hora} no tiene observación guardada."
            )
            return
        self.set_hour(hora)

    # -------------------------------------------------------------- closure

    def toggle_audit_day(self) -> None:
        closed = audit_service.get_audit_day(
            self.conn, station_id=self.station, fecha=self.fecha
        )
        try:
            if closed is None:
                audit_service.close_audit_day(
                    self.conn,
                    role=self.role,
                    station_id=self.station,
                    fecha=self.fecha,
                    auditado_por=self.user_email,
                )
            else:
                audit_service.reopen_audit_day(
                    self.conn,
                    role=self.role,
                    station_id=self.station,
                    fecha=self.fecha,
                )
        except _UI_ERRORS as exc:
            self.state_label.setText(str(exc))
            return
        self._refresh_audit_state()

    def _refresh_audit_state(self) -> None:
        closed = audit_service.get_audit_day(
            self.conn, station_id=self.station, fecha=self.fecha
        )
        if closed is None:
            self.state_label.setText("Día sin terminar")
            self.close_button.setText("Terminar auditoría")
            return
        self.state_label.setText(
            f"Auditado por {closed['auditado_por']} · {closed['auditado_en']}"
        )
        self.close_button.setText("Reabrir auditoría")


__all__ = [
    "AuditObservationPage",
    "CliPeekDialog",
    "CorrectionDialog",
    "MarkDialog",
    "cli_reference_html",
]
