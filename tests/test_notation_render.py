"""Drawing and exporting the crow's foot and UML diagrams, from Python and the CLI."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import subprocess
import sys
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QGraphicsPathItem, QGraphicsPolygonItem

from src.export.renderer import HeadlessRenderer
from src.models import Association, Attribute, Entity, Link, Project
from src.utils.file_io import FileIO
from src.views.notation_scene import Z_LINE, NotationBoxItem, build_notation_scene

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module", autouse=True)
def app():
    return QApplication.instance() or QApplication([])


def add_association(project, name, x, y, links, attributes=()):
    assoc = Association(name=name, x=x, y=y, attributes=list(attributes))
    project.add_association(assoc)
    for target, card_min, card_max in links:
        project.add_link(Link(entity_id=target.id, association_id=assoc.id,
                              cardinality_min=card_min, cardinality_max=card_max))
    return assoc


@pytest.fixture
def project():
    """Every awkward case at once: two relationships between the same pair, a
    reflexive one, an association with attributes and a ternary one."""
    p = Project()
    employee = Entity(name="Employee", x=0, y=0, attributes=[
        Attribute("emp_id", "INT", is_primary_key=True), Attribute("name", "VARCHAR", 60)])
    team = Entity(name="Team", x=400, y=0, attributes=[Attribute("team_id", "INT", is_primary_key=True)])
    skill = Entity(name="Skill", x=200, y=300, attributes=[Attribute("skill_id", "INT", is_primary_key=True)])
    for e in (employee, team, skill):
        p.add_entity(e)
    add_association(p, "member_of", 200, 0, [(employee, "1", "N"), (team, "0", "N")])
    add_association(p, "leads", 200, -60, [(employee, "0", "N"), (team, "1", "1")])
    add_association(p, "manages", 0, -120, [(employee, "0", "1"), (employee, "0", "N")])
    add_association(p, "rated", 200, 150, [(employee, "0", "N"), (team, "0", "N"), (skill, "1", "1")],
                    [Attribute("level", "INT")])
    return p


def lines(scene):
    return [i for i in scene.items() if isinstance(i, QGraphicsPathItem) and i.zValue() == Z_LINE]


def boxes(scene):
    return {i.box.title: i for i in scene.items() if isinstance(i, NotationBoxItem)}


@pytest.mark.parametrize("notation", ["crow", "uml"])
def test_every_entity_and_association_is_drawn(project, notation):
    scene = build_notation_scene(project, notation)
    titles = set(boxes(scene))
    assert {"Employee", "Team", "Skill"} <= titles
    if notation == "crow":
        # Associations with attributes or more than two ends become entities.
        assert "rated" in titles
    else:
        assert "rated" in titles  # the association class
        assert len([i for i in scene.items() if isinstance(i, QGraphicsPolygonItem)]) == 1


@pytest.mark.parametrize("notation", ["crow", "uml"])
def test_relationships_between_the_same_entities_do_not_overlap(project, notation):
    scene = build_notation_scene(project, notation)
    # member_of and leads both run from Employee to Team: two distinct horizontal lines.
    horizontal = sorted(
        round(path.path().elementAt(0).y, 1) for path in (item for item in lines(scene))
        if path.path().elementCount() == 2
        and abs(path.path().elementAt(0).y - path.path().elementAt(1).y) < 0.01
    )
    assert len(horizontal) == 2 and horizontal[0] != horizontal[1]


def test_reflexive_association_is_a_loop_outside_its_box(project):
    scene = build_notation_scene(project, "uml")
    employee = boxes(scene)["Employee"]
    rect = employee.sceneBoundingRect()
    loops = [item for item in lines(scene) if item.path().elementCount() == 5]
    assert len(loops) == 1
    path = loops[0].path()
    corner = path.elementAt(2)
    assert not rect.contains(corner.x, corner.y)
    start, end = path.elementAt(0), path.elementAt(4)
    assert rect.adjusted(-1, -1, 1, 1).contains(start.x, start.y)
    assert rect.adjusted(-1, -1, 1, 1).contains(end.x, end.y)


def test_hiding_attributes_leaves_only_titles(project):
    scene = build_notation_scene(project, "crow", show_attributes=False)
    assert {item.height for item in boxes(scene).values()} == {NotationBoxItem.COMPACT_HEIGHT}


@pytest.mark.parametrize("notation, title, expected", [
    ("crow", "Merisio Crow", ["Employee", "member_of", "PK", "VARCHAR(60)", "rated", "level"]),
    ("uml", "Merisio UML Class Diagram", ["emp_id : INT {id}", "1..*", "0..1", "leads", "level : INT"]),
])
def test_svg_export(project, tmp_path, notation, title, expected):
    path = tmp_path / f"{notation}.svg"
    assert HeadlessRenderer(project, notation=notation).export_svg(str(path))
    svg = path.read_text(encoding="utf-8")
    assert f"<title>{title}" in svg
    for text in expected:
        assert text in svg, text


@pytest.mark.parametrize("notation", ["merise", "crow", "uml"])
def test_png_and_pdf_export(project, tmp_path, notation):
    renderer = HeadlessRenderer(project, notation=notation)
    png, pdf = tmp_path / "d.png", tmp_path / "d.pdf"
    assert renderer.export_png(str(png), scale=1.0)
    assert renderer.export_pdf(str(pdf))
    assert png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert pdf.read_bytes()[:5] == b"%PDF-"


def test_empty_project_exports_nothing(tmp_path):
    assert not HeadlessRenderer(Project(), notation="uml").export_png(str(tmp_path / "e.png"))


def test_unknown_notation_is_refused():
    with pytest.raises(ValueError, match="unknown notation"):
        HeadlessRenderer(Project(), notation="chen")


def run_cli(*args):
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    return subprocess.run([sys.executable, str(ROOT / "cli.py"), *args],
                          capture_output=True, text=True, cwd=ROOT, env=env, timeout=120)


def test_cli_exports_each_notation(project, tmp_path):
    model = tmp_path / "model.merisio"
    assert FileIO.save_project(project, str(model))
    for notation, marker in (("crow", "PK"), ("uml", "{id}")):
        out = tmp_path / f"{notation}.svg"
        result = run_cli(str(model), "export", "--notation", notation, "--format", "svg",
                         "-o", str(out))
        assert result.returncode == 0, result.stderr
        assert marker in out.read_text(encoding="utf-8")


def test_cli_rejects_an_unknown_notation(project, tmp_path):
    model = tmp_path / "model.merisio"
    assert FileIO.save_project(project, str(model))
    result = run_cli(str(model), "export", "--notation", "chen", "--format", "svg",
                     "-o", str(tmp_path / "x.svg"))
    assert result.returncode == 2
    assert "invalid choice" in result.stderr
