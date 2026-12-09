"""Read-only tab showing the MCD in crow's foot or UML class-diagram notation."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QGraphicsScene, QGraphicsView

from ..controllers.notation_mapper import NOTATION_TITLES
from ..export.scene_export import export_scene_pdf, export_scene_png, export_scene_svg
from ..models.project import Project
from .notation_scene import build_notation_scene


class NotationView(QGraphicsView):
    """Draws the project in one notation; redrawn by `refresh()` from the MCD."""

    zoom_changed = Signal(int)  # percentage

    ZOOM_MIN = 0.25
    ZOOM_MAX = 4.0
    ZOOM_STEP = 1.2
    SCROLL_MARGIN = 200

    def __init__(self, project: Project, notation: str, parent=None):
        super().__init__(parent)
        self._project = project
        self._notation = notation
        self._show_attributes = True
        self._zoom_level = 1.0
        self._centre_next = True
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        # White, like the exported image, so that the white backing of the line
        # labels does not show. The view's brush is not part of the scene, so it
        # stays out of SVG and PDF exports.
        self.setBackgroundBrush(QColor("#FFFFFF"))
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setInteractive(False)

    @property
    def notation(self) -> str:
        return self._notation

    def set_project(self, project: Project, keep_position: bool = False):
        """Show another project. The next drawing is centred, unless
        `keep_position` (an undo or redo of the same model) keeps the scroll."""
        self._project = project
        if not keep_position:
            self._centre_next = True

    def set_show_attributes(self, show: bool):
        self._show_attributes = show

    def refresh(self):
        """Redraw from the project. The first drawing of a project is centred;
        later ones keep the user's scroll position."""
        self._scene.clear()
        build_notation_scene(self._project, self._notation, self._show_attributes, self._scene)
        rect = self._scene.itemsBoundingRect()
        if rect.isEmpty():
            return
        margin = self.SCROLL_MARGIN
        self._scene.setSceneRect(rect.adjusted(-margin, -margin, margin, margin))
        if self._centre_next:
            self.centerOn(rect.center())
            self._centre_next = False

    # -- zoom ---------------------------------------------------------------------

    def wheelEvent(self, event):
        if event.modifiers() & Qt.ControlModifier:
            if event.angleDelta().y() > 0:
                self.zoom_in()
            else:
                self.zoom_out()
        else:
            super().wheelEvent(event)

    def zoom_in(self):
        new_zoom = self._zoom_level * self.ZOOM_STEP
        if new_zoom <= self.ZOOM_MAX:
            self._apply_zoom(new_zoom)

    def zoom_out(self):
        new_zoom = self._zoom_level / self.ZOOM_STEP
        if new_zoom >= self.ZOOM_MIN:
            self._apply_zoom(new_zoom)

    def zoom_reset(self):
        self._apply_zoom(1.0)

    def zoom_fit(self):
        rect = self._scene.itemsBoundingRect()
        if rect.isEmpty():
            self.zoom_reset()
            return
        rect.adjust(-50, -50, 50, 50)
        viewport = self.viewport().rect()
        zoom = min(viewport.width() / rect.width(), viewport.height() / rect.height())
        # Scale to the clamped zoom, so that the zoom shown is the zoom applied.
        self.resetTransform()
        self._zoom_level = 1.0
        self._apply_zoom(max(self.ZOOM_MIN, min(self.ZOOM_MAX, zoom)))
        self.centerOn(rect.center())

    def _apply_zoom(self, new_zoom: float):
        factor = new_zoom / self._zoom_level
        self._zoom_level = new_zoom
        self.scale(factor, factor)
        self.zoom_changed.emit(int(self._zoom_level * 100))

    def get_zoom_level(self) -> int:
        return int(self._zoom_level * 100)

    # -- export -------------------------------------------------------------------

    def _title(self) -> str:
        return f"Merisio {NOTATION_TITLES[self._notation]}"

    def export_to_svg(self, file_path: str) -> bool:
        return export_scene_svg(self._scene, file_path, self._title())

    def export_to_png(self, file_path: str, scale: float = 2.0) -> bool:
        return export_scene_png(self._scene, file_path, scale)

    def export_to_pdf(self, file_path: str) -> bool:
        return export_scene_pdf(self._scene, file_path, self._title())
