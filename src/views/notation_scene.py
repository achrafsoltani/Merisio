"""Draw the crow's foot or UML diagram of a project in a QGraphicsScene.

The layout follows the MCD: entities keep their positions, and a box or diamond that
stands for an association takes the association's position. Lines are straight;
relationships between the same two nodes are drawn side by side, and a reflexive one
is a loop on a corner of its box. A UML association class is set beside the line or
the diamond it belongs to, unless the MCD already places its association clear of it.
"""

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush, QColor, QFont, QFontMetricsF, QPainterPath, QPen, QPolygonF,
)
from PySide6.QtWidgets import (
    QGraphicsEllipseItem, QGraphicsItem, QGraphicsPathItem, QGraphicsPolygonItem,
    QGraphicsRectItem, QGraphicsScene, QGraphicsSimpleTextItem,
)

from ..controllers.notation_mapper import (
    ASSOCIATION_CLASS, CROWS_FOOT, ENTITY, Box, Diagram, End, NotationMapper, Row,
)
from ..models.project import Project

DEFAULT_COLORS = {
    "entity_fill": "#E3F2FD",
    "entity_border": "#1976D2",
    "association_fill": "#FFF3E0",
    "association_border": "#F57C00",
    "link_color": "#000000",
}
TEXT_COLOR = "#202124"
TYPE_COLOR = "#5F6368"
BACKGROUND = "#FFFFFF"

LINE_WIDTH = 1.2
BORDER_WIDTH = 1.5
PARALLEL_SPACING = 24.0       # distance between relationships joining the same two nodes
LOOP_SIZE = 40.0              # how far a reflexive loop stands out from its box
LOOP_STEP = 16.0              # extra size for a fifth loop and beyond on the same corner
DIAMOND_HALF_WIDTH = 20.0
DIAMOND_HALF_HEIGHT = 13.0
ASSOCIATION_CLASS_GAP = 36.0  # gap between an association class and its line or diamond

Z_LINE, Z_SYMBOL, Z_NODE, Z_LABEL = 1, 2, 3, 4

# Loop corners, in the order they are used: top-right, bottom-right, bottom-left, top-left.
LOOP_CORNERS = [(1, -1), (1, 1), (-1, 1), (-1, -1)]


def _unit(dx: float, dy: float) -> Tuple[float, float]:
    length = math.hypot(dx, dy)
    if length < 1e-9:
        return 0.0, 0.0
    return dx / length, dy / length


def _offset(p: QPointF, ux: float, uy: float, distance: float) -> QPointF:
    return QPointF(p.x() + ux * distance, p.y() + uy * distance)


def _label_side(ux: float, uy: float) -> Tuple[float, float]:
    """Unit normal of a direction, on the side where labels go: above a line that is
    closer to horizontal, to the right of one that is closer to vertical."""
    nx, ny = -uy, ux
    if abs(ny) > 0.2:
        if ny > 0:
            nx, ny = -nx, -ny
    elif nx < 0:
        nx, ny = -nx, -ny
    return nx, ny


def _support(nx: float, ny: float, width: float, height: float) -> float:
    """Half the extent of a width x height rectangle along the unit vector (nx, ny)."""
    return abs(nx) * width / 2 + abs(ny) * height / 2


def _fonts() -> Dict[str, QFont]:
    base = QFont()
    size = base.pointSizeF() if base.pointSizeF() > 0 else 9.0
    title = QFont(base)
    title.setBold(True)
    key = QFont(base)
    key.setBold(True)
    key.setPointSizeF(max(6.0, size - 2))
    label = QFont(base)
    label.setItalic(True)
    small = QFont(base)
    small.setPointSizeF(max(6.0, size - 1))
    return {"title": title, "row": QFont(base), "key": key, "label": label, "small": small}


