"""Capa v5 — Windows 10, con los valores medidos del kit de Justinmind.

Única fuente de valores: `sandbox_ui/win10.py`. Esta hoja no inventa un color,
un tamaño ni un peso: los toma de ahí.

Fuente visual: `/home/stward/Descargas/Guias` (12 láminas + `Guia.md`).
Contrato: `.agents/skills/oms-linea-grafica/SKILL.md`.

Lo que define el look de Windows 10 y no de web:
- peso **Light (300)** en el cuerpo; Semibold sólo en Title y título de lista
- botón con borde de **2 px `#7a7a7a`** y campo con **1 px `#ababab`**
- negro puro `#000000` como texto principal
- esquina recta (radio 0) en todo, salvo radios y el interruptor
- **un** acento `#1974d5`; el gris hace el resto
"""

from __future__ import annotations

from string import Template

from oms_ui import theme

from sandbox_ui import indicadores, win10

PLANTILLA = """
/* ==== tipografía ===================================================== */
* {
    font-family: $familia;
}
QWidget {
    background-color: $fondo;
    color: $texto;
    font-size: ${base}px;
    font-weight: $base_peso;
}
QMainWindow { background-color: $escritorio; }
QDialog, QScrollArea, QStackedWidget { background-color: $fondo; }

/* La hoja base de oms_ui pinta TODO QWidget con el gris del escritorio: eso
   hace que cada QLabel tape el fondo de la fila que lo contiene. */
QLabel { background: transparent; border: none; }
QCheckBox, QRadioButton {
    background: transparent;
    border: none;
    color: $texto;
    font-size: ${base}px;
    font-weight: $base_peso;
}

/* ==== cabecera de vista: Subheader 34 px Light, **integrada** =========
   No es una franja: es texto sobre el mismo blanco de la página. Sin fondo
   propio, sin alto fijo y sin borde inferior. */
QLabel#titulo {
    font-size: ${subheader}px;
    font-weight: $subheader_peso;
    color: $texto;
}
QLabel#subtitulo {
    font-size: ${caption_alt}px;
    font-weight: $caption_alt_peso;
    color: $medio;
}

/* ==== botones ======================================================== */
/* Botón estándar del kit: 121x32, fondo #cccccc, borde 2 px #7a7a7a. */
QPushButton {
    background-color: $boton;
    border: 2px solid $borde_boton;
    border-radius: 0;
    padding: 0 18px;
    min-height: 28px;
    max-height: ${boton_alto}px;
    font-size: ${base}px;
    font-weight: $base_peso;
    color: $texto;
}
QPushButton:hover {
    background-color: $boton_hover;
    border-color: $borde_boton_hover;
}
QPushButton:pressed {
    background-color: $boton;
    border-color: $borde_boton_presionado;
}
QPushButton:focus { outline: none; }
QPushButton:checked {
    background-color: $pestana;
    border-color: $borde_boton_presionado;
}
QPushButton:disabled {
    background-color: $boton;
    border: none;
    color: $deshabilitado;
    font-weight: $light;
}

/* Botón primario del kit: acento, sin borde. */
QPushButton#primario {
    background-color: $acento;
    border: none;
    color: #ffffff;
    font-weight: $base_peso;
}
QPushButton#primario:hover { background-color: $acento_hover; }
QPushButton#primario:pressed { background-color: $acento_presionado; }
QPushButton#primario:disabled {
    background-color: $boton;
    border: none;
    color: $deshabilitado;
}

/* Los diálogos usan el botón plano del kit (Guías 2 y 3): sin borde. */
QDialog QPushButton, QMessageBox QPushButton {
    background-color: $boton;
    border: none;
    min-width: 96px;
    padding: 0 20px;
}
QDialog QPushButton:hover, QMessageBox QPushButton:hover {
    background-color: $boton_hover;
}

/* ==== campos ========================================================= */
/* TextBox del kit: 296x32, fondo blanco, borde 1 px #ababab.
   En foco el borde se vuelve acento y crece a 2 px (Guía 6). */
QLineEdit, QPlainTextEdit, QTextEdit, QSpinBox, QDateEdit, QDoubleSpinBox {
    background-color: $superficie;
    border: 1px solid $borde_campo;
    border-radius: 0;
    padding: 0 8px;
    margin: 0;
    min-height: 28px;
    max-height: ${campo_alto}px;
    font-size: ${base}px;
    font-weight: $base_peso;
    color: $texto;
    selection-background-color: $acento;
    selection-color: #ffffff;
}
QPlainTextEdit, QTextEdit { max-height: 100000px; padding: 4px 8px; }
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus,
QSpinBox:focus, QDateEdit:focus, QDoubleSpinBox:focus {
    border: 2px solid $acento;
    padding: 0 7px;
}
QLineEdit:disabled, QPlainTextEdit:disabled, QSpinBox:disabled {
    background-color: $fondo;
    color: $deshabilitado;
    border-color: $borde;
}
QLineEdit[readOnly="true"] {
    background-color: $fondo;
    color: $texto;
}

/* ==== combo box: 193x32, borde 2 px #999999 =========================== */
QComboBox {
    background-color: $superficie;
    border: 2px solid $borde_combo;
    border-radius: 0;
    padding: 0 8px;
    min-height: 28px;
    max-height: ${combo_alto}px;
    font-size: ${base}px;
    font-weight: $base_peso;
    color: $texto;
}
QComboBox:focus { border-color: $acento; }
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: center right;
    width: 28px;
    border: none;
    background: transparent;
}
QComboBox::down-arrow { image: url($chevron); width: 12px; height: 8px; }
QComboBox QAbstractItemView {
    background-color: $superficie;
    border: 1px solid $borde_combo;
    outline: none;
    font-size: ${base}px;
    font-weight: $base_peso;
    color: $texto;
    selection-background-color: $pestana;
    selection-color: $texto;
}
QComboBox QAbstractItemView::item { min-height: 44px; padding-left: 12px; }
QComboBox QAbstractItemView::item:hover { background-color: $seleccion; }

QSpinBox::up-button, QDateEdit::up-button,
QDoubleSpinBox::up-button {
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 20px;
    border: none;
    border-left: 1px solid $borde_campo;
    background: $pestana;
}
QSpinBox::down-button, QDateEdit::down-button,
QDoubleSpinBox::down-button {
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    width: 20px;
    border: none;
    border-left: 1px solid $borde_campo;
    border-top: 1px solid $borde_campo;
    background: $pestana;
}
QSpinBox::up-arrow, QDateEdit::up-arrow,
QDoubleSpinBox::up-arrow { image: url($chevron_arriba); width: 8px; height: 6px; }
QSpinBox::down-arrow, QDateEdit::down-arrow,
QDoubleSpinBox::down-arrow { image: url($chevron); width: 8px; height: 6px; }

/* ==== check box y radio button: 20x20 (kit) ========================== */
QCheckBox::indicator, QRadioButton::indicator {
    width: ${checkbox}px;
    height: ${checkbox}px;
}
QCheckBox { spacing: 8px; }
QRadioButton { spacing: 8px; }
QCheckBox:focus, QRadioButton:focus { outline: none; }
QCheckBox::indicator { image: url($check_off); }
QCheckBox::indicator:checked { image: url($check_on); }
QCheckBox::indicator:disabled { image: url($check_off); }
QRadioButton::indicator { image: url($radio_off); }
QRadioButton::indicator:checked { image: url($radio_on); }
QRadioButton::indicator:disabled { image: url($radio_off); }

/* ==== barra de progreso: 4 px, sin radio (kit) ======================= */
QProgressBar {
    background-color: $pestana;
    border: none;
    border-radius: 0;
    min-height: ${progreso_alto}px;
    max-height: ${progreso_alto}px;
    text-align: center;
    color: transparent;
}
QProgressBar::chunk { background-color: $acento; border-radius: 0; }

/* ==== paneles y listas =============================================== */
QFrame#card { background-color: $superficie; border: none; }
QFrame#tile {
    background-color: $tile;
    border: none;
}
QFrame#tile:hover { background-color: $tile_hover; }

QTableView, QTreeView, QListView {
    background-color: $superficie;
    border: none;
    gridline-color: $borde;
    selection-background-color: $seleccion;
    selection-color: $texto;
    alternate-background-color: $superficie;
    font-size: ${base}px;
    font-weight: $base_peso;
}
QHeaderView::section {
    background-color: $superficie;
    border: none;
    border-bottom: 1px solid $borde;
    padding: 6px 8px;
    font-size: ${caption_alt}px;
    font-weight: $caption_alt_peso;
    color: $medio;
}
QTableView::item { padding: 6px 8px; }
QTableView::item:selected { background-color: $seleccion; color: $texto; }
QTableCornerButton::section { background: $superficie; border: none; }

/* ==== pestañas del kit: fondo #e6e6e6, texto 12 px #5d5d5d =========== */
QTabBar::tab {
    background: $pestana;
    border: none;
    padding: 8px 14px;
    font-size: ${caption}px;
    font-weight: $light;
    color: $pestana_texto;
}
QTabBar::tab:selected { background: $superficie; color: $texto; }

/* ==== pivot del kit: 24 px Light, sin fondo ni subrayado ============= */
QLabel#pivot {
    font-size: ${pivot}px;
    font-weight: $pivot_peso;
    color: $tenue;
    background: transparent;
    padding: 4px 0;
}
QLabel#pivotActivo {
    font-size: ${pivot}px;
    font-weight: $pivot_peso;
    color: $texto;
    background: transparent;
    padding: 4px 0;
}

/* ==== hipervínculo del kit =========================================== */
QLabel#hipervinculo {
    color: $acento;
    font-size: ${base}px;
    font-weight: $base_peso;
    text-decoration: underline;
    background: transparent;
}

/* ==== escalas tipográficas con nombre ================================ */
QLabel#header { font-size: ${header}px; font-weight: $header_peso; }
QLabel#subheader { font-size: ${subheader}px; font-weight: $subheader_peso; }
QLabel#title { font-size: ${title}px; font-weight: $title_peso; }
QLabel#subtitulo { font-size: ${subtitulo}px; font-weight: $subtitulo_peso; }
QLabel#base { font-size: ${base}px; font-weight: $base_peso; }
QLabel#baseAlt { font-size: ${base_alt}px; font-weight: $base_alt_peso; }
QLabel#caption { font-size: ${caption}px; font-weight: $caption_peso; color: $medio; }
QLabel#captionAlt { font-size: ${caption_alt}px; font-weight: $caption_alt_peso; color: $medio; }

/* ==== barra de comandos del kit: icono + rótulo, sin caja ============ */
QToolButton#comando {
    background: transparent;
    border: none;
    border-radius: 0;
    padding: 4px 8px;
    font-size: ${caption}px;
    font-weight: $light;
    color: $texto;
}
QToolButton#comando:hover { background: $pestana; }
QToolButton#comando:pressed { background: $borde; }

/* ==== menú contextual del kit ======================================== */
QMenu {
    background-color: $menu;
    border: 1px solid $menu_borde;
    padding: 2px;
}
QMenu::item {
    padding: 6px 24px 6px 12px;
    min-height: 20px;
    font-size: ${base}px;
    font-weight: $base_peso;
    color: $texto;
}
QMenu::item:selected { background-color: $menu_hover; color: $texto; }
QMenu::separator { height: 1px; background: $borde; margin: 4px 8px; }

/* ==== scrollbars de Windows: finas, grises, sin radio ================ */
QScrollBar:vertical {
    background: $barra;
    border: none;
    width: 12px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: $pulgar;
    min-height: 32px;
    border-radius: 0;
}
QScrollBar::handle:vertical:hover { background: $pulgar_hover; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
    background: none;
    border: none;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: none;
    border: none;
}
QScrollBar:horizontal {
    background: $barra;
    border: none;
    height: 12px;
    margin: 0;
}
QScrollBar::handle:horizontal {
    background: $pulgar;
    min-width: 32px;
    border-radius: 0;
}
QScrollBar::handle:horizontal:hover { background: $pulgar_hover; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
    background: none;
    border: none;
}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: none;
    border: none;
}

/* ==== cromo ========================================================== */
QStatusBar {
    background-color: $superficie;
    border-top: 1px solid $borde;
    font-size: ${caption}px;
    font-weight: $light;
    color: $tenue;
}
QToolTip {
    background-color: $superficie;
    color: $texto;
    border: 1px solid $menu_borde;
    padding: 4px 8px;
    font-size: ${caption}px;
    font-weight: $light;
}
QSplitter::handle { background: $borde; }
"""


