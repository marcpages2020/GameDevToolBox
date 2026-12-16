"""Shared look and feel for the Game Dev Toolbox launcher and every script.

Usage from any tool window:

    import theme

    app = QApplication(sys.argv)
    theme.apply(app)

    header = theme.Header("My Tool", "What it does in one line.")
    run = theme.button("Run", "primary")

Scripts in the ``Scripts`` folder import this module through
``theme.py`` living in the repository root (see ``_bootstrap`` in each script).
"""

import tempfile
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

# --------------------------------------------------------------------------
# Design tokens
# --------------------------------------------------------------------------

COLORS = {
    "background": "#14161f",
    "surface": "#1c1f2b",
    "surface_alt": "#242836",
    "surface_hover": "#2b2f3f",
    "border": "#323648",
    "border_strong": "#424760",
    "text": "#e7e9ee",
    "text_muted": "#9da4b5",
    "text_faint": "#6b7184",
    "primary": "#6c63ff",
    "primary_hover": "#8179ff",
    "primary_pressed": "#5148c7",
    "selected": "#3d36a8",
    "success": "#3ccf91",
    "warning": "#f2b84b",
    "danger": "#ef5f6b",
    "danger_hover": "#f47a84",
    "danger_pressed": "#c94450",
}

FONT_FAMILY = "Segoe UI"
MONO_FAMILY = "Cascadia Mono, Consolas, monospace"
FONT_SIZE_PT = 10

RADIUS = 8
SPACING = 12
MARGIN = 24


_ICONS = {
    "chevron_right": "M6 4 L10 8 L6 12",
    "chevron_down": "M4 6 L8 10 L12 6",
    "check": "M3.5 8.5 L6.5 11.5 L12.5 4.5",
}


def _icon_path(name, color=None):
    """Write a small themed SVG icon to a temp folder and return its path for stylesheets."""
    color = color or COLORS["text_muted"]
    folder = Path(tempfile.gettempdir()) / "gamedevtoolbox_icons"
    folder.mkdir(exist_ok=True)
    path = folder / f"{name}_{color.lstrip('#')}.svg"
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16">'
        f'<path d="{_ICONS[name]}" fill="none" stroke="{color}" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    )
    if not path.exists() or path.read_text(encoding="utf-8") != svg:
        path.write_text(svg, encoding="utf-8")
    return path.as_posix()


