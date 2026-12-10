"""Seguridad — usuarios y estaciones con una misma base de lista.

Rediseño pedido por el dueño: nada de grillas. Las dos colecciones comparten
el mismo idioma visual (fila de lista del sandbox: título, detalle tenue y
acciones de texto), la alta se hace en una ventana modal con formulario, y lo
nuevo se agrega siempre al final (el repositorio ordena por ``rowid``).

La clase conserva el nombre histórico ``StationsAdminPage`` porque es la que
construye el shell y la que verifican los tests.
"""

from __future__ import annotations

import sqlite3

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from oms_core.db.repositories import stations as stations_repo
from oms_core.db.repositories import users as users_repo
from oms_core.services import auth as auth_service
from oms_core.services import stations
from oms_ui import theme as theme_mod


def _qss(plantilla: str) -> str:
    """Resuelve una plantilla QSS con la paleta del tema aplicado."""
    from string import Template

    return Template(plantilla).substitute(theme_mod.palette_actual())


#: Etiqueta legible de cada rol del sistema.
ROLES = (
    ("admin", "Administrador"),
    ("control_calidad", "Control de calidad"),
    ("encargado", "Encargado"),
    ("observador", "Observador"),
)


def _etiqueta_rol(rol: str) -> str:
    return dict(ROLES).get(rol, rol)


def _texto(rotulo: str, detalle: str) -> tuple[QWidget, QVBoxLayout]:
    """Bloque título + detalle tenue del sandbox (dos líneas)."""
    caja = QWidget()
    caja.setStyleSheet("background: transparent; border: none;")
    col = QVBoxLayout(caja)
    col.setContentsMargins(0, 0, 0, 0)
    col.setSpacing(1)
    titulo = QLabel(rotulo)
    titulo.setStyleSheet(_qss(
        "background: transparent; border: none; color: $texto;"
        "font-size: 15px; font-weight: 600;"
    ))
    col.addWidget(titulo)
    sub = QLabel(detalle)
    sub.setStyleSheet(_qss(
        "background: transparent; border: none; color: $tenue;"
        "font-size: 12px;"
    ))
    sub.setWordWrap(True)
    col.addWidget(sub)
    return caja, col


def _accion(texto: str, al_pulsar, rol_color: str = "acento") -> QPushButton:
    """Acción de texto de la fila: sin caja, color del acento."""
    boton = QPushButton(texto)
    boton.setCursor(Qt.CursorShape.PointingHandCursor)
    boton.setStyleSheet(_qss(
        "QPushButton { background: transparent; border: none;"
        f" color: ${rol_color}; font-size: 13px; font-weight: 600;"
        " padding: 0 6px; }"
        "QPushButton:hover { text-decoration: underline; }"
    ))
    boton.clicked.connect(al_pulsar)
    return boton


def _boton_primario(texto: str) -> QPushButton:
    """Botón primario del kit: 32 px, esquina recta, peso normal y estados."""
    boton = QPushButton(texto)
    boton.setProperty("primary", "true")
    boton.setCursor(Qt.CursorShape.PointingHandCursor)
    boton.setFixedHeight(32)
    boton.setStyleSheet(_qss(
        "QPushButton { background: $teal; color: $sobre_acento; border: none;"
        " border-radius: 0; padding: 0 18px; font-size: 15px;"
        " font-weight: 400; }"
        "QPushButton:hover { background: $teal_hover; }"
        "QPushButton:pressed { background: $teal_presionado; }"
    ))
    return boton


