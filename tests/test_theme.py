"""Merisio stays light and readable on a dark desktop.

Qt builds the application palette from the desktop's colour scheme. Before
`apply_theme`, a dark scheme left near-white text and dark alternate rows under
Merisio's light stylesheet, so table, tree and editor text was unreadable.
"""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtGui import QColor, QPalette, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QApplication, QTableView, QTreeWidget, QTreeWidgetItem

from src.utils.theme import apply_theme, light_style

# The palette Qt built from the Dracula colour scheme on a KDE desktop (2026-12-16).
DARK_DESKTOP = {
    QPalette.ColorRole.Window: "#282a36",
    QPalette.ColorRole.WindowText: "#f8f8f2",
    QPalette.ColorRole.Base: "#1e1f29",
    QPalette.ColorRole.AlternateBase: "#2b2d3b",
    QPalette.ColorRole.Text: "#f8f8f2",
    QPalette.ColorRole.Button: "#282a36",
    QPalette.ColorRole.ButtonText: "#f8f8f2",
    QPalette.ColorRole.Highlight: "#8566bb",
    QPalette.ColorRole.HighlightedText: "#fefefe",
}

# (foreground, background) pairs that carry text
TEXT_PAIRS = [
    ("Text", "Base"), ("Text", "AlternateBase"), ("WindowText", "Window"),
    ("ButtonText", "Button"), ("HighlightedText", "Highlight"), ("ToolTipText", "ToolTipBase"),
]


def luminance(colour: QColor) -> float:
    def channel(value):
        value /= 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4
    return 0.2126 * channel(colour.red()) + 0.7152 * channel(colour.green()) + 0.0722 * channel(colour.blue())


def contrast(a: QColor, b: QColor) -> float:
    """WCAG contrast ratio, from 1 (none) to 21 (black on white)."""
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.fixture
def dark_desktop_app():
    app = QApplication.instance() or QApplication([])
    saved_palette, saved_sheet, saved_style = app.palette(), app.styleSheet(), app.style().name()
    dark = QPalette(app.palette())
    for role, colour in DARK_DESKTOP.items():
        dark.setColor(role, QColor(colour))
    app.setPalette(dark)
    apply_theme(app)
    yield app
    app.setStyleSheet(saved_sheet)
    app.setStyle(saved_style)
    app.setPalette(saved_palette)


@pytest.mark.parametrize("group", ["Active", "Inactive"])
@pytest.mark.parametrize("foreground, background", TEXT_PAIRS)
def test_text_contrast_on_a_dark_desktop(dark_desktop_app, group, foreground, background):
    palette = dark_desktop_app.palette()
    colour_group = getattr(QPalette.ColorGroup, group)
    fg = palette.color(colour_group, getattr(QPalette.ColorRole, foreground))
    bg = palette.color(colour_group, getattr(QPalette.ColorRole, background))
    assert contrast(fg, bg) >= 4.5, (fg.name(), bg.name())


def test_backgrounds_are_light_on_a_dark_desktop(dark_desktop_app):
    palette = dark_desktop_app.palette()
    for role in ("Window", "Base", "AlternateBase", "Button"):
        assert luminance(palette.color(getattr(QPalette.ColorRole, role))) > 0.7, role


def row_background(image, view, row):
    """Colour at the right end of a row, away from its text."""
    rect = view.visualRect(view.model().index(row, view.model().columnCount() - 1))
    return image.pixelColor(rect.right() - 3, rect.center().y())


def text_contrast(image, rect, background: QColor) -> float:
    """Contrast between a cell's background and the pixel of its text that differs
    most from it (the core of a glyph, where anti-aliasing does not reach)."""
    base = luminance(background)
    strongest = max(
        (image.pixelColor(x, y) for x in range(rect.left(), rect.right())
         for y in range(rect.top(), rect.bottom())),
        key=lambda c: abs(luminance(c) - base),
    )
    return contrast(strongest, background)


def test_table_rows_stay_light_on_a_dark_desktop(dark_desktop_app):
    model = QStandardItemModel(6, 2)
    for row in range(6):
        model.setItem(row, 0, QStandardItem(f"attribute_{row}"))
        model.setItem(row, 1, QStandardItem(""))
    view = QTableView()
    view.setModel(model)
    view.setAlternatingRowColors(True)
    view.resize(400, 300)
    image = view.viewport().grab().toImage()
    for row in range(6):
        background = row_background(image, view, row)
        assert luminance(background) > 0.8, row
        cell = view.visualRect(model.index(row, 0))
        assert text_contrast(image, cell, background) >= 4.5, row


def test_tree_rows_stay_light_on_a_dark_desktop(dark_desktop_app):
    tree = QTreeWidget()
    tree.setColumnCount(2)
    tree.setAlternatingRowColors(True)
    for row in range(6):
        tree.addTopLevelItem(QTreeWidgetItem([f"column_{row}", ""]))
    tree.resize(400, 300)
    image = tree.viewport().grab().toImage()
    for row in range(6):
        rect = tree.visualItemRect(tree.topLevelItem(row))
        background = image.pixelColor(rect.right() - 3, rect.center().y())
        assert luminance(background) > 0.8, row
        cell = tree.visualRect(tree.model().index(row, 0))
        assert text_contrast(image, cell, background) >= 4.5, row


def test_dialog_buttons_carry_no_icons_even_where_the_desktop_adds_them(dark_desktop_app):
    # KDE asks for icons on dialog buttons, and a dark icon theme draws them in light
    # colours, nearly invisible on Merisio's light buttons
    from PySide6.QtWidgets import QProxyStyle, QStyle

    hint = QStyle.StyleHint.SH_DialogButtonBox_ButtonsHaveIcons

    class DesktopStyle(QProxyStyle):
        def styleHint(self, h, option=None, widget=None, return_data=None):
            return 1 if h == hint else super().styleHint(h, option, widget, return_data)

    assert DesktopStyle("Fusion").styleHint(hint) == 1
    assert light_style(DesktopStyle("Fusion")).styleHint(hint) == 0
    assert dark_desktop_app.style().styleHint(hint) == 0
