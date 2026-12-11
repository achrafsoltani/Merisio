"""Map a MERISE conceptual model (MCD) onto crow's foot and UML class-diagram notation.

The mapping is plain data, with no Qt, so that its rules can be tested on their own;
`src/views/notation_scene.py` draws the result.

MERISE writes the cardinality of a link next to the entity it describes: (min, max) is
how many times one occurrence of that entity takes part in the association. Crow's foot
and UML write it at the far end of a binary relationship, where it counts the partners
of one occurrence of the entity at the near end. The two cardinalities of a binary
association therefore swap ends, and keep their exact meaning.

Rules:

- Crow's foot has no n-ary relationship and no attribute on a relationship. A binary
  association without attributes becomes a line between its two entities; any other
  association becomes an associative entity, joined to each participant by a line that
  is "exactly one" at the participant and carries the participant's MERISE cardinality
  at the associative entity.
- UML draws a binary association as a line, with an association class when it carries
  attributes, and an association of three or more entities as a diamond. On a diamond,
  the multiplicity at one end counts the instances at that end for each combination of
  instances at the other ends, which MERISE cardinalities do not state. An end shows
  only what the MCD implies: an upper bound of 1 when another end has a MERISE maximum
  of 1 (that partner occurs in at most one link, so a combination that includes it
  occurs at most once), otherwise "*", with a lower bound of 0, since the MCD never
  requires a link for every combination of the other ends.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from ..models.project import Project
from ..utils.constants import (  # noqa: F401  (NOTATIONS is re-exported)
    NOTATION_CROWS_FOOT as CROWS_FOOT, NOTATION_MERISE as MERISE, NOTATION_UML as UML, NOTATIONS,
)
# Exported diagrams are titled "Merisio " + this.
NOTATION_TITLES = {
    MERISE: "MCD Diagram",
    CROWS_FOOT: "Crow's Foot Diagram",
    UML: "UML Class Diagram",
}

# Roles of a box
ENTITY = "entity"                        # crow's foot entity or UML class, from an MCD entity
ASSOCIATIVE_ENTITY = "associative"       # crow's foot entity standing for an MCD association
ASSOCIATION_CLASS = "association_class"  # UML association class, from an association with attributes


@dataclass
class Row:
    """One attribute line inside a box."""

    name: str
    data_type: str
    is_identifier: bool = False


@dataclass
class Box:
    """A rectangle: a crow's foot entity, a UML class, or an association drawn as one."""

    id: str
    title: str
    rows: List[Row]
    x: float
    y: float
    role: str


@dataclass
class Diamond:
    """The UML symbol of an association between three or more ends."""

    id: str
    label: str
    x: float
    y: float


@dataclass
class End:
    """One end of an edge.

    Crow's foot reads `min` ("0" or "1") and `max` ("1" or "N") to draw its symbols;
    UML reads `multiplicity`, the text shown at the end ("" for none).
    """

    node: str
    min: Optional[str] = None
    max: Optional[str] = None
    multiplicity: str = ""


@dataclass
class Edge:
    """A line between two nodes (the same node twice for a reflexive association)."""

    id: str
    a: End
    b: End
    label: str = ""


@dataclass
class Attachment:
    """The dashed line that hangs a UML association class on its association."""

    box: str     # id of the association class
    target: str  # id of an Edge (binary association) or of a Diamond (n-ary)


@dataclass
class Diagram:
    """Everything a notation view draws."""

    notation: str
    boxes: List[Box] = field(default_factory=list)
    diamonds: List[Diamond] = field(default_factory=list)
    edges: List[Edge] = field(default_factory=list)
    attachments: List[Attachment] = field(default_factory=list)

    def get_box(self, box_id: str) -> Optional[Box]:
        return next((b for b in self.boxes if b.id == box_id), None)

    def get_diamond(self, diamond_id: str) -> Optional[Diamond]:
        return next((d for d in self.diamonds if d.id == diamond_id), None)

    def get_edge(self, edge_id: str) -> Optional[Edge]:
        return next((e for e in self.edges if e.id == edge_id), None)


def entity_node_id(entity_id: str) -> str:
    return f"entity:{entity_id}"


def association_node_id(association_id: str) -> str:
    return f"association:{association_id}"


def uml_multiplicity(card_min: str, card_max: str) -> str:
    """UML text for a MERISE (min, max) read at the far end: (0,N) becomes 0..*."""
    upper = "*" if card_max.upper() == "N" else card_max
    if card_min == upper:
        return card_min
    return f"{card_min}..{upper}"


def _rows(attributes, mark_identifiers: bool) -> List[Row]:
    return [
        Row(name=a.name, data_type=a.get_sql_type(),
            is_identifier=mark_identifiers and a.is_primary_key)
        for a in attributes
    ]


