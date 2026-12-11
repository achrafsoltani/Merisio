"""Shared test set-up."""

import tempfile

from PySide6.QtCore import QSettings

# Keep every QSettings the tests create (the window's AppSettings among them) away from
# the user's own ~/.config/Merisio, in a folder of its own for this test run.
_SETTINGS_DIR = tempfile.mkdtemp(prefix="merisio-test-settings-")
for _format in (QSettings.Format.NativeFormat, QSettings.Format.IniFormat):
    QSettings.setPath(_format, QSettings.Scope.UserScope, _SETTINGS_DIR)