def stylesheet():
    c = COLORS
    return f"""
        /* ---------- base ---------- */
        QWidget {{
            color: {c["text"]};
            font-family: "{FONT_FAMILY}";
            font-size: {FONT_SIZE_PT}pt;
        }}
        QToolTip {{
            background: {c["surface_alt"]};
            color: {c["text"]};
            border: 1px solid {c["border"]};
            padding: 6px 8px;
        }}

        /* ---------- typography ---------- */
        QLabel#title {{
            font-size: 20pt;
            font-weight: 700;
            color: #ffffff;
        }}
        QLabel#subtitle {{
            color: {c["text_muted"]};
        }}
        QLabel#sectionTitle {{
            font-size: 9pt;
            font-weight: 700;
            color: {c["text_muted"]};
            letter-spacing: 1px;
        }}
        QLabel#hint {{
            color: {c["text_faint"]};
            font-size: 9pt;
        }}
        QLabel#itemTitle {{
            font-weight: 600;
            background: transparent;
        }}
        QLabel#itemDescription {{
            color: {c["text_muted"]};
            font-size: 9pt;
            background: transparent;
        }}

        /* ---------- containers ---------- */
        QFrame#card {{
            background: {c["surface"]};
            border: 1px solid {c["border"]};
            border-radius: {RADIUS + 2}px;
        }}
        QFrame#divider {{
            background: {c["border"]};
            max-height: 1px;
            border: none;
        }}

        /* ---------- inputs ---------- */
        QLineEdit {{
            background: {c["surface_alt"]};
            border: 1px solid {c["border"]};
            border-radius: {RADIUS}px;
            padding: 8px 12px;
            selection-background-color: {c["primary"]};
        }}
        QLineEdit:hover {{
            border: 1px solid {c["border_strong"]};
        }}
        QLineEdit:focus {{
            border: 1px solid {c["primary_hover"]};
        }}
        QLineEdit[invalid="true"] {{
            border: 1px solid {c["danger"]};
        }}

        /* ---------- checkboxes ---------- */
        QCheckBox {{
            spacing: 8px;
            background: transparent;
        }}
        QCheckBox::indicator {{
            width: 16px;
            height: 16px;
            background: {c["surface_alt"]};
            border: 1px solid {c["border_strong"]};
            border-radius: 4px;
        }}
        QCheckBox::indicator:hover {{
            border: 1px solid {c["primary_hover"]};
        }}
        QCheckBox::indicator:checked {{
            background: {c["primary"]};
            border: 1px solid {c["primary"]};
            image: url("{_icon_path("check", "#ffffff")}");
        }}
        QCheckBox:disabled {{
            color: {c["text_faint"]};
        }}

        /* ---------- lists ---------- */
        QListWidget, QTreeWidget {{
            background: {c["surface"]};
            border: 1px solid {c["border"]};
            border-radius: {RADIUS + 2}px;
            padding: 6px;
            outline: none;
        }}
        QListWidget::item, QTreeWidget::item {{
            min-height: 30px;
            padding: 4px 8px;
            border-radius: 6px;
            color: {c["text"]};
        }}
        QListWidget::item:selected, QTreeWidget::item:selected {{
            background: {c["selected"]};
            color: #ffffff;
        }}
        QListWidget::item:hover:!selected, QTreeWidget::item:hover:!selected {{
            background: {c["surface_hover"]};
        }}
        QTreeWidget::branch, QTreeWidget::branch:selected {{
            background: {c["surface"]};
            image: none;
        }}
        QTreeWidget::branch:closed:has-children {{
            image: url("{_icon_path("chevron_right")}");
        }}
        QTreeWidget::branch:open:has-children {{
            image: url("{_icon_path("chevron_down")}");
        }}
        QListWidget QLineEdit {{
            padding: 2px 6px;
            border-radius: 4px;
        }}

        /* ---------- log / output ---------- */
        QPlainTextEdit#log {{
            background: {c["background"]};
            border: 1px solid {c["border"]};
            border-radius: {RADIUS}px;
            padding: 8px;
            font-family: {MONO_FAMILY};
            font-size: 9pt;
            color: {c["text_muted"]};
        }}

        /* ---------- buttons ---------- */
        QPushButton {{
            background: {c["surface_alt"]};
            color: {c["text"]};
            border: 1px solid {c["border"]};
            border-radius: {RADIUS}px;
            padding: 8px 16px;
            font-weight: 600;
        }}
        QPushButton:hover {{
            background: {c["surface_hover"]};
            border: 1px solid {c["border_strong"]};
        }}
        QPushButton:pressed {{
            background: {c["surface"]};
        }}
        QPushButton:disabled {{
            color: {c["text_faint"]};
            background: {c["surface"]};
            border: 1px solid {c["border"]};
        }}

        QPushButton[variant="primary"] {{
            background: {c["primary"]};
            color: #ffffff;
            border: none;
            padding: 10px 18px;
            font-weight: 700;
        }}
        QPushButton[variant="primary"]:hover {{
            background: {c["primary_hover"]};
        }}
        QPushButton[variant="primary"]:pressed {{
            background: {c["primary_pressed"]};
        }}

        QPushButton[variant="danger"] {{
            background: {c["danger"]};
            color: #ffffff;
            border: none;
            padding: 10px 18px;
            font-weight: 700;
        }}
        QPushButton[variant="danger"]:hover {{
            background: {c["danger_hover"]};
        }}
        QPushButton[variant="danger"]:pressed {{
            background: {c["danger_pressed"]};
        }}

        QPushButton[variant="primary"]:disabled,
        QPushButton[variant="danger"]:disabled {{
            background: {c["surface_alt"]};
            color: {c["text_faint"]};
        }}

        QPushButton[variant="ghost"] {{
            background: transparent;
            border: none;
            color: {c["text_muted"]};
            padding: 6px 10px;
        }}
        QPushButton[variant="ghost"]:hover {{
            color: {c["text"]};
            background: {c["surface_hover"]};
        }}

        /* ---------- status line ---------- */
        QLabel#status {{
            color: {c["text_muted"]};
            font-size: 9pt;
        }}
        QLabel#status[state="success"] {{ color: {c["success"]}; }}
        QLabel#status[state="warning"] {{ color: {c["warning"]}; }}
        QLabel#status[state="error"]   {{ color: {c["danger"]}; }}
        QLabel#status[state="busy"]    {{ color: {c["primary_hover"]}; }}

        /* ---------- scrollbars ---------- */
        QScrollBar:vertical {{
            background: transparent;
            width: 10px;
            margin: 2px;
        }}
        QScrollBar:horizontal {{
            background: transparent;
            height: 10px;
            margin: 2px;
        }}
        QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
            background: {c["border_strong"]};
            border-radius: 3px;
            min-height: 24px;
            min-width: 24px;
        }}
        QScrollBar::handle:hover {{
            background: {c["text_faint"]};
        }}
        QScrollBar::add-line, QScrollBar::sub-line,
        QScrollBar::add-page, QScrollBar::sub-page {{
            background: none;
            width: 0;
            height: 0;
        }}

        /* ---------- dialogs ---------- */
        QMessageBox QLabel {{
            color: {c["text"]};
        }}
        QMessageBox QPushButton {{
            min-width: 80px;
        }}
    """