class NotationBoxItem(QGraphicsItem):
    """A crow's foot entity or a UML class: a title, then one row per attribute."""

    HEADER_HEIGHT = 30
    ROW_HEIGHT = 20
    PADDING = 10
    COLUMN_GAP = 14
    MIN_WIDTH = 120
    COMPACT_HEIGHT = 40

    def __init__(self, box: Box, notation: str, show_attributes: bool, fill: str, border: str):
        super().__init__()
        self.box = box
        self._notation = notation
        self._fill = QColor(fill)
        self._border = QColor(border)
        self._rows: List[Row] = list(box.rows) if show_attributes else []
        self._fonts = _fonts()
        self._key_width = 0.0
        self._name_width = 0.0
        self.setPos(box.x, box.y)
        self.setZValue(Z_NODE)
        self._measure()

    @staticmethod
    def uml_row_text(row: Row) -> str:
        text = f"{row.name} : {row.data_type}"
        return text + " {id}" if row.is_identifier else text

    def _measure(self):
        title = QFontMetricsF(self._fonts["title"])
        row = QFontMetricsF(self._fonts["row"])
        key = QFontMetricsF(self._fonts["key"])

        width = title.horizontalAdvance(self.box.title) + 2 * self.PADDING + 10
        if self._rows:
            if self._notation == CROWS_FOOT:
                if any(r.is_identifier for r in self._rows):
                    self._key_width = key.horizontalAdvance("PK") + 8
                self._name_width = max(row.horizontalAdvance(r.name) for r in self._rows)
                type_width = max(row.horizontalAdvance(r.data_type) for r in self._rows)
                width = max(width, 2 * self.PADDING + self._key_width + self._name_width
                            + self.COLUMN_GAP + type_width)
            else:
                width = max(width, 2 * self.PADDING + max(
                    row.horizontalAdvance(self.uml_row_text(r)) for r in self._rows))
            height = self.HEADER_HEIGHT + len(self._rows) * self.ROW_HEIGHT + 8
        else:
            height = self.COMPACT_HEIGHT

        self.width = float(max(self.MIN_WIDTH, math.ceil(width)))
        self.height = float(height)

    def rect(self) -> QRectF:
        return QRectF(-self.width / 2, -self.height / 2, self.width, self.height)

    def boundingRect(self) -> QRectF:
        return self.rect().adjusted(-1, -1, 1, 1)

    def paint(self, painter, option, widget=None):
        rect = self.rect()
        painter.setPen(QPen(self._border, BORDER_WIDTH))
        painter.setBrush(QBrush(self._fill))
        painter.drawRect(rect)

        header = QRectF(rect.left(), rect.top(), rect.width(),
                        self.HEADER_HEIGHT if self._rows else rect.height())
        painter.setFont(self._fonts["title"])
        painter.setPen(QColor(TEXT_COLOR))
        painter.drawText(header, Qt.AlignCenter, self.box.title)
        if not self._rows:
            return

        painter.setPen(QPen(self._border, 1))
        painter.drawLine(QPointF(rect.left(), header.bottom()), QPointF(rect.right(), header.bottom()))

        y = header.bottom() + 4
        left = rect.left() + self.PADDING
        inner_width = rect.width() - 2 * self.PADDING
        for row in self._rows:
            row_rect = QRectF(left, y, inner_width, self.ROW_HEIGHT)
            if self._notation == CROWS_FOOT:
                if row.is_identifier:
                    painter.setFont(self._fonts["key"])
                    painter.setPen(self._border)
                    painter.drawText(QRectF(left, y, self._key_width, self.ROW_HEIGHT),
                                     Qt.AlignLeft | Qt.AlignVCenter, "PK")
                painter.setFont(self._fonts["row"])
                painter.setPen(QColor(TEXT_COLOR))
                painter.drawText(QRectF(left + self._key_width, y, inner_width - self._key_width,
                                        self.ROW_HEIGHT),
                                 Qt.AlignLeft | Qt.AlignVCenter, row.name)
                painter.setPen(QColor(TYPE_COLOR))
                painter.drawText(row_rect, Qt.AlignRight | Qt.AlignVCenter, row.data_type)
            else:
                painter.setFont(self._fonts["row"])
                painter.setPen(QColor(TEXT_COLOR))
                painter.drawText(row_rect, Qt.AlignLeft | Qt.AlignVCenter, self.uml_row_text(row))
            y += self.ROW_HEIGHT


