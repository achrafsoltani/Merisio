"""Write the items of a QGraphicsScene to PNG, SVG or PDF."""

from PySide6.QtCore import QMarginsF, QRectF, QSizeF
from PySide6.QtGui import QColor, QImage, QPageSize, QPainter
from PySide6.QtSvg import QSvgGenerator

MARGIN = 20


def _items_rect(scene) -> QRectF:
    """Bounding rectangle of every item plus a margin; empty when there is nothing."""
    rect = scene.itemsBoundingRect()
    if rect.isEmpty():
        return rect
    return rect.adjusted(-MARGIN, -MARGIN, MARGIN, MARGIN)


def export_scene_png(scene, file_path: str, scale: float = 2.0) -> bool:
    try:
        rect = _items_rect(scene)
        if rect.isEmpty():
            return False
        width = int(rect.width() * scale)
        height = int(rect.height() * scale)
        image = QImage(width, height, QImage.Format_ARGB32)
        image.fill(QColor(255, 255, 255))
        painter = QPainter()
        painter.begin(image)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        scene.render(painter, QRectF(0, 0, width, height), rect)
        painter.end()
        return image.save(file_path, "PNG")
    except Exception:
        return False


def export_scene_svg(scene, file_path: str, title: str) -> bool:
    try:
        rect = _items_rect(scene)
        if rect.isEmpty():
            return False
        generator = QSvgGenerator()
        generator.setFileName(file_path)
        generator.setSize(rect.size().toSize())
        generator.setViewBox(QRectF(0, 0, rect.width(), rect.height()))
        generator.setTitle(title)
        painter = QPainter()
        painter.begin(generator)
        painter.setRenderHint(QPainter.Antialiasing)
        scene.render(painter, QRectF(0, 0, rect.width(), rect.height()), rect)
        painter.end()
        return True
    except Exception:
        return False


def export_scene_pdf(scene, file_path: str, title: str) -> bool:
    try:
        from PySide6.QtGui import QPdfWriter

        rect = _items_rect(scene)
        if rect.isEmpty():
            return False
        writer = QPdfWriter(file_path)
        writer.setTitle(title)
        writer.setCreator("Merisio")
        writer.setPageSize(QPageSize(QSizeF(rect.width(), rect.height()), QPageSize.Point))
        writer.setPageMargins(QMarginsF(0, 0, 0, 0))
        painter = QPainter()
        painter.begin(writer)
        painter.setRenderHint(QPainter.Antialiasing)
        pdf_scale = min(writer.width() / rect.width(), writer.height() / rect.height())
        painter.scale(pdf_scale, pdf_scale)
        scene.render(painter, QRectF(0, 0, rect.width(), rect.height()), rect)
        painter.end()
        return True
    except Exception:
        return False