def _palette():
    c = COLORS
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(c["background"]))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(c["text"]))
    palette.setColor(QPalette.ColorRole.Base, QColor(c["surface_alt"]))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(c["surface"]))
    palette.setColor(QPalette.ColorRole.Text, QColor(c["text"]))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(c["text_faint"]))
    palette.setColor(QPalette.ColorRole.Button, QColor(c["surface_alt"]))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(c["text"]))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(c["primary"]))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(c["surface_alt"]))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(c["text"]))
    palette.setColor(QPalette.ColorRole.Link, QColor(c["primary_hover"]))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText, QPalette.ColorRole.WindowText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(c["text_faint"]))
    return palette


def apply(app: QApplication):
    """Apply the toolbox theme to a QApplication. Call once, right after creating it."""
    app.setStyle("Fusion")
    try:
        # Dark native title bar on Windows / matching dialogs (Qt 6.8+).
        app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    except AttributeError:
        pass
    app.setPalette(_palette())
    app.setFont(QFont(FONT_FAMILY, FONT_SIZE_PT))
    app.setStyleSheet(stylesheet())


# --------------------------------------------------------------------------
# Reusable building blocks
# --------------------------------------------------------------------------

def button(text, variant=None, tooltip=None):
    """Create a QPushButton. variant: None (default), "primary", "danger" or "ghost"."""
    btn = QPushButton(text)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    if variant:
        btn.setProperty("variant", variant)
    if tooltip:
        btn.setToolTip(tooltip)
    return btn


def label(text, role=None):
    """Create a QLabel. role: "title", "subtitle", "sectionTitle", "hint" or None."""
    lbl = QLabel(text)
    if role:
        lbl.setObjectName(role)
    if role in ("subtitle", "hint"):
        lbl.setWordWrap(True)
    return lbl


def section_title(text):
    return label(text.upper(), "sectionTitle")


def set_invalid(widget, invalid=True):
    """Toggle the red error border on an input."""
    widget.setProperty("invalid", "true" if invalid else "false")
    _repolish(widget)


def _repolish(widget):
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def window_layout(window: QWidget):
    """Standard outer layout for a tool window."""
    layout = QVBoxLayout(window)
    layout.setContentsMargins(MARGIN, MARGIN - 4, MARGIN, MARGIN - 4)
    layout.setSpacing(SPACING + 4)
    return layout


class Header(QWidget):
    """Title + subtitle block shown at the top of every tool."""

    def __init__(self, title, subtitle=None, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        layout.addWidget(label(title, "title"))
        if subtitle:
            sub = label(subtitle, "subtitle")
            sub.setWordWrap(True)
            layout.addWidget(sub)


class Card(QFrame):
    """Rounded surface grouping related controls, with an optional section title."""

    def __init__(self, title=None, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(16, 14, 16, 16)
        self.body.setSpacing(10)
        if title:
            self.body.addWidget(section_title(title))

    def add(self, item):
        """Add a widget or a layout to the card."""
        if isinstance(item, QWidget):
            self.body.addWidget(item)
        else:
            self.body.addLayout(item)
        return item


def row(*items, spacing=8, stretch_index=None):
    """Horizontal layout from widgets/layouts. stretch_index gets the extra space."""
    layout = QHBoxLayout()
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(spacing)
    for index, item in enumerate(items):
        stretch = 1 if index == stretch_index else 0
        if item is None:
            layout.addStretch(1)
        elif isinstance(item, QWidget):
            layout.addWidget(item, stretch)
        else:
            layout.addLayout(item, stretch)
    return layout


def field(caption, widget, hint=None):
    """Caption above an input, optional hint below."""
    layout = QVBoxLayout()
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(4)
    layout.addWidget(label(caption, "subtitle"))
    if isinstance(widget, QWidget):
        layout.addWidget(widget)
    else:
        layout.addLayout(widget)
    if hint:
        layout.addWidget(label(hint, "hint"))
    return layout


class StatusLabel(QLabel):
    """Single-line status with colour per state: idle, busy, success, warning, error."""

    def __init__(self, text="Ready", parent=None):
        super().__init__(text, parent)
        self.setObjectName("status")
        self.set("idle", text)

    def set(self, state, text):
        self.setText(text)
        self.setProperty("state", state)
        _repolish(self)


class LogView(QPlainTextEdit):
    """Read-only, monospace output panel with timestamped lines."""

    def __init__(self, placeholder="Output will appear here.", parent=None):
        super().__init__(parent)
        self.setObjectName("log")
        self.setReadOnly(True)
        self.setPlaceholderText(placeholder)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.setMinimumHeight(90)

    def log(self, message, level="info"):
        colors = {
            "info": COLORS["text_muted"],
            "success": COLORS["success"],
            "warning": COLORS["warning"],
            "error": COLORS["danger"],
        }
        stamp = datetime.now().strftime("%H:%M:%S")
        safe = (
            str(message)
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        self.appendHtml(
            f'<span style="color:{COLORS["text_faint"]}">{stamp}</span>&nbsp;&nbsp;'
            f'<span style="color:{colors.get(level, colors["info"])}">{safe}</span>'
        )
        self.verticalScrollBar().setValue(self.verticalScrollBar().maximum())