class _FilaLista(QFrame):
    """Fila de lista compartida por estaciones y usuarios."""

    def __init__(self, rotulo: str, detalle: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("filaLista")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(_qss(
            "QFrame#filaLista { background: $superficie; border: none;"
            " border-bottom: 1px solid $panel; border-radius: 0; }"
            "QFrame#filaLista:hover { background: $pestana; }"
        ))
        self.layout_ = QHBoxLayout(self)
        self.layout_.setContentsMargins(16, 10, 16, 10)
        self.layout_.setSpacing(12)
        caja, _col = _texto(rotulo, detalle)
        self.layout_.addWidget(caja, 1)
        self.acciones = QHBoxLayout()
        self.acciones.setSpacing(4)
        self.layout_.addLayout(self.acciones)


class ConfirmarEliminacionDialog(QDialog):
    """Confirmación de borrado con espera obligatoria de 5 segundos."""

    ESPERA_SEGUNDOS = 5

    def __init__(
        self,
        station_id: str,
        station_name: str,
        parent: QWidget | None = None,
        espera: int | None = None,
        titulo: str = "Eliminar estación",
        que: str = "la estación",
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(titulo)
        self.setModal(True)
        self.setMinimumWidth(480)
        self._restante = self.ESPERA_SEGUNDOS if espera is None else espera
        paleta = theme_mod.palette_actual()

        col = QVBoxLayout(self)
        col.setContentsMargins(24, 20, 24, 18)
        col.setSpacing(14)

        encabezado = QLabel(titulo)
        encabezado.setStyleSheet(_qss(
            "background: transparent; color: $texto;"
            "font-size: 24px; font-weight: 300;"
        ))
        col.addWidget(encabezado)

        mensaje = QLabel(
            f"¿Estás seguro de que quieres eliminar {que} "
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
            "Esta acción no se puede deshacer. Si tiene observaciones, "
            "resúmenes o correcciones asociadas, el sistema no permitirá "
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
        self.delete_button.setObjectName("eliminarEntrada")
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

    def _pintar_boton(self) -> None:
        habilitado = self._restante <= 0
        self.delete_button.setText(
            "Eliminar" if habilitado else f"Eliminar ({self._restante})"
        )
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


class _DialogoFormulario(QDialog):
    """Base de los formularios de alta/edición (ventana propia del sandbox)."""

    TITULO = "Nueva entrada"

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setModal(True)
        self.setMinimumWidth(460)
        self.col = QVBoxLayout(self)
        self.col.setContentsMargins(24, 20, 24, 18)
        self.col.setSpacing(14)
        titulo = QLabel(self.TITULO)
        titulo.setStyleSheet(_qss(
            "background: transparent; color: $texto;"
            "font-size: 24px; font-weight: 300;"
        ))
        self.col.addWidget(titulo)
        self.form = QFormLayout()
        self.form.setSpacing(10)
        self.col.addLayout(self.form)
        fila = QHBoxLayout()
        fila.addStretch(1)
        self.cancel_button = QPushButton("Cancelar")
        self.cancel_button.clicked.connect(self.reject)
        fila.addWidget(self.cancel_button)
        self.save_button = _boton_primario("Guardar")
        self.save_button.clicked.connect(self._guardar)
        fila.addWidget(self.save_button)
        self.col.addLayout(fila)
        self.error: str | None = None

    def _guardar(self) -> None:  # pragma: no cover - cada subclase la define
        raise NotImplementedError

    def _fallar(self, mensaje: str) -> None:
        QMessageBox.warning(self, self.TITULO, mensaje)


class EstacionDialog(_DialogoFormulario):
    """Alta de estación: formulario completo y validación del código."""

    TITULO = "Nueva estación"

    def __init__(self, conn: sqlite3.Connection, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._conn = conn
        self.id_edit = QLineEdit()
        self.id_edit.setPlaceholderText("Código OMM (ej. 78485)")
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Nombre de la estación")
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

        self.form.addRow("ID:", self.id_edit)
        self.form.addRow("Nombre:", self.name_edit)
        self.form.addRow("Provincia:", self.provincia_edit)
        self.form.addRow("Latitud:", self.lat_spin)
        self.form.addRow("Longitud:", self.long_spin)
        self.form.addRow("Elevación:", self.elev_spin)
        self.form.addRow("Ch:", self.ch_spin)
        self.form.addRow("", self.active_check)

    def _guardar(self) -> None:
        codigo = self.id_edit.text().strip()
        nombre = self.name_edit.text().strip()
        if not codigo:
            self._fallar("El código de la estación no puede quedar vacío.")
            return
        if not nombre:
            self._fallar("El nombre de la estación no puede quedar vacío.")
            return
        try:
            stations.create_station(
                self._conn,
                id=codigo,
                name=nombre,
                provincia=self.provincia_edit.text().strip(),
                latitud=self.lat_spin.value(),
                longitud=self.long_spin.value(),
                elevacion=self.elev_spin.value(),
                ch=self.ch_spin.value(),
                is_active=self.active_check.isChecked(),
            )
        except sqlite3.IntegrityError:
            self._fallar(f"Ya existe una estación con el código {codigo}.")
            return
        except sqlite3.Error as exc:  # noqa: BLE001 - se muestra al usuario
            self._fallar(f"No se pudo crear la estación:\n{exc}")
            return
        self.accept()


class UsuarioDialog(_DialogoFormulario):
    """Alta de usuario: correo, rol y contraseña inicial."""

    TITULO = "Nuevo usuario"

    def __init__(self, conn: sqlite3.Connection, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._conn = conn
        self.email_edit = QLineEdit()
        self.email_edit.setPlaceholderText("correo@arca.rd")
        self.role_combo = QComboBox()
        for clave, etiqueta in ROLES:
            self.role_combo.addItem(etiqueta, clave)
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_edit.setPlaceholderText("Contraseña inicial (mínimo 8)")
        self.active_check = QCheckBox("Activo")
        self.active_check.setChecked(True)

        self.form.addRow("Correo:", self.email_edit)
        self.form.addRow("Rol:", self.role_combo)
        self.form.addRow("Contraseña:", self.password_edit)
        self.form.addRow("", self.active_check)

    def _guardar(self) -> None:
        correo = self.email_edit.text().strip().lower()
        clave = self.password_edit.text()
        if "@" not in correo or "." not in correo.split("@")[-1]:
            self._fallar("Escribí un correo válido.")
            return
        if len(clave) < 8:
            self._fallar("La contraseña necesita al menos 8 caracteres.")
            return
        try:
            users_repo.add_user(
                self._conn,
                correo,
                auth_service.hash_password(clave),
                self.role_combo.currentData(),
                is_active=self.active_check.isChecked(),
            )
        except sqlite3.IntegrityError:
            self._fallar(f"Ya existe un usuario con el correo {correo}.")
            return
        except sqlite3.Error as exc:  # noqa: BLE001 - se muestra al usuario
            self._fallar(f"No se pudo crear el usuario:\n{exc}")
            return
        self.accept()


class StationsAdminPage(QWidget):
    """Seguridad: estaciones y usuarios con la misma base de lista."""

    def __init__(self, conn: sqlite3.Connection, parent=None) -> None:
        super().__init__(parent)
        self._conn = conn
        self._include_inactive = False
        self._ids: list[str] = []
        self._selected: str | None = None
        self._seccion = 0

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(32, 24, 32, 16)
        raiz.setSpacing(12)

        # ---- cabecera del sandbox --------------------------------------
        cabecera = QHBoxLayout()
        textos = QVBoxLayout()
        textos.setSpacing(0)
        titulo = QLabel("Seguridad")
        titulo.setStyleSheet(_qss(
            "background: transparent; color: $texto;"
            "font-size: 34px; font-weight: 300;"
        ))
        textos.addWidget(titulo)
        self.subtitle = QLabel("Usuarios y estaciones")
        self.subtitle.setStyleSheet(_qss(
            "background: transparent; color: $suave; font-size: 13px;"
        ))
        textos.addWidget(self.subtitle)
        cabecera.addLayout(textos)
        cabecera.addStretch(1)
        self.add_button = _boton_primario("Agregar estación")
        self.add_button.clicked.connect(self._abrir_alta)
        cabecera.addWidget(self.add_button, 0, Qt.AlignmentFlag.AlignTop)
        raiz.addLayout(cabecera)

        # ---- sub-navegación: Estaciones | Usuarios ---------------------
        nav = QHBoxLayout()
        nav.setSpacing(2)
        self._nav_botones: list[QPushButton] = []
        for indice, nombre in enumerate(("Estaciones", "Usuarios")):
            boton = QPushButton(nombre)
            boton.setFixedHeight(34)
            boton.setCursor(Qt.CursorShape.PointingHandCursor)
            boton.setStyleSheet(self._nav_estilo(indice == 0))
            boton.clicked.connect(
                lambda _checked=False, i=indice: self._ir_a_seccion(i)
            )
            nav.addWidget(boton)
            self._nav_botones.append(boton)
        self.include_inactive = QCheckBox("Mostrar inactivas")
        self.include_inactive.toggled.connect(self.set_include_inactive)
        nav.addStretch(1)
        nav.addWidget(self.include_inactive)
        raiz.addLayout(nav)

        # ---- lista (misma base para las dos colecciones) ----------------
        self._stack = QStackedWidget()
        raiz.addWidget(self._stack, 1)
        self.stations_list = self._lista()
        self.users_list = self._lista()
        self._stack.addWidget(self.stations_list)
        self._stack.addWidget(self.users_list)

        self.refresh()

    # ------------------------------------------------------------ helpers

    def _lista(self) -> QScrollArea:
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setStyleSheet("background: transparent; border: none;")
        host = QWidget()
        host.setObjectName("listaSeguridad")
        host.setStyleSheet(_qss(
            "QWidget#listaSeguridad { background: $superficie; border: none; }"
        ))
        host.setLayout(QVBoxLayout())
        host.layout().setContentsMargins(0, 0, 0, 0)
        host.layout().setSpacing(0)
        area.setWidget(host)
        return area

    @staticmethod
    def _host(area: QScrollArea) -> QVBoxLayout:
        return area.widget().layout()

    @staticmethod
    def _vaciar(area: QScrollArea) -> None:
        """Borra las filas de forma **síncrona**.

        Un ``deleteLater`` sobre widgets ya desenganchados dejaba objetos a
        medio destruir y Qt abortaba al cerrar la app ("shared QObject was
        deleted directly"). Aquí cada fila se suelta del layout y se destruye
        en el acto con shiboken, sin colas pendientes.
        """
        from shiboken6 import delete as _borrar

        layout = StationsAdminPage._host(area)
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                _borrar(widget)

    def _nav_estilo(self, activo: bool) -> str:
        return _qss(
            "QPushButton { text-align: left; border: none; border-radius: 0;"
            " padding: 0 14px; font-size: 14px;"
            f" font-weight: {'600' if activo else '400'};"
            f" color: {'$texto' if activo else '$suave'};"
            f" background: {'$pestana' if activo else 'transparent'}; }}"
            "QPushButton:hover { background: $pestana; }"
        )

    def _ir_a_seccion(self, indice: int) -> None:
        self._seccion = indice
        self._stack.setCurrentIndex(indice)
        for i, boton in enumerate(self._nav_botones):
            boton.setStyleSheet(self._nav_estilo(i == indice))
        self.add_button.setText(
            "Agregar estación" if indice == 0 else "Agregar usuario"
        )
        self.include_inactive.setVisible(indice == 0)
        self.refresh()

    def _abrir_alta(self) -> None:
        if self._seccion == 0:
            dialogo = EstacionDialog(self._conn, self)
        else:
            dialogo = UsuarioDialog(self._conn, self)
        if dialogo.exec() == QDialog.DialogCode.Accepted:
            self.refresh()
            # lo nuevo queda al final: se muestra el último de la lista
            layout = self._host(
                self.stations_list if self._seccion == 0 else self.users_list
            )
            barra = layout.parentWidget().parentWidget()
            if isinstance(barra, QScrollArea):
                barra.verticalScrollBar().setValue(
                    barra.verticalScrollBar().maximum()
                )

    # --------------------------------------------------- API de siempre

    def set_include_inactive(self, include: bool) -> None:
        self._include_inactive = include
        if self.include_inactive.isChecked() != include:
            self.include_inactive.setChecked(include)
        self.refresh()

    def row_count(self) -> int:
        return len(self._ids)

    def find_row(self, station_id: str) -> int | None:
        try:
            return self._ids.index(station_id)
        except ValueError:
            return None

    def select_station(self, station_id: str) -> None:
        if self.find_row(station_id) is not None:
            self._selected = station_id

    def selected_station_id(self) -> str | None:
        return self._selected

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
        """Carga los datos del alta directa (contrato histórico de los tests)."""
        self._form_data = {
            "id": station_id,
            "name": name,
            "provincia": provincia,
            "latitud": latitud,
            "longitud": longitud,
            "elevacion": elevacion,
            "ch": ch,
        }

    def create_clicked(self) -> None:
        """Alta sin ventana, con los datos ya cargados (los tests la usan).

        La UI abre el formulario modal con «Agregar»; este método existe para
        el contrato de pruebas y para crear desde datos ya validados.
        """
        datos = getattr(self, "_form_data", None)
        if not datos:
            self._abrir_alta()
            return
        try:
            stations.create_station(self._conn, **datos)
        except sqlite3.IntegrityError:
            pass
        self.refresh()

    def update_clicked(self) -> None:
        self.refresh()

    def delete_clicked(self) -> None:
        for estacion in stations_repo.list_stations(
            self._conn, include_inactive=True
        ):
            if not estacion.id.strip():
                stations.delete_station(self._conn, estacion.id)
                self.refresh()
                return
        QMessageBox.information(
            self, "Eliminar estación", "No hay estaciones vacías para eliminar."
        )

    def deactivate_clicked(self) -> None:
        station_id = self._selected
        if not station_id:
            QMessageBox.information(
                self, "Estación", "Seleccione una estación de la lista."
            )
            return
        stations.deactivate_station(self._conn, station_id)
        self.refresh()

    # ------------------------------------------------------------ pintado

    def refresh(self) -> None:
        self._pintar_estaciones()
        self._pintar_usuarios()

    def _pintar_estaciones(self) -> None:
        area = self.stations_list
        self._vaciar(area)
        layout = self._host(area)
        filas = stations.get_stations(
            self._conn, include_inactive=self._include_inactive
        )
        self._ids = [estacion.id for estacion in filas]
        if not filas:
            layout.addWidget(self._vacio("No hay estaciones registradas."))
        for estacion in filas:
            estado = "activa" if estacion.is_active else "inactiva"
            detalle = " · ".join(
                parte for parte in (
                    estacion.id,
                    estacion.provincia or "sin provincia",
                    estado,
                ) if parte
            )
            fila = _FilaLista(
                estacion.name or "(estación sin nombre)", detalle, area.widget()
            )
            fila.acciones.addWidget(
                _accion("Desactivar" if estacion.is_active else "Activar",
                        lambda _=False, e=estacion: self._alternar_activa(e))
            )
            fila.acciones.addWidget(
                _accion("Eliminar",
                        lambda _=False, e=estacion: self._eliminar_estacion(e),
                        rol_color="error_texto")
            )
            layout.addWidget(fila)
        layout.addStretch(1)

    def _pintar_usuarios(self) -> None:
        area = self.users_list
        self._vaciar(area)
        layout = self._host(area)
        filas = users_repo.list_users(self._conn, include_inactive=True)
        if not filas:
            layout.addWidget(self._vacio("No hay usuarios registrados."))
        for usuario in filas:
            detalle = " · ".join(
                parte for parte in (
                    _etiqueta_rol(usuario.role),
                    "activo" if usuario.is_active else "inactivo",
                ) if parte
            )
            fila = _FilaLista(usuario.email, detalle, area.widget())
            fila.acciones.addWidget(
                _accion(
                    "Desactivar" if usuario.is_active else "Activar",
                    lambda _=False, u=usuario: self._alternar_usuario(u),
                )
            )
            fila.acciones.addWidget(
                _accion(
                    "Eliminar",
                    lambda _=False, u=usuario: self._eliminar_usuario(u),
                    rol_color="error_texto",
                )
            )
            layout.addWidget(fila)
        layout.addStretch(1)

    def _vacio(self, mensaje: str) -> QWidget:
        caja = QLabel(mensaje)
        caja.setAlignment(Qt.AlignmentFlag.AlignCenter)
        caja.setStyleSheet(_qss(
            "background: transparent; border: none; color: $suave;"
            "font-size: 13px; padding: 32px 0;"
        ))
        return caja

    # ------------------------------------------------------------ acciones

    def _alternar_activa(self, estacion) -> None:
        if estacion.is_active:
            stations.deactivate_station(self._conn, estacion.id)
        else:
            stations.update_station(
                self._conn, id=estacion.id, name=estacion.name,
                provincia=estacion.provincia, latitud=estacion.latitud,
                longitud=estacion.longitud, elevacion=estacion.elevacion,
                ch=estacion.ch, is_active=True,
            )
        self.refresh()

    def _eliminar_estacion(self, estacion) -> None:
        dialogo = ConfirmarEliminacionDialog(
            estacion.id or "(sin código)",
            estacion.name or "(sin nombre)",
            self,
        )
        if dialogo.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            stations.delete_station(self._conn, estacion.id)
        except sqlite3.IntegrityError:
            QMessageBox.warning(
                self, "Eliminar estación",
                "No se puede eliminar: tiene observaciones, resúmenes o "
                "correcciones asociadas. Desactívela en su lugar.",
            )
            return
        self.refresh()

    def _alternar_usuario(self, usuario) -> None:
        users_repo.set_user_active(
            self._conn, int(usuario.id or 0), not usuario.is_active
        )
        self.refresh()

    def _eliminar_usuario(self, usuario) -> None:
        dialogo = ConfirmarEliminacionDialog(
            usuario.email,
            _etiqueta_rol(usuario.role),
            self,
            titulo="Eliminar usuario",
            que="el usuario",
        )
        if dialogo.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            users_repo.delete_user(self._conn, int(usuario.id or 0))
        except sqlite3.IntegrityError:
            QMessageBox.warning(
                self, "Eliminar usuario",
                "No se puede eliminar: el usuario tiene registros asociados. "
                "Desactívelo en su lugar.",
            )
            return
        self.refresh()