@dataclass
class _Shape:
    """The outline that lines attach to: a box or a diamond, centred on `centre`."""

    centre: QPointF
    half_width: float
    half_height: float
    diamond: bool = False

    def contains(self, p: QPointF) -> bool:
        return (abs(p.x() - self.centre.x()) < self.half_width - 0.5
                and abs(p.y() - self.centre.y()) < self.half_height - 0.5)

    def exit_point(self, origin: QPointF, ux: float, uy: float) -> QPointF:
        """Where a ray from `origin` (inside the shape) in direction (ux, uy) leaves it.
        For a diamond the origin is always its centre."""
        cx, cy = self.centre.x(), self.centre.y()
        if self.diamond:
            denominator = abs(ux) / self.half_width + abs(uy) / self.half_height
            t = 1 / denominator if denominator > 0 else 0.0
            return QPointF(cx + ux * t, cy + uy * t)
        steps = []
        if ux > 1e-9:
            steps.append((cx + self.half_width - origin.x()) / ux)
        elif ux < -1e-9:
            steps.append((cx - self.half_width - origin.x()) / ux)
        if uy > 1e-9:
            steps.append((cy + self.half_height - origin.y()) / uy)
        elif uy < -1e-9:
            steps.append((cy - self.half_height - origin.y()) / uy)
        t = min(steps) if steps else 0.0
        return QPointF(origin.x() + ux * t, origin.y() + uy * t)


@dataclass
class _Route:
    """The drawn path of an edge and what is needed to decorate it."""

    points: List[QPointF]            # from end a to end b
    dir_a: Tuple[float, float]       # unit vector at end a, pointing away from node a
    dir_b: Tuple[float, float]       # unit vector at end b, pointing away from node b
    side_a: Tuple[float, float]      # side of the line where end a's multiplicity goes
    side_b: Tuple[float, float]      # same for end b
    anchor: QPointF                  # where the label or an association class attaches
    normal: Tuple[float, float]      # side of the line where the label goes
    loop: bool = False


def _end_point(shape: _Shape, ox: float, oy: float, ux: float, uy: float) -> QPointF:
    """Exit point of a line leaving `shape` in direction (ux, uy), shifted sideways by
    (ox, oy) when the shifted start still lies inside the box."""
    if not shape.diamond:
        origin = QPointF(shape.centre.x() + ox, shape.centre.y() + oy)
        if shape.contains(origin):
            return shape.exit_point(origin, ux, uy)
    return shape.exit_point(shape.centre, ux, uy)


def _side_of(shape: _Shape, point: QPointF) -> str:
    """Which side of a box a point on its outline lies on."""
    dx = (point.x() - shape.centre.x()) / shape.half_width
    dy = (point.y() - shape.centre.y()) / shape.half_height
    if abs(dx) >= abs(dy):
        return "right" if dx > 0 else "left"
    return "bottom" if dy > 0 else "top"


def _loop_route(shape: _Shape, corner_index: int, ring: int) -> _Route:
    """A loop from the vertical side of a corner to its horizontal side. Its ends sit
    near the corner, away from lines that leave the middle of the sides."""
    sx, sy = LOOP_CORNERS[corner_index]
    size = LOOP_SIZE + LOOP_STEP * ring
    cx, cy = shape.centre.x(), shape.centre.y()
    hw, hh = shape.half_width, shape.half_height
    inset_v = min(min(14.0, hh * 0.4) + 6 * ring, hh)
    inset_h = min(min(18.0, hw * 0.4) + 10 * ring, hw)
    start = QPointF(cx + sx * hw, cy + sy * (hh - inset_v))
    end = QPointF(cx + sx * (hw - inset_h), cy + sy * hh)
    corner = QPointF(cx + sx * (hw + size), cy + sy * (hh + size))
    points = [start, QPointF(corner.x(), start.y()), corner, QPointF(end.x(), corner.y()), end]
    # The first end's multiplicity goes inside the loop, where no other line can
    # pass; the last end's goes beside the last leg, on the side away from the corner.
    return _Route(points, (float(sx), 0.0), (0.0, float(sy)), (0.0, float(sy)),
                  (float(-sx), 0.0), corner, _unit(sx, sy), loop=True)


