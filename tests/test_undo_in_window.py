"""Undo and redo in the main window, for edits whose state used to leak into the history."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from src.models import Entity
from src.utils.settings import AppSettings
from src.views.dialogs.color_settings_dialog import ColorSettingsDialog
from src.views.main_window import MainWindow


@pytest.fixture
def window(tmp_path):
    QApplication.instance() or QApplication([])
    settings = AppSettings(QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat))
    w = MainWindow(settings=settings)
    yield w
    w._project.modified = False  # no "save changes?" prompt, which would block offscreen
    w.close()


def test_undo_and_redo_a_column_rename_in_the_mld(window):
    # The rename dialog's own path: the model call, then the view's signal
    window._project.set_mld_column_name("CLIENT", "id_client", "client_id")
    window._mld_view.mld_modified.emit()
    window._on_undo()
    assert window._project.get_mld_column_name("CLIENT", "id_client") == "id_client"
    window._on_redo()
    assert window._project.get_mld_column_name("CLIENT", "id_client") == "client_id"


def test_a_colour_change_is_an_undo_step_of_its_own(window, monkeypatch):
    original = window._project.colors["entity_fill"]
    monkeypatch.setattr(ColorSettingsDialog, "exec", lambda self: True)
    monkeypatch.setattr(ColorSettingsDialog, "apply_to_project",
                        lambda self: self._project.colors.update(entity_fill="#FF0000"))
    window._on_diagram_colors()
    window._project.add_entity(Entity(name="Customer"))
    window._on_modified()  # as the canvas does after an edit
    window._on_undo()  # undoes the entity only
    assert not window._project.get_all_entities()
    assert window._project.colors["entity_fill"] == "#FF0000"
    window._on_undo()  # then the colour change
    assert window._project.colors["entity_fill"] == original


def test_a_project_properties_change_is_an_undo_step_of_its_own(window, monkeypatch):
    from src.views.dialogs.project_properties_dialog import ProjectPropertiesDialog
    monkeypatch.setattr(ProjectPropertiesDialog, "exec", lambda self: True)
    monkeypatch.setattr(ProjectPropertiesDialog, "apply_to_project",
                        lambda self: setattr(self._project, "name", "Shop"))
    window._on_project_properties()
    window._project.add_entity(Entity(name="Customer"))
    window._on_modified()
    window._on_undo()  # undoes the entity only
    assert not window._project.get_all_entities()
    assert window._project.name == "Shop"
    window._on_undo()  # then the new name
    assert window._project.name == "Untitled Project"
