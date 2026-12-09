"""The mapping of an MCD onto crow's foot and UML notation (no Qt involved).

MERISE writes a cardinality next to the entity it describes; crow's foot and UML
write it at the far end of a binary relationship. These tests pin that swap, the
reification rules of crow's foot, and the multiplicities UML shows on a diamond.
"""

import pytest

from src.controllers.notation_mapper import (
    ASSOCIATION_CLASS, ASSOCIATIVE_ENTITY, CROWS_FOOT, ENTITY, UML, NotationMapper,
    association_node_id, entity_node_id, uml_multiplicity,
)
from src.models import Association, Attribute, Entity, Link, Project


def entity(project, name, *attributes):
    item = Entity(name=name, attributes=list(attributes))
    project.add_entity(item)
    return item


def association(project, name, links, attributes=()):
    """links: (entity, min, max) triples, in order."""
    item = Association(name=name, attributes=list(attributes))
    project.add_association(item)
    for target, card_min, card_max in links:
        project.add_link(Link(entity_id=target.id, association_id=item.id,
                              cardinality_min=card_min, cardinality_max=card_max))
    return item


def end_of(edge, node):
    return edge.a if edge.a.node == node else edge.b


@pytest.fixture
def places():
    """Customer (1,N) places Order (1,1): a customer places one or more orders,
    an order is placed by exactly one customer."""
    project = Project()
    customer = entity(project, "Customer", Attribute("customer_id", "INT", is_primary_key=True),
                      Attribute("email", "VARCHAR", 100))
    order = entity(project, "Order", Attribute("order_id", "INT", is_primary_key=True))
    assoc = association(project, "places", [(customer, "1", "N"), (order, "1", "1")])
    return project, customer, order, assoc


class TestUmlMultiplicity:
    @pytest.mark.parametrize("card_min, card_max, expected", [
        ("0", "1", "0..1"),
        ("1", "1", "1"),
        ("0", "N", "0..*"),
        ("1", "N", "1..*"),
        ("1", "n", "1..*"),
    ])
    def test_merise_pairs(self, card_min, card_max, expected):
        assert uml_multiplicity(card_min, card_max) == expected


class TestCrowsFoot:
    def test_binary_association_is_a_line_with_swapped_cardinalities(self, places):
        project, customer, order, assoc = places
        diagram = NotationMapper(project).map(CROWS_FOOT)

        assert [b.title for b in diagram.boxes] == ["Customer", "Order"]
        assert len(diagram.edges) == 1
        edge = diagram.edges[0]
        assert edge.label == "places"
        # At the Customer end: how many customers one order has, Order's (1,1).
        at_customer = end_of(edge, entity_node_id(customer.id))
        assert (at_customer.min, at_customer.max) == ("1", "1")
        # At the Order end: how many orders one customer has, Customer's (1,N).
        at_order = end_of(edge, entity_node_id(order.id))
        assert (at_order.min, at_order.max) == ("1", "N")

    def test_identifiers_and_types(self, places):
        project, *_ = places
        customer = NotationMapper(project).map(CROWS_FOOT).boxes[0]
        assert [(r.name, r.data_type, r.is_identifier) for r in customer.rows] == [
            ("customer_id", "INT", True),
            ("email", "VARCHAR(100)", False),
        ]

    def test_association_with_attributes_becomes_an_associative_entity(self):
        project = Project()
        order = entity(project, "Order")
        product = entity(project, "Product")
        assoc = association(project, "contains", [(order, "1", "N"), (product, "0", "N")],
                            [Attribute("quantity", "INT", is_primary_key=True)])
        diagram = NotationMapper(project).map(CROWS_FOOT)

        node = association_node_id(assoc.id)
        box = diagram.get_box(node)
        assert box.role == ASSOCIATIVE_ENTITY and box.title == "contains"
        # An association's attributes are never shown as identifiers.
        assert [(r.name, r.is_identifier) for r in box.rows] == [("quantity", False)]
        assert len(diagram.edges) == 2
        for edge, (card_min, card_max) in zip(diagram.edges, [("1", "N"), ("0", "N")]):
            # Exactly one participant per occurrence of the associative entity...
            assert (edge.a.min, edge.a.max) == ("1", "1")
            # ...and the participant's MERISE cardinality at the associative entity.
            assert edge.b.node == node
            assert (edge.b.min, edge.b.max) == (card_min, card_max)
            assert edge.label == ""

    def test_ternary_association_becomes_an_associative_entity(self):
        project = Project()
        a, b, c = (entity(project, name) for name in "ABC")
        assoc = association(project, "r", [(a, "0", "N"), (b, "0", "N"), (c, "1", "1")])
        diagram = NotationMapper(project).map(CROWS_FOOT)

        assert diagram.get_box(association_node_id(assoc.id)).role == ASSOCIATIVE_ENTITY
        assert [e.a.node for e in diagram.edges] == [entity_node_id(x.id) for x in (a, b, c)]

    def test_reflexive_association_joins_an_entity_to_itself(self):
        project = Project()
        employee = entity(project, "Employee")
        association(project, "manages", [(employee, "0", "1"), (employee, "0", "N")])
        edge = NotationMapper(project).map(CROWS_FOOT).edges[0]
        assert edge.a.node == edge.b.node == entity_node_id(employee.id)
        assert (edge.a.max, edge.b.max) == ("N", "1")

    def test_incomplete_association_stays_visible(self):
        project = Project()
        lone = entity(project, "Lone")
        assoc = association(project, "orphan", [(lone, "0", "N")])
        diagram = NotationMapper(project).map(CROWS_FOOT)
        assert diagram.get_box(association_node_id(assoc.id)) is not None
        assert len(diagram.edges) == 1


