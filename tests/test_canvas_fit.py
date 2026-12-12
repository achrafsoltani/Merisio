"""Fit to View on the MCD canvas applies the zoom level it reports."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from src.models import Entity, Project
from src.utils.settings import AppSettings
from src.views.main_window import MainWindow


@pytest.fixture
def window(tmp_path):
    QApplication.instance() or QApplication([])
    w = MainWindow(settings=AppSettings(QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)))
    yield w
    w._project.modified = False
    w.close()


def test_fit_stays_within_the_zoom_limits_it_reports(window):
    project = Project()
    project.add_entity(Entity(name="Near", x=0, y=0))
    project.add_entity(Entity(name="Far", x=200_000, y=150_000))  # far too wide to fit at 25%
    window._set_project(project)
    canvas = window._mcd_canvas
    canvas.zoom_fit()
    assert canvas.get_zoom_level() == 25
    assert canvas.transform().m11() == pytest.approx(canvas.ZOOM_MIN)
    canvas.zoom_in()  # the next step starts from the zoom shown
    assert canvas.transform().m11() == pytest.approx(canvas.ZOOM_MIN * canvas.ZOOM_STEP)
