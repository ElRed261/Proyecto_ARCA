"""StationsAdminPage — station management for the Seguridad page (PRD F3).

Table of stations plus a small form to create/edit and a deactivate button
(soft delete). Wired directly to ``oms_core.services.stations``.
"""

from __future__ import annotations

import sqlite3

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from oms_core.db.repositories import stations as stations_repo
from oms_core.services import stations
from oms_ui import theme as theme_mod


def _qss(plantilla: str) -> str:
    """Resuelve una plantilla QSS con la paleta del tema aplicado."""
    from string import Template

    return Template(plantilla).substitute(theme_mod.palette_actual())


class ConfirmarEliminacionDialog(QDialog):
    """Confirmación de borrado de una estación, con espera obligatoria.

    El botón Eliminar arranca deshabilitado y una cuenta de ``ESPERA_SEGUNDOS``
    lo habilita: el borrado de una estación es irreversible y el dueño pidió
    que no se pueda hacer de un clic. El código y el nombre van en rojo para
    que se lea qué se está borrando.
    """

    ESPERA_SEGUNDOS = 5

    def __init__(
        self,
        station_id: str,
        station_name: str,
        parent: QWidget | None = None,
        espera: int | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Eliminar estación")
        self.setModal(True)
        self.setMinimumWidth(480)
        self._restante = self.ESPERA_SEGUNDOS if espera is None else espera
        paleta = theme_mod.palette_actual()

        col = QVBoxLayout(self)
        col.setContentsMargins(24, 20, 24, 18)
        col.setSpacing(14)

        titulo = QLabel("Eliminar estación")
        titulo.setStyleSheet(_qss(
            "background: transparent; color: $texto;"
            "font-size: 24px; font-weight: 300;"
        ))
        col.addWidget(titulo)

        mensaje = QLabel(
            "¿Estás seguro de que quieres eliminar la estación "
            f"<b style='color:{paleta['error_texto']}'>{station_id}</b>"
            " — "
            f"<b style='color:{paleta['error_texto']}'>{station_name}</b>?"
        )
        mensaje.setTextFormat(Qt.TextFormat.RichText)
        mensaje.setWordWrap(True)
        mensaje.setStyleSheet(_qss(
            "background: transparent; color: $texto; font-size: 15px;"
        ))
        col.addWidget(mensaje)

        aviso = QLabel(
            "Esta acción no se puede deshacer. Si la estación tiene "
            "observaciones o resúmenes guardados, el sistema no permitirá "
            "eliminarla."
        )
        aviso.setWordWrap(True)
        aviso.setStyleSheet(_qss(
            "background: transparent; color: $suave; font-size: 12px;"
        ))
        col.addWidget(aviso)
        col.addSpacing(4)

        fila = QHBoxLayout()
        fila.setSpacing(8)
        fila.addStretch(1)
        self.cancel_button = QPushButton("Cancelar")
        self.cancel_button.clicked.connect(self.reject)
        fila.addWidget(self.cancel_button)

        self.delete_button = QPushButton()
        self.delete_button.setObjectName("eliminarEstacion")
        self.delete_button.setEnabled(self._restante <= 0)
        self.delete_button.clicked.connect(self.accept)
        fila.addWidget(self.delete_button)
        col.addLayout(fila)
        self._pintar_boton()

        self._timer: QTimer | None = None
        if self._restante > 0:
            self._timer = QTimer(self)
            self._timer.setInterval(1000)
            self._timer.timeout.connect(self._tick)
            self._timer.start()

    # ---------------------------------------------------------------- cuenta

    def _pintar_boton(self) -> None:
        habilitado = self._restante <= 0
        texto = "Eliminar" if habilitado else f"Eliminar ({self._restante})"
        self.delete_button.setText(texto)
        self.delete_button.setEnabled(habilitado)
        self.delete_button.setStyleSheet(_qss(
            "QPushButton { background: $error_fuerte; color: $sobre_acento;"
            " border: none; border-radius: 0; padding: 0 18px;"
            " min-height: 32px; font-size: 13px; font-weight: 600; }"
            "QPushButton:hover { background: $error; }"
            "QPushButton:disabled { background: $borde; color: $tenue; }"
        ))

    def _tick(self) -> None:
        self._restante = max(0, self._restante - 1)
        self._pintar_boton()
        if self._restante <= 0 and self._timer is not None:
            self._timer.stop()

    @property
    def segundos_restantes(self) -> int:
        return self._restante

_COLUMNS = ("ID", "Nombre", "Provincia", "Latitud", "Longitud", "Elevación", "Ch", "Activa")


class StationsAdminPage(QWidget):
    def __init__(self, conn: sqlite3.Connection, parent=None) -> None:
        super().__init__(parent)
        self._conn = conn
        self._include_inactive = False

        self.table = QTableWidget(0, len(_COLUMNS))
        self.table.setHorizontalHeaderLabels(_COLUMNS)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self._on_selection)

        self.id_edit = QLineEdit()
        self.name_edit = QLineEdit()
        self.provincia_edit = QLineEdit()
        self.lat_spin = QDoubleSpinBox()
        self.long_spin = QDoubleSpinBox()
        self.elev_spin = QDoubleSpinBox()
        self.ch_spin = QDoubleSpinBox()
        for spin in (self.lat_spin, self.long_spin, self.elev_spin, self.ch_spin):
            spin.setRange(-1000.0, 10000.0)
            spin.setDecimals(4)
        self.active_check = QCheckBox("Activa")
        self.active_check.setChecked(True)

        form = QFormLayout()
        form.addRow("ID:", self.id_edit)
        form.addRow("Nombre:", self.name_edit)
        form.addRow("Provincia:", self.provincia_edit)
        form.addRow("Latitud:", self.lat_spin)
        form.addRow("Longitud:", self.long_spin)
        form.addRow("Elevación:", self.elev_spin)
        form.addRow("Ch:", self.ch_spin)
        form.addRow("", self.active_check)

        self.create_button = QPushButton("Crear")
        self.update_button = QPushButton("Guardar cambios")
        self.deactivate_button = QPushButton("Desactivar")
        self.delete_button = QPushButton("Eliminar…")
        self.delete_button.setToolTip(
            "Eliminar la estación seleccionada (pide confirmación)"
        )
        self.create_button.clicked.connect(self.create_clicked)
        self.update_button.clicked.connect(self.update_clicked)
        self.deactivate_button.clicked.connect(self.deactivate_clicked)
        self.delete_button.clicked.connect(self.delete_clicked)

        buttons = QHBoxLayout()
        buttons.addWidget(self.create_button)
        buttons.addWidget(self.update_button)
        buttons.addWidget(self.deactivate_button)
        buttons.addWidget(self.delete_button)

        layout = QVBoxLayout(self)
        layout.addWidget(self.table)
        layout.addLayout(form)
        layout.addLayout(buttons)

        self.refresh()

    # ------------------------------------------------------------ helpers

    def set_include_inactive(self, include: bool) -> None:
        self._include_inactive = include
        self.refresh()

    def row_count(self) -> int:
        return self.table.rowCount()

    def find_row(self, station_id: str) -> int | None:
        for row in range(self.table.rowCount()):
            if self.table.item(row, 0).text() == station_id:
                return row
        return None

    def set_form(
        self,
        station_id: str,
        name: str,
        provincia: str,
        latitud: float,
        longitud: float,
        elevacion: float,
        ch: float,
    ) -> None:
        self.id_edit.setText(station_id)
        self.name_edit.setText(name)
        self.provincia_edit.setText(provincia)
        self.lat_spin.setValue(latitud)
        self.long_spin.setValue(longitud)
        self.elev_spin.setValue(elevacion)
        self.ch_spin.setValue(ch)

    def select_station(self, station_id: str) -> None:
        row = self.find_row(station_id)
        if row is not None:
            self.table.selectRow(row)

    def selected_station_id(self) -> str | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        return self.table.item(row, 0).text()

    def _on_selection(self) -> None:
        station_id = self.selected_station_id()
        if not station_id:
            return
        station = stations_repo.get_station(self._conn, station_id)
        if station is not None:
            self.set_form(
                station.id,
                station.name,
                station.provincia,
                station.latitud,
                station.longitud,
                station.elevacion,
                station.ch,
            )
            self.active_check.setChecked(station.is_active)

    def _form_fields(self) -> dict:
        return {
            "name": self.name_edit.text(),
            "provincia": self.provincia_edit.text(),
            "latitud": self.lat_spin.value(),
            "longitud": self.long_spin.value(),
            "elevacion": self.elev_spin.value(),
            "ch": self.ch_spin.value(),
            "is_active": self.active_check.isChecked(),
        }

    # ------------------------------------------------------------ actions

    def refresh(self) -> None:
        rows = stations.get_stations(self._conn, include_inactive=self._include_inactive)
        self.table.setRowCount(len(rows))
        for row, station in enumerate(rows):
            values = (
                station.id,
                station.name,
                station.provincia,
                station.latitud,
                station.longitud,
                station.elevacion,
                station.ch,
                "Sí" if station.is_active else "No",
            )
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))

    def create_clicked(self) -> None:
        try:
            stations.create_station(self._conn, id=self.id_edit.text().strip(), **self._form_fields())
        except sqlite3.IntegrityError as exc:
            QMessageBox.warning(self, "Estación", f"No se pudo crear la estación:\n{exc}")
            return
        self.refresh()

    def update_clicked(self) -> None:
        try:
            stations.update_station(self._conn, id=self.id_edit.text().strip(), **self._form_fields())
        except sqlite3.Error as exc:
            QMessageBox.warning(self, "Estación", f"No se pudo actualizar la estación:\n{exc}")
            return
        self.refresh()

    def delete_clicked(self) -> None:
        """Borra la estación elegida tras la confirmación con espera."""
        station_id = self.selected_station_id()
        if not station_id:
            QMessageBox.information(
                self, "Eliminar estación",
                "Seleccione en la tabla la estación que quiere eliminar.",
            )
            return
        estacion = stations_repo.get_station(self._conn, station_id)
        nombre = estacion.name if estacion is not None else station_id
        dialogo = ConfirmarEliminacionDialog(station_id, nombre, self)
        if dialogo.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            stations.delete_station(self._conn, station_id)
        except sqlite3.IntegrityError:
            QMessageBox.warning(
                self, "Eliminar estación",
                "No se puede eliminar: la estación tiene observaciones, "
                "resúmenes o correcciones asociadas. Desactívela en su lugar.",
            )
            return
        self.refresh()

    def deactivate_clicked(self) -> None:
        station_id = self.selected_station_id()
        if not station_id:
            QMessageBox.information(self, "Estación", "Seleccione una estación de la tabla.")
            return
        stations.deactivate_station(self._conn, station_id)
        self.refresh()
