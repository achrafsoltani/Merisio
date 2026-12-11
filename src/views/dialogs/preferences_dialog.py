from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QVBoxLayout

from ...utils.constants import NOTATION_NAMES, NOTATIONS
from ...utils.settings import AppSettings


class PreferencesDialog(QDialog):
    """The user's settings, kept between sessions and shared by every project."""

    def __init__(self, settings: AppSettings, parent=None):
        super().__init__(parent)
        self._settings = settings
        self.setWindowTitle("Preferences")
        self.setMinimumWidth(460)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self._notation_combo = QComboBox()
        for notation in NOTATIONS:
            self._notation_combo.addItem(NOTATION_NAMES[notation], notation)
        self._notation_combo.setCurrentIndex(NOTATIONS.index(settings.default_notation()))
        form.addRow("Notation of new projects:", self._notation_combo)
        layout.addLayout(form)

        note = QLabel(
            "Each project saves its own notation (Options > Project Notation) and opens in it. "
            "This default is given to new projects, and to files that record no notation, "
            "such as those saved by Merisio 1.6 and earlier.")
        note.setWordWrap(True)
        note.setStyleSheet("color: gray;")
        layout.addWidget(note)
        layout.addStretch()

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def apply(self):
        """Save the dialog's values in the settings."""
        self._settings.set_default_notation(self._notation_combo.currentData())
