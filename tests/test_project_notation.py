"""A project's notation: saved in its file, given the user's default when it records none,
and the tab the project opens on."""

import json
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication, QFileDialog

from src.models import Attribute, Entity, Project
from src.utils.constants import NOTATIONS
from src.utils.file_io import FileIO, ProjectLoadError
from src.utils.settings import DEFAULT_NOTATION_KEY, AppSettings
from src.views.dialogs.preferences_dialog import PreferencesDialog
from src.views.main_window import MainWindow

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def settings(tmp_path):
    return AppSettings(QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat))


@pytest.fixture
def make_window(settings):
    QApplication.instance() or QApplication([])
    windows = []

    def make(default=None):
        if default:
            settings.set_default_notation(default)
        window = MainWindow(settings=settings)
        windows.append(window)
        return window

    yield make
    for window in windows:
        window._project.modified = False  # no "save changes?" prompt, which would block offscreen
        window.close()


def saved(project, path):
    assert FileIO.save_project(project, str(path))
    return path


def open_file(window, path, monkeypatch):
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args, **kwargs: (str(path), ""))
    window._on_open()


# The project file

def test_a_project_records_no_notation_until_one_is_chosen():
    project = Project()
    assert project.notation is None
    assert "notation" not in project.to_dict()


@pytest.mark.parametrize("notation", NOTATIONS)
def test_the_notation_is_saved_in_the_file(tmp_path, notation):
    project = Project()
    project.notation = notation
    path = saved(project, tmp_path / "p.merisio")
    assert json.loads(path.read_text(encoding="utf-8"))["notation"] == notation
    assert FileIO.read_project(str(path)).notation == notation


def test_a_file_from_merisio_1_6_opens_without_a_notation(tmp_path):
    data = Project().to_dict()
    data["version"] = "2.2"  # as Merisio 1.6 wrote it: no "notation" key
    path = tmp_path / "old.merisio"
    path.write_text(json.dumps(data), encoding="utf-8")
    assert FileIO.read_project(str(path)).notation is None


def test_an_unknown_notation_is_refused(tmp_path):
    data = Project().to_dict()
    data["notation"] = "chen"
    path = tmp_path / "bad.merisio"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ProjectLoadError, match="unknown notation"):
        FileIO.read_project(str(path))


# The user's settings

def test_the_default_notation_is_merise_until_changed(settings):
    assert settings.default_notation() == "merise"
    settings.set_default_notation("crow")
    assert settings.default_notation() == "crow"


def test_a_damaged_setting_falls_back_to_merise(tmp_path):
    raw = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    raw.setValue(DEFAULT_NOTATION_KEY, "chen")
    assert AppSettings(raw).default_notation() == "merise"


def test_an_unknown_default_is_refused(settings):
    with pytest.raises(ValueError, match="unknown notation"):
        settings.set_default_notation("chen")
    assert settings.default_notation() == "merise"


# The window

@pytest.mark.parametrize("notation", NOTATIONS)
def test_a_new_project_takes_the_default_and_opens_on_its_tab(make_window, notation):
    window = make_window(default=notation)
    for _ in range(2):  # the first project, then File > New
        assert window._project.notation == notation
        assert window._tabs.currentIndex() == MainWindow.NOTATION_TABS[notation]
        assert window._notation_actions[notation].isChecked()
        assert not window._project.modified
        window._on_new()


def test_a_file_opens_in_its_own_notation(make_window, tmp_path, monkeypatch):
    project = Project()
    project.notation = "crow"
    path = saved(project, tmp_path / "crow.merisio")
    window = make_window(default="uml")
    open_file(window, path, monkeypatch)
    assert window._project.notation == "crow"
    assert window._tabs.currentIndex() == MainWindow.CROW_TAB
    assert window._notation_actions["crow"].isChecked()


