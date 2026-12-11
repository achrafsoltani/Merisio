"""Settings kept between sessions for the user, as opposed to those saved in a project."""

from typing import Optional

from PySide6.QtCore import QSettings

from .constants import NOTATION_MERISE, NOTATIONS

DEFAULT_NOTATION_KEY = "projects/default_notation"


class AppSettings:
    """The user's Merisio settings, stored by QSettings under the organisation and
    application name "Merisio" (on Linux, ~/.config/Merisio/Merisio.conf)."""

    def __init__(self, settings: Optional[QSettings] = None):
        self._settings = settings if settings is not None else QSettings("Merisio", "Merisio")

    def default_notation(self) -> str:
        """The notation given to new projects, and to projects saved without one."""
        value = self._settings.value(DEFAULT_NOTATION_KEY, NOTATION_MERISE)
        return value if value in NOTATIONS else NOTATION_MERISE

    def set_default_notation(self, notation: str) -> None:
        if notation not in NOTATIONS:
            raise ValueError(f"unknown notation: {notation!r} (expected one of {', '.join(NOTATIONS)})")
        self._settings.setValue(DEFAULT_NOTATION_KEY, notation)
        self._settings.sync()