def _routes(diagram: Diagram, shapes: Dict[str, _Shape]) -> Dict[str, _Route]:
    routes: Dict[str, _Route] = {}
    pairs: Dict[Tuple[str, str], list] = {}
    loops: Dict[str, list] = {}
    for edge in diagram.edges:
        if edge.a.node not in shapes or edge.b.node not in shapes:
            continue
        if edge.a.node == edge.b.node:
            loops.setdefault(edge.a.node, []).append(edge)
        else:
            pairs.setdefault(tuple(sorted((edge.a.node, edge.b.node))), []).append(edge)

    busy: Dict[str, Dict[str, int]] = {}  # node -> side -> straight lines leaving it

    for (first, second), edges in pairs.items():
        # The sideways offsets are measured along one normal for the whole pair, so
        # that edges drawn in opposite directions still spread apart.
        cdx, cdy = _unit(shapes[second].centre.x() - shapes[first].centre.x(),
                         shapes[second].centre.y() - shapes[first].centre.y())
        if (cdx, cdy) == (0.0, 0.0):
            continue  # two nodes on the same spot: no direction to draw along
        nx, ny = -cdy, cdx
        for k, edge in enumerate(edges):
            offset = (k - (len(edges) - 1) / 2) * PARALLEL_SPACING
            shape_a, shape_b = shapes[edge.a.node], shapes[edge.b.node]
            ux, uy = _unit(shape_b.centre.x() - shape_a.centre.x(),
                           shape_b.centre.y() - shape_a.centre.y())
            pa = _end_point(shape_a, nx * offset, ny * offset, ux, uy)
            pb = _end_point(shape_b, nx * offset, ny * offset, -ux, -uy)
            anchor = QPointF((pa.x() + pb.x()) / 2, (pa.y() + pb.y()) / 2)
            # Side by side lines keep their labels on their outer side.
            if offset > 1e-6:
                side = (nx, ny)
            elif offset < -1e-6:
                side = (-nx, -ny)
            else:
                side = _label_side(ux, uy)
            routes[edge.id] = _Route([pa, pb], (ux, uy), (-ux, -uy), side, side, anchor, side)
            for shape, node, point in ((shape_a, edge.a.node, pa), (shape_b, edge.b.node, pb)):
                if not shape.diamond:
                    sides = busy.setdefault(node, {})
                    name = _side_of(shape, point)
                    sides[name] = sides.get(name, 0) + 1

    corner_sides = [("right", "top"), ("right", "bottom"), ("left", "bottom"), ("left", "top")]
    for node, edges in loops.items():
        sides = busy.get(node, {})
        # Quietest corners first; ties keep the order top-right, bottom-right, ...
        order = sorted(range(4), key=lambda i: (sides.get(corner_sides[i][0], 0)
                                                + sides.get(corner_sides[i][1], 0), i))
        for k, edge in enumerate(edges):
            routes[edge.id] = _loop_route(shapes[node], order[k % 4], k // 4)

    return routes


class _SceneBuilder:
    def __init__(self, project: Project, notation: str, show_attributes: bool,
                 scene: QGraphicsScene):
        self._diagram = NotationMapper(project).map(notation)
        self._notation = notation
        self._show_attributes = show_attributes
        self._scene = scene
        self._colors = {**DEFAULT_COLORS, **(project.colors or {})}
        self._fonts = _fonts()
        self._line_color = QColor(self._colors["link_color"])

    def build(self):
        diagram = self._diagram
        box_items: Dict[str, NotationBoxItem] = {}
        for box in diagram.boxes:
            if box.role == ENTITY:
                fill, border = self._colors["entity_fill"], self._colors["entity_border"]
            else:
                fill, border = self._colors["association_fill"], self._colors["association_border"]
            box_items[box.id] = NotationBoxItem(box, self._notation, self._show_attributes,
                                                fill, border)

        shapes: Dict[str, _Shape] = {}
        for box_id, item in box_items.items():
            if item.box.role != ASSOCIATION_CLASS:
                shapes[box_id] = _Shape(item.pos(), item.width / 2, item.height / 2)
        for diamond in diagram.diamonds:
            shapes[diamond.id] = _Shape(QPointF(diamond.x, diamond.y), DIAMOND_HALF_WIDTH,
                                        DIAMOND_HALF_HEIGHT, diamond=True)

        routes = _routes(diagram, shapes)
        for edge in diagram.edges:
            route = routes.get(edge.id)
            if route is None:
                continue
            self._add_line(route.points)
            for end, point, direction, side in (
                    (edge.a, route.points[0], route.dir_a, route.side_a),
                    (edge.b, route.points[-1], route.dir_b, route.side_b)):
                if self._notation == CROWS_FOOT:
                    self._add_crows_foot_end(point, direction, end)
                elif end.multiplicity:
                    self._add_multiplicity(point, direction, side, end.multiplicity)
            if edge.label:
                self._add_edge_label(route, edge.label)

        for diamond in diagram.diamonds:
            self._add_diamond(diamond)

        for attachment in diagram.attachments:
            item = box_items.get(attachment.box)
            if item is not None:
                self._attach_association_class(item, attachment.target, routes, shapes)

        for item in box_items.values():
            self._scene.addItem(item)

    # -- lines and their ends -----------------------------------------------------

    def _pen(self, dashed: bool = False) -> QPen:
        pen = QPen(self._line_color, LINE_WIDTH)
        if dashed:
            pen.setStyle(Qt.DashLine)
        return pen

    def _add_line(self, points: List[QPointF], dashed: bool = False):
        path = QPainterPath(points[0])
        for point in points[1:]:
            path.lineTo(point)
        item = QGraphicsPathItem(path)
        item.setPen(self._pen(dashed))
        item.setZValue(Z_LINE)
        self._scene.addItem(item)

    def _add_crows_foot_end(self, point: QPointF, direction: Tuple[float, float], end: End):
        """Draw the two crow's foot marks at one end: the maximum against the box
        (a bar for one, a crow's foot for many) and the minimum further along the
        line (a circle for zero, a bar for one)."""
        ux, uy = direction
        nx, ny = -uy, ux

        def at(distance: float, side: float = 0.0) -> QPointF:
            return QPointF(point.x() + ux * distance + nx * side,
                           point.y() + uy * distance + ny * side)

        path = QPainterPath()
        if (end.max or "1").upper() != "1":
            fork = at(14)
            for side in (-8.0, 0.0, 8.0):
                path.moveTo(fork)
                path.lineTo(at(0, side))
            base = 14.0
        else:
            path.moveTo(at(8, -7))
            path.lineTo(at(8, 7))
            base = 8.0

        if (end.min or "0") == "0":
            centre = at(base + 10)
            radius = 5.0
            circle = QGraphicsEllipseItem(centre.x() - radius, centre.y() - radius,
                                          2 * radius, 2 * radius)
            circle.setPen(self._pen())
            circle.setBrush(QBrush(QColor(BACKGROUND)))
            circle.setZValue(Z_SYMBOL)
            self._scene.addItem(circle)
        else:
            path.moveTo(at(base + 7, -7))
            path.lineTo(at(base + 7, 7))

        marks = QGraphicsPathItem(path)
        marks.setPen(self._pen())
        marks.setZValue(Z_SYMBOL)
        self._scene.addItem(marks)

    def _add_multiplicity(self, point: QPointF, direction: Tuple[float, float],
                          side: Tuple[float, float], text: str):
        ux, uy = direction
        nx, ny = side
        item = self._text(text, self._fonts["small"])
        rect = item.boundingRect()
        along = 6 + _support(ux, uy, rect.width(), rect.height())
        aside = 3 + _support(nx, ny, rect.width(), rect.height())
        centre = QPointF(point.x() + ux * along + nx * aside, point.y() + uy * along + ny * aside)
        self._place(item, centre, background=False)

    def _add_edge_label(self, route: _Route, text: str):
        item = self._text(text, self._fonts["label"])
        rect = item.boundingRect()
        if self._notation == CROWS_FOOT and not route.loop:
            centre = route.anchor  # on the line, over a white background
        else:
            nx, ny = route.normal
            centre = _offset(route.anchor, nx, ny, 4 + _support(nx, ny, rect.width(), rect.height()))
        self._place(item, centre, background=True)

    # -- nodes -------------------------------------------------------------------

    def _add_diamond(self, diamond):
        x, y = diamond.x, diamond.y
        polygon = QPolygonF([
            QPointF(x, y - DIAMOND_HALF_HEIGHT), QPointF(x + DIAMOND_HALF_WIDTH, y),
            QPointF(x, y + DIAMOND_HALF_HEIGHT), QPointF(x - DIAMOND_HALF_WIDTH, y),
        ])
        item = QGraphicsPolygonItem(polygon)
        item.setPen(QPen(QColor(self._colors["association_border"]), BORDER_WIDTH))
        item.setBrush(QBrush(QColor(self._colors["association_fill"])))
        item.setZValue(Z_NODE)
        self._scene.addItem(item)
        if diamond.label:
            label = self._text(diamond.label, self._fonts["label"])
            height = label.boundingRect().height()
            self._place(label, QPointF(x, y - DIAMOND_HALF_HEIGHT - 4 - height / 2), background=True)

    def _attach_association_class(self, item: NotationBoxItem, target: str,
                                  routes: Dict[str, _Route], shapes: Dict[str, _Shape]):
        width, height = item.width, item.height
        route = routes.get(target)
        diamond = shapes.get(target)

        if route is not None:
            anchor = route.anchor
            nx, ny = route.normal
            clearance = _support(nx, ny, width, height) + ASSOCIATION_CLASS_GAP
            if route.loop:
                centre = _offset(anchor, nx, ny, clearance)
            else:
                # Keep the MCD position when it already stands clear of the line;
                # otherwise set the class beside the middle of the line, on the
                # side where the MCD put the association.
                wanted = QPointF(item.box.x, item.box.y)
                side = (wanted.x() - anchor.x()) * nx + (wanted.y() - anchor.y()) * ny
                if abs(side) >= clearance:
                    centre = wanted
                else:
                    sign = -1.0 if side < -1e-6 else 1.0
                    centre = _offset(anchor, nx * sign, ny * sign, clearance)
            start = anchor
        elif diamond is not None:
            anchor = diamond.centre
            partners = [shapes[e.b.node].centre for e in self._diagram.edges
                        if e.a.node == target and e.b.node in shapes]
            dx, dy = 0.0, -1.0
            if partners:
                mean_x = sum(p.x() for p in partners) / len(partners)
                mean_y = sum(p.y() for p in partners) / len(partners)
                away = _unit(anchor.x() - mean_x, anchor.y() - mean_y)
                if away != (0.0, 0.0):
                    dx, dy = away
            distance = (_support(dx, dy, width, height) + max(diamond.half_width, diamond.half_height)
                        + ASSOCIATION_CLASS_GAP)
            centre = _offset(anchor, dx, dy, distance)
            start = diamond.exit_point(anchor, dx, dy)
        else:
            return

        item.setPos(centre)
        box_shape = _Shape(centre, width / 2, height / 2)
        ux, uy = _unit(start.x() - centre.x(), start.y() - centre.y())
        if (ux, uy) != (0.0, 0.0):
            self._add_line([start, box_shape.exit_point(centre, ux, uy)], dashed=True)

    # -- text --------------------------------------------------------------------

    def _text(self, text: str, font: QFont) -> QGraphicsSimpleTextItem:
        item = QGraphicsSimpleTextItem(text)
        item.setFont(font)
        item.setBrush(QBrush(QColor(TEXT_COLOR)))
        item.setZValue(Z_LABEL)
        return item

    def _place(self, item: QGraphicsSimpleTextItem, centre: QPointF, background: bool):
        rect = item.boundingRect()
        item.setPos(centre.x() - rect.width() / 2, centre.y() - rect.height() / 2)
        if background:
            backdrop = QGraphicsRectItem(item.pos().x() - 2, item.pos().y(),
                                         rect.width() + 4, rect.height())
            backdrop.setPen(Qt.NoPen)
            backdrop.setBrush(QBrush(QColor(BACKGROUND)))
            backdrop.setZValue(Z_LABEL - 0.5)
            self._scene.addItem(backdrop)
        self._scene.addItem(item)


def build_notation_scene(project: Project, notation: str, show_attributes: bool = True,
                         scene: Optional[QGraphicsScene] = None) -> QGraphicsScene:
    """Fill `scene` (a new one if None) with the project's diagram in `notation`
    ("crow" or "uml") and return it."""
    if scene is None:
        scene = QGraphicsScene()
    _SceneBuilder(project, notation, show_attributes, scene).build()
    return scene