def _paleta(tema: str | None) -> dict[str, str]:
    """Todos los valores de la hoja: tokens del kit + escala tipográfica."""
    oscuro = win10.es_oscuro(tema)
    pal = dict(theme.palette(tema))
    pal.update(win10.paleta(oscuro))

    # escala tipográfica: cada rol aporta tamaño y peso
    for rol, (tam, peso) in win10.TIPOS.items():
        pal[rol] = str(tam)
        pal[f"{rol}_peso"] = str(peso)

    pal["light"] = str(win10.LIGHT)
    # medidas
    for clave, valor in win10.MEDIDAS.items():
        pal[clave] = str(valor)
    # indicadores que QSS no sabe dibujar
    pal["check_off"] = indicadores.casilla(False, oscuro)
    pal["check_on"] = indicadores.casilla(True, oscuro)
    pal["radio_off"] = indicadores.opcion(False, oscuro)
    pal["radio_on"] = indicadores.opcion(True, oscuro)
    pal["chevron"] = indicadores.chevron(oscuro)
    pal["chevron_arriba"] = indicadores.chevron(oscuro, arriba=True)
    return pal


def hoja_v5(tema: str | None = None) -> str:
    """Hoja de estilo de la capa Windows 10, con los valores del kit."""
    return Template(PLANTILLA).substitute(_paleta(tema))


def tokens_win10(tema: str | None = None) -> dict[str, str]:
    """Tokens resueltos para usarlos desde Python (gráficas, PDF, iconos)."""
    return _paleta(tema)


def oscuro(tema: str | None = None) -> bool:
    return win10.es_oscuro(tema)
