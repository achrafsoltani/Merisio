"""The Crow's Foot and UML tabs of the main window."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QFileDialog

from src.models import Association, Attribute, Entity, Link, Project
from src.views.main_window import MainWindow
from src.views.notation_scene import NotationBoxItem


@pytest.fixture(scope="module")
def window():
    app = QApplication.instance() or QApplication([])
    w = MainWindow()
    yield w
    w._project.modified = False  # no "save changes?" prompt, which would block offscreen
    w.close()


@pytest.fixture
def project():
    p = Project()
    customer = Entity(name="Customer", x=0, y=0, attributes=[
        Attribute("customer_id", "INT", is_primary_key=True)])
    order = Entity(name="Order", x=400, y=0, attributes=[
        Attribute("order_id", "INT", is_primary_key=True)])
    places = Association(name="places", x=200, y=0)
    for item in (customer, order):
        p.add_entity(item)
    p.add_association(places)
    p.add_link(Link(entity_id=customer.id, association_id=places.id, cardinality_min="1", cardinality_max="N"))
    p.add_link(Link(entity_id=order.id, association_id=places.id, cardinality_min="1", cardinality_max="1"))
    p.modified = False
    return p


def titles(view):
    return sorted(i.box.title for i in view.scene().items() if isinstance(i, NotationBoxItem))


def test_tabs_and_shortcuts(window):
    assert [window._tabs.tabText(i) for i in range(window._tabs.count())] == [
        "MCD Diagram", "MLD", "Crow's Foot", "UML"]
    shortcuts = {a.text(): a.shortcut().toString() for a in window.menuBar().actions()[2].menu().actions()}
    assert shortcuts["&Crow's Foot"] == "Ctrl+3"
    assert shortcuts["&UML"] == "Ctrl+4"


def test_a_tab_is_drawn_when_opened(window, project):
    window._tabs.setCurrentIndex(window.MCD_TAB)
    window._set_project(project)
    assert titles(window._uml_view) == []  # hidden tabs wait until they are shown
    window._tabs.setCurrentIndex(window.UML_TAB)
    assert titles(window._uml_view) == ["Customer", "Order"]
    window._tabs.setCurrentIndex(window.CROW_TAB)
    assert titles(window._crow_view) == ["Customer", "Order"]


def test_the_visible_tab_follows_changes(window, project):
    window._set_project(project)
    window._tabs.setCurrentIndex(window.CROW_TAB)
    project.get_all_entities()[0].name = "Client"
    window._on_modified()
    assert titles(window._crow_view) == ["Client", "Order"]


def test_show_attributes_applies_to_the_tabs(window, project):
    window._set_project(project)
    window._tabs.setCurrentIndex(window.UML_TAB)
    window._on_toggle_attributes(False)
    try:
        heights = {i.height for i in window._uml_view.scene().items() if isinstance(i, NotationBoxItem)}
        assert heights == {NotationBoxItem.COMPACT_HEIGHT}
    finally:
        window._on_toggle_attributes(True)


def test_zoom_acts_on_the_visible_diagram(window, project):
    window._set_project(project)
    window._tabs.setCurrentIndex(window.MCD_TAB)
    mcd_zoom = window._mcd_canvas.get_zoom_level()
    window._tabs.setCurrentIndex(window.CROW_TAB)
    window._crow_view.zoom_reset()
    window._on_zoom_in()
    assert window._crow_view.get_zoom_level() == 120
    assert window._zoom_label.text() == "120%"
    assert window._mcd_canvas.get_zoom_level() == mcd_zoom
    window._tabs.setCurrentIndex(window.MCD_TAB)
    assert window._zoom_label.text() == f"{mcd_zoom}%"
    window._crow_view.zoom_reset()


def test_export_writes_the_visible_diagram(window, project, tmp_path, monkeypatch):
    window._set_project(project)
    target = tmp_path / "diagram.svg"
    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        staticmethod(lambda *args, **kwargs: (str(target), "")))
    window._tabs.setCurrentIndex(window.UML_TAB)
    window._on_export_svg()
    svg = target.read_text(encoding="utf-8")
    assert "customer_id : INT {id}" in svg and "1..*" in svg

    window._tabs.setCurrentIndex(window.MCD_TAB)
    window._on_export_svg()
    assert "{id}" not in target.read_text(encoding="utf-8")


def test_undo_keeps_the_view_where_it_was(window, project):
    window._set_project(project)
    window._tabs.setCurrentIndex(window.UML_TAB)
    assert window._uml_view._centre_next is False
    project.get_all_entities()[0].name = "Client"
    project.modified = True
    window._on_modified()
    window._on_undo()
    assert window._uml_view._centre_next is False
    assert titles(window._uml_view) == ["Customer", "Order"]
