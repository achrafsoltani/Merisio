from PySide6.QtWidgets import QGraphicsScene

from ..controllers.notation_mapper import MERISE, NOTATION_TITLES, NOTATIONS
from ..models.project import Project
from ..views.mcd_items import EntityItem, AssociationItem, LinkItem
from ..views.notation_scene import build_notation_scene
from .scene_export import export_scene_pdf, export_scene_png, export_scene_svg


class HeadlessRenderer:
    """Renders a Merisio project diagram to PNG, SVG, or PDF without a display.

    `notation` is "merise" (the MCD, as drawn in the editor), "crow" (crow's foot)
    or "uml" (UML class diagram).
    """

    def __init__(self, project: Project, notation: str = MERISE):
        if notation not in NOTATIONS:
            raise ValueError(f"unknown notation: {notation!r} (expected one of {', '.join(NOTATIONS)})")
        self._project = project
        self._notation = notation
        self._apply_colors()

    def _apply_colors(self):
        """Apply project colours to item class-level settings."""
        colors = self._project.colors
        EntityItem.fill_color = colors.get("entity_fill", "#E3F2FD")
        EntityItem.border_color = colors.get("entity_border", "#1976D2")
        AssociationItem.fill_color = colors.get("association_fill", "#FFF3E0")
        AssociationItem.border_color = colors.get("association_border", "#F57C00")
        LinkItem.line_color = colors.get("link_color", "#000000")

    def _build_scene(self) -> QGraphicsScene:
        """Build a QGraphicsScene populated with all project items."""
        if self._notation != MERISE:
            return build_notation_scene(self._project, self._notation)

        scene = QGraphicsScene()

        entity_items = {}
        association_items = {}

        for entity in self._project.get_all_entities():
            item = EntityItem(entity)
            scene.addItem(item)
            entity_items[entity.id] = item

        for assoc in self._project.get_all_associations():
            item = AssociationItem(assoc)
            scene.addItem(item)
            association_items[assoc.id] = item

        for link in self._project.get_all_links():
            entity_item = entity_items.get(link.entity_id)
            assoc_item = association_items.get(link.association_id)
            if entity_item and assoc_item:
                item = LinkItem(link, entity_item, assoc_item)
                scene.addItem(item)

        return scene

    def _title(self) -> str:
        return f"Merisio {NOTATION_TITLES[self._notation]}"

    def export_png(self, file_path: str, scale: float = 2.0) -> bool:
        """Export the diagram to PNG."""
        try:
            scene = self._build_scene()
        except Exception:
            return False
        return export_scene_png(scene, file_path, scale)

    def export_svg(self, file_path: str) -> bool:
        """Export the diagram to SVG."""
        try:
            scene = self._build_scene()
        except Exception:
            return False
        return export_scene_svg(scene, file_path, self._title())

    def export_pdf(self, file_path: str) -> bool:
        """Export the diagram to PDF."""
        try:
            scene = self._build_scene()
        except Exception:
            return False
        return export_scene_pdf(scene, file_path, self._title())
