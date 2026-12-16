"""The MLD tab: its constraints and the width of its columns."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from src.models import Association, Attribute, Entity, Link, Project
from src.views.mld_view import MLDView


def one_to_one_project():
    project = Project()
    person = Entity(name="Person", attributes=[Attribute("person_id", "INT", is_primary_key=True),
                                               Attribute("email", "VARCHAR", size=100)])
    passport = Entity(name="Passport", attributes=[Attribute("passport_id", "INT", is_primary_key=True)])
    holds = Association(name="holds")
    for entity in (person, passport):
        project.add_entity(entity)
    project.add_association(holds)
    project.add_link(Link(entity_id=person.id, association_id=holds.id, cardinality_min="0", cardinality_max="1"))
    project.add_link(Link(entity_id=passport.id, association_id=holds.id, cardinality_min="1", cardinality_max="1"))
    return project


def rows(view):
    tree = view._tree
    return {(tree.topLevelItem(i).text(0), tree.topLevelItem(i).child(j).text(0)):
            tree.topLevelItem(i).child(j)
            for i in range(tree.topLevelItemCount()) for j in range(tree.topLevelItem(i).childCount())}


def test_a_one_to_one_key_is_shown_unique_and_not_null():
    QApplication.instance() or QApplication([])
    view = MLDView(one_to_one_project())
    view.generate_mld()
    assert rows(view)[("PASSPORT", "fk_person_person_id")].text(2) == "FK, NOT NULL, UNIQUE"


def test_long_types_are_not_cut_short():
    QApplication.instance() or QApplication([])
    view = MLDView(one_to_one_project())
    view.generate_mld()
    tree, header = view._tree, view._tree.header()
    assert rows(view)[("PERSON", "email")].text(1) == "VARCHAR(100)"
    for section in range(3):
        assert header.sectionSize(section) >= tree.sizeHintForColumn(section)
    assert header.sectionSize(1) > tree.fontMetrics().horizontalAdvance("VARCHAR(100)")