class NotationMapper:
    """Builds the crow's foot or UML diagram of a project's MCD."""

    def __init__(self, project: Project):
        self._project = project

    def map(self, notation: str) -> Diagram:
        if notation == CROWS_FOOT:
            return self._map_crows_foot()
        if notation == UML:
            return self._map_uml()
        raise ValueError(f"unknown notation: {notation!r} (expected {CROWS_FOOT!r} or {UML!r})")

    # -- shared ---------------------------------------------------------------

    def _entity_boxes(self) -> Dict[str, Box]:
        return {
            entity.id: Box(
                id=entity_node_id(entity.id),
                title=entity.name,
                rows=_rows(entity.attributes, mark_identifiers=True),
                x=entity.x,
                y=entity.y,
                role=ENTITY,
            )
            for entity in self._project.get_all_entities()
        }

    def _links_of(self, association_id: str, entity_ids) -> list:
        """The association's links whose entity exists, in project order."""
        return [
            link for link in self._project.get_links_for_association(association_id)
            if link.entity_id in entity_ids
        ]

    # -- crow's foot ----------------------------------------------------------

    def _map_crows_foot(self) -> Diagram:
        boxes = self._entity_boxes()
        diagram = Diagram(notation=CROWS_FOOT, boxes=list(boxes.values()))

        for assoc in self._project.get_all_associations():
            links = self._links_of(assoc.id, boxes)

            if len(links) == 2 and not assoc.has_attributes():
                first, second = links
                diagram.edges.append(Edge(
                    id=assoc.id,
                    # Each end shows how many occurrences of its entity one occurrence
                    # of the other entity relates to: the other side's MERISE cardinality.
                    a=End(node=entity_node_id(first.entity_id),
                          min=second.cardinality_min, max=second.cardinality_max),
                    b=End(node=entity_node_id(second.entity_id),
                          min=first.cardinality_min, max=first.cardinality_max),
                    label=assoc.name,
                ))
                continue

            node = association_node_id(assoc.id)
            diagram.boxes.append(Box(
                id=node,
                title=assoc.name,
                rows=_rows(assoc.attributes, mark_identifiers=False),
                x=assoc.x,
                y=assoc.y,
                role=ASSOCIATIVE_ENTITY,
            ))
            for link in links:
                diagram.edges.append(Edge(
                    id=f"{assoc.id}:{link.id}",
                    # One occurrence of the associative entity involves exactly one
                    # occurrence of each participant; one participant occurrence takes
                    # part in as many occurrences as its MERISE cardinality allows.
                    a=End(node=entity_node_id(link.entity_id), min="1", max="1"),
                    b=End(node=node, min=link.cardinality_min, max=link.cardinality_max),
                ))

        return diagram

    # -- UML -------------------------------------------------------------------

    def _map_uml(self) -> Diagram:
        boxes = self._entity_boxes()
        diagram = Diagram(notation=UML, boxes=list(boxes.values()))

        for assoc in self._project.get_all_associations():
            links = self._links_of(assoc.id, boxes)
            node = association_node_id(assoc.id)

            if len(links) == 2:
                first, second = links
                diagram.edges.append(Edge(
                    id=assoc.id,
                    a=End(node=entity_node_id(first.entity_id),
                          multiplicity=uml_multiplicity(second.cardinality_min,
                                                        second.cardinality_max)),
                    b=End(node=entity_node_id(second.entity_id),
                          multiplicity=uml_multiplicity(first.cardinality_min,
                                                        first.cardinality_max)),
                    # An association class carries the association's name itself.
                    label="" if assoc.has_attributes() else assoc.name,
                ))
                if assoc.has_attributes():
                    diagram.boxes.append(self._association_class(assoc, node))
                    diagram.attachments.append(Attachment(box=node, target=assoc.id))
                continue

            # Three or more ends: a diamond. Fewer than two ends is an incomplete
            # model (validation reports it); it is drawn as a diamond with no
            # multiplicities, so that nothing disappears from the view.
            diamond_id = f"diamond:{assoc.id}"
            diagram.diamonds.append(Diamond(
                id=diamond_id,
                label="" if assoc.has_attributes() else assoc.name,
                x=assoc.x,
                y=assoc.y,
            ))
            for index, link in enumerate(links):
                multiplicity = ""
                if len(links) >= 3:
                    others = links[:index] + links[index + 1:]
                    upper = "1" if any(o.cardinality_max == "1" for o in others) else "*"
                    multiplicity = f"0..{upper}"
                diagram.edges.append(Edge(
                    id=f"{assoc.id}:{link.id}",
                    a=End(node=diamond_id),
                    b=End(node=entity_node_id(link.entity_id), multiplicity=multiplicity),
                ))
            if assoc.has_attributes():
                diagram.boxes.append(self._association_class(assoc, node))
                diagram.attachments.append(Attachment(box=node, target=diamond_id))

        return diagram

    @staticmethod
    def _association_class(assoc, node: str) -> Box:
        return Box(
            id=node,
            title=assoc.name,
            rows=_rows(assoc.attributes, mark_identifiers=False),
            x=assoc.x,
            y=assoc.y,
            role=ASSOCIATION_CLASS,
        )