def test_a_file_without_a_notation_opens_in_the_default(make_window, tmp_path, monkeypatch):
    path = saved(Project(), tmp_path / "old.merisio")
    window = make_window(default="uml")
    open_file(window, path, monkeypatch)
    assert window._project.notation == "uml"
    assert window._tabs.currentIndex() == MainWindow.UML_TAB
    assert not window._project.modified  # opening it changes nothing on disk...
    assert "notation" not in json.loads(path.read_text(encoding="utf-8"))
    assert window._on_save()  # ...until it is saved, which records the notation
    assert json.loads(path.read_text(encoding="utf-8"))["notation"] == "uml"


def test_choosing_a_notation_switches_the_tab_and_is_saved(make_window, tmp_path, monkeypatch):
    path = saved(Project(), tmp_path / "p.merisio")
    window = make_window()
    open_file(window, path, monkeypatch)
    assert window._tabs.currentIndex() == MainWindow.MCD_TAB
    window._notation_actions["uml"].trigger()
    assert window._project.notation == "uml"
    assert window._tabs.currentIndex() == MainWindow.UML_TAB
    assert window._project.modified
    assert window._on_save()
    assert json.loads(path.read_text(encoding="utf-8"))["notation"] == "uml"


def test_choosing_the_current_notation_only_shows_its_tab(make_window):
    window = make_window()
    window._tabs.setCurrentIndex(MainWindow.MLD_TAB)
    window._notation_actions["merise"].trigger()
    assert window._tabs.currentIndex() == MainWindow.MCD_TAB
    assert window._notation_actions["merise"].isChecked()
    assert not window._project.modified


def test_undo_and_redo_leave_the_notation_alone(make_window):
    window = make_window()
    window._project.add_entity(Entity(name="Customer", attributes=[
        Attribute("customer_id", "INT", is_primary_key=True)]))
    window._on_modified()  # as the canvas does after an edit
    window._notation_actions["crow"].trigger()
    window._on_undo()
    assert not window._project.get_all_entities()
    window._on_redo()
    assert [e.name for e in window._project.get_all_entities()] == ["Customer"]
    assert window._project.notation == "crow"
    assert window._notation_actions["crow"].isChecked()


def test_preferences_set_the_default_for_new_projects_only(make_window, settings, monkeypatch):
    window = make_window()

    def choose_uml(dialog):
        dialog._notation_combo.setCurrentIndex(NOTATIONS.index("uml"))
        return True

    monkeypatch.setattr(PreferencesDialog, "exec", choose_uml)
    window._on_preferences()
    assert settings.default_notation() == "uml"
    assert window._project.notation == "merise"  # the open project keeps its own
    window._on_new()
    assert window._project.notation == "uml"


def test_the_preferences_dialog_shows_the_current_default(settings):
    QApplication.instance() or QApplication([])
    settings.set_default_notation("crow")
    assert PreferencesDialog(settings)._notation_combo.currentData() == "crow"


# The command line

def run_cli(*args):
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    return subprocess.run([sys.executable, str(ROOT / "cli.py"), *args],
                          capture_output=True, text=True, cwd=ROOT, env=env, timeout=120)


@pytest.fixture
def uml_project_file(tmp_path):
    project = Project()
    project.add_entity(Entity(name="Customer", attributes=[
        Attribute("customer_id", "INT", is_primary_key=True)]))
    project.notation = "uml"
    return saved(project, tmp_path / "uml.merisio")


def test_cli_export_draws_the_projects_notation_unless_told_otherwise(uml_project_file, tmp_path):
    out = tmp_path / "d.svg"
    result = run_cli(str(uml_project_file), "export", "--format", "svg", "-o", str(out))
    assert result.returncode == 0, result.stderr
    assert "<title>Merisio UML Class Diagram" in out.read_text(encoding="utf-8")
    result = run_cli(str(uml_project_file), "export", "--notation", "merise", "--format", "svg",
                     "-o", str(out))
    assert result.returncode == 0, result.stderr
    assert "<title>Merisio MCD Diagram" in out.read_text(encoding="utf-8")


def test_cli_info_shows_the_notation(uml_project_file, tmp_path):
    assert "Notation:     UML\n" in run_cli(str(uml_project_file), "info").stdout
    old = saved(Project(), tmp_path / "old.merisio")
    assert "Notation:     (none recorded)\n" in run_cli(str(old), "info").stdout