class TestUml:
    def test_binary_association_has_swapped_multiplicities(self, places):
        project, customer, order, _ = places
        diagram = NotationMapper(project).map(UML)

        edge = diagram.edges[0]
        assert edge.label == "places"
        assert end_of(edge, entity_node_id(customer.id)).multiplicity == "1"
        assert end_of(edge, entity_node_id(order.id)).multiplicity == "1..*"
        assert diagram.diamonds == [] and diagram.attachments == []

    def test_association_with_attributes_gets_an_association_class(self):
        project = Project()
        order = entity(project, "Order")
        product = entity(project, "Product")
        assoc = association(project, "contains", [(order, "1", "N"), (product, "0", "N")],
                            [Attribute("quantity", "INT")])
        diagram = NotationMapper(project).map(UML)

        edge = diagram.get_edge(assoc.id)
        assert edge.label == ""  # the class carries the name
        assert end_of(edge, entity_node_id(order.id)).multiplicity == "0..*"
        assert end_of(edge, entity_node_id(product.id)).multiplicity == "1..*"
        box = diagram.get_box(association_node_id(assoc.id))
        assert box.role == ASSOCIATION_CLASS and box.title == "contains"
        assert [(x.box, x.target) for x in diagram.attachments] == [(box.id, assoc.id)]

    def test_ternary_multiplicities_say_only_what_merise_implies(self):
        project = Project()
        student = entity(project, "Student")
        course = entity(project, "Course")
        slot = entity(project, "Slot")
        assoc = association(project, "attends",
                            [(student, "0", "N"), (course, "1", "N"), (slot, "1", "1")])
        diagram = NotationMapper(project).map(UML)

        diamond = diagram.get_diamond(f"diamond:{assoc.id}")
        assert diamond.label == "attends"
        multiplicities = {e.b.node: e.b.multiplicity for e in diagram.edges}
        # A slot takes part in one link at most, so any combination that includes
        # a slot occurs at most once: the other two ends are bounded by 1.
        assert multiplicities[entity_node_id(student.id)] == "0..1"
        assert multiplicities[entity_node_id(course.id)] == "0..1"
        # Nothing bounds the number of slots per (student, course) pair, and no
        # MERISE minimum turns into a UML lower bound.
        assert multiplicities[entity_node_id(slot.id)] == "0..*"
        assert all(e.a.node == diamond.id and e.a.multiplicity == "" for e in diagram.edges)

    def test_ternary_with_attributes_hangs_its_class_on_the_diamond(self):
        project = Project()
        a, b, c = (entity(project, name) for name in "ABC")
        assoc = association(project, "uses", [(a, "0", "N"), (b, "0", "N"), (c, "0", "N")],
                            [Attribute("hours", "INT")])
        diagram = NotationMapper(project).map(UML)

        diamond_id = f"diamond:{assoc.id}"
        assert diagram.get_diamond(diamond_id).label == ""
        assert [(x.box, x.target) for x in diagram.attachments] == [
            (association_node_id(assoc.id), diamond_id)]
        assert {e.b.multiplicity for e in diagram.edges} == {"0..*"}

    def test_identifiers_are_marked_for_the_id_modifier(self, places):
        project, *_ = places
        customer = NotationMapper(project).map(UML).boxes[0]
        assert [r.is_identifier for r in customer.rows] == [True, False]

    def test_incomplete_association_is_a_diamond_without_multiplicities(self):
        project = Project()
        lone = entity(project, "Lone")
        assoc = association(project, "orphan", [(lone, "0", "N")])
        diagram = NotationMapper(project).map(UML)
        assert diagram.get_diamond(f"diamond:{assoc.id}") is not None
        assert [e.b.multiplicity for e in diagram.edges] == [""]


def test_link_to_a_missing_entity_is_ignored(places):
    project, customer, order, assoc = places
    project.add_link(Link(entity_id="no-such-entity", association_id=assoc.id))
    for notation in (CROWS_FOOT, UML):
        diagram = NotationMapper(project).map(notation)
        nodes = {n for e in diagram.edges for n in (e.a.node, e.b.node)}
        assert entity_node_id("no-such-entity") not in nodes


def test_boxes_keep_the_mcd_positions(places):
    project, customer, *_ = places
    customer.x, customer.y = 120.0, -40.0
    for notation in (CROWS_FOOT, UML):
        box = NotationMapper(project).map(notation).get_box(entity_node_id(customer.id))
        assert (box.x, box.y, box.role) == (120.0, -40.0, ENTITY)


def test_unknown_notation_is_refused():
    with pytest.raises(ValueError, match="unknown notation"):
        NotationMapper(Project()).map("chen")
