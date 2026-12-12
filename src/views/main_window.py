from PySide6.QtWidgets import (
    QMainWindow, QTabWidget, QToolBar, QStatusBar,
    QMessageBox, QFileDialog, QWidget, QVBoxLayout,
    QHBoxLayout, QPushButton, QLabel, QCheckBox, QSlider,
    QSplitter,
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QAction, QActionGroup, QKeySequence, QIcon
import os

from ..models.project import Project
from ..utils.constants import (
    APP_NAME, APP_VERSION, FILE_EXTENSION, FILE_FILTER, MSD_FILE_FILTER, OPEN_FILE_FILTER,
    NOTATION_CROWS_FOOT, NOTATION_MERISE, NOTATION_NAMES, NOTATION_UML, NOTATIONS,
)
from ..utils.settings import AppSettings
from ..utils.file_io import FileIO, ProjectLoadError
from ..controllers.mcd_controller import MCDController
from ..controllers.project_history import ProjectHistory
from ..controllers.notation_mapper import CROWS_FOOT, UML
from .mcd_canvas import MCDCanvas
from .mld_view import MLDView
from .notation_view import NotationView
from .output_panel import OutputPanel
from .sidebar.project_tree import ProjectTree
from .sidebar.properties_panel import PropertiesPanel
from .sidebar.minimap import Minimap


class MainWindow(QMainWindow):
    """Main application window — MySQL Workbench-inspired layout."""

    # Central tabs, in order
    MCD_TAB, MLD_TAB, CROW_TAB, UML_TAB = range(4)
    # The tab a project opens on: the one that draws its notation
    NOTATION_TABS = {NOTATION_MERISE: MCD_TAB, NOTATION_CROWS_FOOT: CROW_TAB, NOTATION_UML: UML_TAB}

    def __init__(self, settings: AppSettings = None):
        super().__init__()
        self._settings = settings if settings is not None else AppSettings()
        self._project = Project()
        self._project.notation = self._settings.default_notation()
        self._project_history = ProjectHistory()
        # Flag set while restoring a snapshot, so the canvas's modified signal
        # doesn't push a fresh snapshot mid-restore (which would clear redo).
        self._restoring_snapshot = False
        self._setup_ui()
        self._setup_menus()
        self._setup_toolbar()
        self._connect_signals()
        self._mcd_canvas.apply_colors(self._project.colors)
        self._show_project_notation()
        self._project_history.init(self._project)
        self._update_title()
        self._update_undo_redo_actions()

    def _setup_ui(self):
        """Set up the main UI layout with sidebar + central tabs + bottom panel."""
        self.setWindowTitle(f"{APP_NAME} {APP_VERSION}")

        icon_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "resources", "icons", "app_icon.png")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.setMinimumSize(1100, 768)

        # =====================================================================
        # Main horizontal splitter: sidebar | content
        # =====================================================================
        self._main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(self._main_splitter)

        # --- Left sidebar ---
        sidebar = QWidget()
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)

        # Minimap
        self._minimap = Minimap()
        sidebar_layout.addWidget(self._minimap)

        # Project tree
        self._project_tree = ProjectTree(self._project)
        sidebar_layout.addWidget(self._project_tree, 1)

        # Properties panel
        self._properties_panel = PropertiesPanel(self._project)
        sidebar_layout.addWidget(self._properties_panel, 1)

        sidebar.setMinimumWidth(180)
        sidebar.setMaximumWidth(320)
        self._main_splitter.addWidget(sidebar)

        # --- Right content area (vertical splitter: tabs on top, output on bottom) ---
        self._content_splitter = QSplitter(Qt.Orientation.Vertical)

        # Central tabs: MCD, MLD
        self._tabs = QTabWidget()

        # MCD tab
        mcd_widget = QWidget()
        mcd_layout = QVBoxLayout(mcd_widget)
        mcd_layout.setContentsMargins(8, 8, 8, 8)
        mcd_layout.setSpacing(8)

        # MCD toolbar
        mcd_toolbar = QHBoxLayout()
        self._add_entity_btn = QPushButton("Add Entity")
        self._add_entity_btn.clicked.connect(self._on_add_entity)
        mcd_toolbar.addWidget(self._add_entity_btn)

        self._add_assoc_btn = QPushButton("Add Association")
        self._add_assoc_btn.clicked.connect(self._on_add_association)
        mcd_toolbar.addWidget(self._add_assoc_btn)

        self._add_link_btn = QPushButton("Add Link")
        self._add_link_btn.clicked.connect(self._on_add_link)
        mcd_toolbar.addWidget(self._add_link_btn)

        self._delete_btn = QPushButton("Delete Selected")
        self._delete_btn.clicked.connect(self._on_delete_selected)
        mcd_toolbar.addWidget(self._delete_btn)

        mcd_toolbar.addStretch()

        self._show_attrs_check = QCheckBox("Show Attributes")
        self._show_attrs_check.setChecked(True)
        self._show_attrs_check.toggled.connect(self._on_toggle_attributes)
        mcd_toolbar.addWidget(self._show_attrs_check)

        self._validate_btn = QPushButton("Validate")
        self._validate_btn.clicked.connect(self._on_validate)
        mcd_toolbar.addWidget(self._validate_btn)

        mcd_layout.addLayout(mcd_toolbar)

        self._mcd_canvas = MCDCanvas(self._project)
        mcd_layout.addWidget(self._mcd_canvas)

        self._tabs.addTab(mcd_widget, "MCD Diagram")

        # MLD tab
        self._mld_view = MLDView(self._project)
        self._tabs.addTab(self._mld_view, "MLD")

        # Crow's foot and UML tabs: read-only views of the MCD, redrawn when shown
        self._crow_view = NotationView(self._project, CROWS_FOOT)
        self._tabs.addTab(self._notation_tab(self._crow_view, "crow's foot notation"), "Crow's Foot")
        self._uml_view = NotationView(self._project, UML)
        self._tabs.addTab(self._notation_tab(self._uml_view, "UML class-diagram notation"), "UML")

        self._content_splitter.addWidget(self._tabs)

        # Bottom output panel
        self._output_panel = OutputPanel(self._project)
        self._content_splitter.addWidget(self._output_panel)

        # Set initial splitter proportions (75% tabs, 25% output)
        self._content_splitter.setSizes([500, 180])

        self._main_splitter.addWidget(self._content_splitter)

        # Set initial sidebar width
        self._main_splitter.setSizes([220, 880])

        # Connect minimap to canvas
        self._minimap.set_canvas(self._mcd_canvas)

        # =====================================================================
        # Status bar
        # =====================================================================
        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)
        self._status_label = QLabel("Ready")
        self._status_bar.addWidget(self._status_label, 1)

        # Zoom controls
        round_btn_style = """
            QPushButton {
                border-radius: 10px; border: 1px solid #999;
                background-color: #f0f0f0; color: #333;
                font-weight: bold; font-size: 13px; padding: 0px;
                min-width: 20px; min-height: 20px;
            }
            QPushButton:hover { background-color: #e0e0e0; }
            QPushButton:pressed { background-color: #d0d0d0; }
        """

        self._zoom_out_btn = QPushButton("\u2212")
        self._zoom_out_btn.setFixedSize(20, 20)
        self._zoom_out_btn.setToolTip("Zoom Out (Ctrl+-)")
        self._zoom_out_btn.setStyleSheet(round_btn_style)
        self._zoom_out_btn.clicked.connect(self._on_zoom_out)
        self._status_bar.addPermanentWidget(self._zoom_out_btn)

        self._zoom_slider = QSlider(Qt.Horizontal)
        self._zoom_slider.setFixedWidth(120)
        self._zoom_slider.setMinimum(25)
        self._zoom_slider.setMaximum(400)
        self._zoom_slider.setValue(100)
        self._zoom_slider.setToolTip("Drag to zoom")
        self._zoom_slider.valueChanged.connect(self._on_zoom_slider_changed)
        self._status_bar.addPermanentWidget(self._zoom_slider)

        self._zoom_in_btn = QPushButton("+")
        self._zoom_in_btn.setFixedSize(20, 20)
        self._zoom_in_btn.setToolTip("Zoom In (Ctrl++)")
        self._zoom_in_btn.setStyleSheet(round_btn_style)
        self._zoom_in_btn.clicked.connect(self._on_zoom_in)
        self._status_bar.addPermanentWidget(self._zoom_in_btn)

        self._zoom_label = QLabel("100%")
        self._zoom_label.setFixedWidth(45)
        self._zoom_label.setAlignment(Qt.AlignCenter)
        self._status_bar.addPermanentWidget(self._zoom_label)

        self._zoom_fit_btn = QPushButton("Fit")
        self._zoom_fit_btn.setFixedSize(36, 22)
        self._zoom_fit_btn.setToolTip("Fit to View (Ctrl+0)")
        self._zoom_fit_btn.setStyleSheet("""
            QPushButton { border: 1px solid #999; border-radius: 3px;
                background-color: #f0f0f0; color: #333; padding: 2px 6px; }
            QPushButton:hover { background-color: #e0e0e0; }
            QPushButton:pressed { background-color: #d0d0d0; }
        """)
        self._zoom_fit_btn.clicked.connect(self._on_zoom_fit)
        self._status_bar.addPermanentWidget(self._zoom_fit_btn)

    @staticmethod
    def _notation_tab(view: NotationView, notation_name: str) -> QWidget:
        """A notation view under a one-line note saying where the model is edited."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)
        hint = QLabel(f"The MCD drawn in {notation_name}, read-only. "
                      "Edit the model in the MCD Diagram tab or the sidebar.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: gray; padding: 5px;")  # as the Dictionary tab's note
        layout.addWidget(hint)
        layout.addWidget(view)
        return widget

    def _setup_menus(self):
        """Set up menu bar."""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("&File")

        new_action = QAction("&New Project", self)
        new_action.setShortcut(QKeySequence.New)
        new_action.triggered.connect(self._on_new)
        file_menu.addAction(new_action)

        open_action = QAction("&Open...", self)
        open_action.setShortcut(QKeySequence.Open)
        open_action.triggered.connect(self._on_open)
        file_menu.addAction(open_action)

        import_msd_action = QAction("&Import MSD...", self)
        import_msd_action.triggered.connect(self._on_import_msd)
        file_menu.addAction(import_msd_action)

        file_menu.addSeparator()

        save_action = QAction("&Save", self)
        save_action.setShortcut(QKeySequence.Save)
        save_action.triggered.connect(self._on_save)
        file_menu.addAction(save_action)

        save_as_action = QAction("Save &As...", self)
        save_as_action.setShortcut(QKeySequence.SaveAs)
        save_as_action.triggered.connect(self._on_save_as)
        file_menu.addAction(save_as_action)

        file_menu.addSeparator()

        export_menu = file_menu.addMenu("&Export Diagram")

        export_svg_action = QAction("As &SVG...", self)
        export_svg_action.triggered.connect(self._on_export_svg)
        export_menu.addAction(export_svg_action)

        export_png_action = QAction("As &PNG...", self)
        export_png_action.triggered.connect(self._on_export_png)
        export_menu.addAction(export_png_action)

        export_pdf_action = QAction("As P&DF...", self)
        export_pdf_action.triggered.connect(self._on_export_pdf)
        export_menu.addAction(export_pdf_action)

        file_menu.addSeparator()

        properties_action = QAction("Project &Properties...", self)
        properties_action.triggered.connect(self._on_project_properties)
        file_menu.addAction(properties_action)

        file_menu.addSeparator()

        exit_action = QAction("E&xit", self)
        exit_action.setShortcut(QKeySequence.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # Edit menu
        edit_menu = menubar.addMenu("&Edit")

        self._undo_action = QAction("&Undo", self)
        self._undo_action.setShortcut(QKeySequence.Undo)
        self._undo_action.triggered.connect(self._on_undo)
        edit_menu.addAction(self._undo_action)

        self._redo_action = QAction("&Redo", self)
        self._redo_action.setShortcut(QKeySequence.Redo)
        self._redo_action.triggered.connect(self._on_redo)
        edit_menu.addAction(self._redo_action)

        edit_menu.addSeparator()

        delete_action = QAction("&Delete Selected", self)
        delete_action.setShortcut(QKeySequence.Delete)
        delete_action.triggered.connect(self._on_delete_selected)
        edit_menu.addAction(delete_action)

        # View menu
        view_menu = menubar.addMenu("&View")

        mcd_action = QAction("&MCD Diagram", self)
        mcd_action.setShortcut("Ctrl+1")
        mcd_action.triggered.connect(lambda: self._tabs.setCurrentIndex(0))
        view_menu.addAction(mcd_action)

        mld_action = QAction("M&LD", self)
        mld_action.setShortcut("Ctrl+2")
        mld_action.triggered.connect(lambda: self._tabs.setCurrentIndex(1))
        view_menu.addAction(mld_action)

        crow_action = QAction("&Crow's Foot", self)
        crow_action.setShortcut("Ctrl+3")
        crow_action.triggered.connect(lambda: self._tabs.setCurrentIndex(self.CROW_TAB))
        view_menu.addAction(crow_action)

        uml_action = QAction("&UML", self)
        uml_action.setShortcut("Ctrl+4")
        uml_action.triggered.connect(lambda: self._tabs.setCurrentIndex(self.UML_TAB))
        view_menu.addAction(uml_action)

        view_menu.addSeparator()

        self._toggle_sidebar_action = QAction("Toggle &Sidebar", self)
        self._toggle_sidebar_action.setShortcut("Ctrl+B")
        self._toggle_sidebar_action.triggered.connect(self._toggle_sidebar)
        view_menu.addAction(self._toggle_sidebar_action)

        self._toggle_output_action = QAction("Toggle &Output Panel", self)
        self._toggle_output_action.setShortcut("Ctrl+J")
        self._toggle_output_action.triggered.connect(self._toggle_output)
        view_menu.addAction(self._toggle_output_action)

        view_menu.addSeparator()

        zoom_in_action = QAction("Zoom &In", self)
        zoom_in_action.setShortcut("Ctrl++")
        zoom_in_action.triggered.connect(self._on_zoom_in)
        view_menu.addAction(zoom_in_action)

        zoom_out_action = QAction("Zoom &Out", self)
        zoom_out_action.setShortcut("Ctrl+-")
        zoom_out_action.triggered.connect(self._on_zoom_out)
        view_menu.addAction(zoom_out_action)

        zoom_reset_action = QAction("&Reset Zoom", self)
        zoom_reset_action.setShortcut("Ctrl+Shift+0")
        zoom_reset_action.triggered.connect(self._on_zoom_reset)
        view_menu.addAction(zoom_reset_action)

        zoom_fit_action = QAction("&Fit to View", self)
        zoom_fit_action.setShortcut("Ctrl+0")
        zoom_fit_action.triggered.connect(self._on_zoom_fit)
        view_menu.addAction(zoom_fit_action)

        # Model menu (new)
        model_menu = menubar.addMenu("&Model")

        validate_action = QAction("&Validate", self)
        validate_action.setShortcut("F5")
        validate_action.triggered.connect(self._on_validate)
        model_menu.addAction(validate_action)

        model_menu.addSeparator()

        gen_mld_action = QAction("Generate &MLD", self)
        gen_mld_action.triggered.connect(self._on_generate_mld)
        model_menu.addAction(gen_mld_action)

        gen_sql_action = QAction("Generate &SQL", self)
        gen_sql_action.triggered.connect(self._on_generate_sql)
        model_menu.addAction(gen_sql_action)

        # Options menu
        options_menu = menubar.addMenu("&Options")

        self._show_attributes_action = QAction("Show &Attributes", self)
        self._show_attributes_action.setCheckable(True)
        self._show_attributes_action.setChecked(True)
        self._show_attributes_action.triggered.connect(self._on_toggle_attributes)
        options_menu.addAction(self._show_attributes_action)

        options_menu.addSeparator()

        link_style_menu = options_menu.addMenu("Link Style")

        self._curved_links_action = QAction("&Curved", self)
        self._curved_links_action.setCheckable(True)
        self._curved_links_action.setChecked(True)
        self._curved_links_action.triggered.connect(lambda: self._on_link_style_changed("curved"))
        link_style_menu.addAction(self._curved_links_action)

        self._orthogonal_links_action = QAction("&Orthogonal", self)
        self._orthogonal_links_action.setCheckable(True)
        self._orthogonal_links_action.triggered.connect(lambda: self._on_link_style_changed("orthogonal"))
        link_style_menu.addAction(self._orthogonal_links_action)

        self._straight_links_action = QAction("&Straight", self)
        self._straight_links_action.setCheckable(True)
        self._straight_links_action.triggered.connect(lambda: self._on_link_style_changed("straight"))
        link_style_menu.addAction(self._straight_links_action)

        options_menu.addSeparator()

        colors_action = QAction("Diagram &Colors...", self)
        colors_action.triggered.connect(self._on_diagram_colors)
        options_menu.addAction(colors_action)

        # The notation the project opens in, saved with it (the model stays the MCD)
        notation_menu = options_menu.addMenu("Project &Notation")
        self._notation_group = QActionGroup(self)
        self._notation_actions = {}
        for notation in NOTATIONS:
            action = QAction(NOTATION_NAMES[notation], self)
            action.setCheckable(True)
            action.triggered.connect(lambda checked=False, n=notation: self._on_project_notation(n))
            self._notation_group.addAction(action)
            notation_menu.addAction(action)
            self._notation_actions[notation] = action

        options_menu.addSeparator()

        preferences_action = QAction("&Preferences...", self)
        preferences_action.triggered.connect(self._on_preferences)
        options_menu.addAction(preferences_action)

        # Help menu
        help_menu = menubar.addMenu("&Help")

        about_action = QAction("&About", self)
        about_action.triggered.connect(self._on_about)
        help_menu.addAction(about_action)

    def _setup_toolbar(self):
        """Set up the main toolbar."""
        toolbar = QToolBar("Main Toolbar")
        toolbar.setIconSize(QSize(24, 24))
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        toolbar.addAction("New").triggered.connect(self._on_new)
        toolbar.addAction("Open").triggered.connect(self._on_open)
        toolbar.addAction("Save").triggered.connect(self._on_save)
        toolbar.addSeparator()
        toolbar.addAction("Add Entity").triggered.connect(self._on_add_entity)
        toolbar.addAction("Add Association").triggered.connect(self._on_add_association)
        toolbar.addAction("Add Link").triggered.connect(self._on_add_link)
        toolbar.addSeparator()
        toolbar.addAction("Validate").triggered.connect(self._on_validate)

    def _connect_signals(self):
        """Connect signals between components."""
        # Canvas signals
        self._mcd_canvas.modified.connect(self._on_modified)
        self._mcd_canvas.zoom_changed.connect(
            lambda percentage: self._on_view_zoom_changed(self._mcd_canvas, percentage))
        for view in (self._crow_view, self._uml_view):
            view.zoom_changed.connect(
                lambda percentage, view=view: self._on_view_zoom_changed(view, percentage))
        self._mcd_canvas.selection_changed.connect(self._on_canvas_selection_changed)
        self._mld_view.mld_modified.connect(self._on_modified)
        self._tabs.currentChanged.connect(self._on_tab_changed)

        # Sidebar signals
        self._project_tree.item_selected.connect(self._on_tree_item_selected)
        self._project_tree.item_double_clicked.connect(self._on_tree_item_double_clicked)
        self._project_tree.add_entity_requested.connect(self._on_add_entity)
        self._project_tree.add_association_requested.connect(self._on_add_association)
        self._project_tree.delete_requested.connect(self._on_tree_delete)

        # Properties panel
        self._properties_panel.property_changed.connect(self._on_property_changed)
        self._properties_panel.edit_requested.connect(self._on_tree_item_double_clicked)

    # =========================================================================
    # View toggles
    # =========================================================================

    def _toggle_sidebar(self):
        sizes = self._main_splitter.sizes()
        if sizes[0] > 0:
            self._main_splitter.setSizes([0, sum(sizes)])
        else:
            self._main_splitter.setSizes([220, sum(sizes) - 220])

    def _toggle_output(self):
        sizes = self._content_splitter.sizes()
        if sizes[1] > 0:
            self._content_splitter.setSizes([sum(sizes), 0])
        else:
            self._content_splitter.setSizes([sum(sizes) - 180, 180])

    # =========================================================================
    # Sidebar handlers
    # =========================================================================

    def _on_tree_item_selected(self, item_type: str, item_id: str):
        """Handle tree selection — show properties and highlight on canvas."""
        self._properties_panel.show_item(item_type, item_id)
        self._mcd_canvas.select_item_by_id(item_type, item_id)

    def _on_tree_item_double_clicked(self, item_type: str, item_id: str):
        """Handle tree double-click or Edit button — open edit dialog."""
        if item_type == "entity":
            self._mcd_canvas.edit_entity_by_id(item_id)
        elif item_type == "association":
            self._mcd_canvas.edit_association_by_id(item_id)
        # Refresh properties panel after dialog closes
        self._properties_panel.show_item(item_type, item_id)

    def _on_tree_delete(self, item_type: str, item_id: str):
        """Handle tree delete request."""
        if item_type == "entity":
            self._mcd_canvas.delete_entity_by_id(item_id)
        elif item_type == "association":
            self._mcd_canvas.delete_association_by_id(item_id)

    def _on_canvas_selection_changed(self, item_type: str, item_id: str):
        """Handle canvas selection — update tree, properties, and dictionary."""
        if item_type and item_id:
            self._properties_panel.show_item(item_type, item_id)
            self._project_tree.select_item(item_type, item_id)
            # Highlight in dictionary
            if item_type == "entity":
                entity = self._project.get_entity(item_id)
                if entity:
                    self._output_panel.highlight_entity(entity.name)
            else:
                self._output_panel.clear_highlight()
        else:
            self._properties_panel.clear_selection()
            self._output_panel.clear_highlight()

    def _on_property_changed(self):
        """Handle property edit from sidebar."""
        self._mcd_canvas.refresh()
        self._on_modified()

    # =========================================================================
    # Model menu handlers
    # =========================================================================

    def _on_generate_mld(self):
        self._mld_view.generate_mld()
        self._tabs.setCurrentIndex(1)

    def _on_generate_sql(self):
        self._output_panel.refresh_sql()
        self._output_panel.setCurrentIndex(2)  # SQL tab in output

    # =========================================================================
    # Core handlers
    # =========================================================================

    def _update_title(self):
        title = f"{APP_NAME} {APP_VERSION}"
        title += f" - {self._project.name}"
        if self._project.modified:
            title += " *"
        self.setWindowTitle(title)
        self._update_path_status()

    def _update_path_status(self):
        if self._project.file_path:
            self._status_label.setText(f"File: {self._project.file_path}")
        else:
            self._status_label.setText("New project (not saved)")

    def _update_status(self, message: str):
        self._status_label.setText(message)

    def _on_modified(self):
        self._project.modified = True
        self._update_title()
        self._output_panel.refresh_dictionary()
        self._project_tree.refresh()
        self._minimap.refresh()
        self._refresh_notation_view()
        if not self._restoring_snapshot:
            self._project_history.push(self._project)
            self._update_undo_redo_actions()

    def _on_undo(self):
        snapshot = self._project_history.undo()
        if snapshot is None:
            return
        self._apply_snapshot(snapshot)
        self.statusBar().showMessage("Undo", 2000)

    def _on_redo(self):
        snapshot = self._project_history.redo()
        if snapshot is None:
            return
        self._apply_snapshot(snapshot)
        self.statusBar().showMessage("Redo", 2000)

    def _apply_snapshot(self, snapshot: dict):
        """Rebuild the project from a history snapshot. Suspends history push
        so the resulting modified emission doesn't loop back into a new push."""
        restored = Project.from_dict(snapshot)
        restored.file_path = self._project.file_path
        # The notation is a setting, not an edit: undo and redo leave it alone.
        restored.notation = self._project.notation
        restored.modified = True  # Conservative: any undo/redo counts as unsaved.
        self._restoring_snapshot = True
        try:
            self._set_project(restored)
        finally:
            self._restoring_snapshot = False
        self._update_undo_redo_actions()

    def _update_undo_redo_actions(self):
        self._undo_action.setEnabled(self._project_history.can_undo())
        self._redo_action.setEnabled(self._project_history.can_redo())

    def _on_tab_changed(self, index: int):
        if index == self.MLD_TAB:
            self._mld_view.generate_mld()
        self._refresh_notation_view()
        self._sync_zoom_controls()

    def _current_notation_view(self):
        """The crow's foot or UML view if its tab is showing, else None."""
        return {self.CROW_TAB: self._crow_view,
                self.UML_TAB: self._uml_view}.get(self._tabs.currentIndex())

    def _refresh_notation_view(self):
        """Redraw the crow's foot or UML view if it is showing; hidden ones are
        redrawn when their tab is opened."""
        view = self._current_notation_view()
        if view is not None:
            view.refresh()

    def _diagram_view(self):
        """The diagram that zoom and export act on: the crow's foot or UML view when
        its tab is showing, otherwise the MCD canvas."""
        return self._current_notation_view() or self._mcd_canvas

    def _set_project(self, project: Project):
        """Update all views with a new project."""
        if project.notation is None:
            # A new project, or a file that records no notation (Merisio 1.6 and
            # earlier): it opens in the user's default, saved with it from then on.
            project.notation = self._settings.default_notation()
        self._project = project
        self._output_panel.set_project(project)
        self._mcd_canvas.set_project(project)
        self._mcd_canvas.apply_colors(project.colors)
        self._mld_view.set_project(project)
        # An undo or redo keeps the crow's foot and UML views where they were.
        self._crow_view.set_project(project, keep_position=self._restoring_snapshot)
        self._uml_view.set_project(project, keep_position=self._restoring_snapshot)
        self._refresh_notation_view()
        self._project_tree.set_project(project)
        self._properties_panel.set_project(project)
        self._minimap.refresh()
        self._update_title()
        # On a fresh load (new file / open file), re-seed history so the user
        # can't undo back into the previous session. When restoring a snapshot
        # we leave the existing history intact.
        if not self._restoring_snapshot:
            self._show_project_notation()
            self._project_history.init(project)
            self._update_undo_redo_actions()

    def _show_project_notation(self):
        """Tick the project's notation in the menu and open the tab that draws it."""
        self._notation_actions[self._project.notation].setChecked(True)
        self._tabs.setCurrentIndex(self.NOTATION_TABS[self._project.notation])

    def _on_project_notation(self, notation: str):
        if notation != self._project.notation:
            self._project.notation = notation
            self._project.modified = True
            self._update_title()
            self._update_status(f"Project notation: {NOTATION_NAMES[notation]}")
        self._show_project_notation()

    def _on_preferences(self):
        from .dialogs.preferences_dialog import PreferencesDialog
        dialog = PreferencesDialog(self._settings, parent=self)
        if dialog.exec():
            dialog.apply()
            self._update_status("Preferences saved")

    def _check_save(self) -> bool:
        if not self._project.modified:
            return True
        result = QMessageBox.question(
            self, "Unsaved Changes",
            "Do you want to save changes before proceeding?",
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel,
            QMessageBox.Save
        )
        if result == QMessageBox.Save:
            return self._on_save()
        elif result == QMessageBox.Discard:
            return True
        return False

    def _on_new(self):
        if not self._check_save():
            return
        self._set_project(Project())
        self._update_status("New project created")

    def _on_open(self):
        if not self._check_save():
            return
        file_path, _ = QFileDialog.getOpenFileName(self, "Open Project", "", OPEN_FILE_FILTER)
        if file_path:
            try:
                project = FileIO.read_project(file_path)
            except ProjectLoadError as e:
                QMessageBox.critical(self, "Error", f"Failed to open project:\n{file_path}\n\n{e}")
                return
            self._set_project(project)
            self._update_status(f"Opened: {file_path}")

    def _on_import_msd(self):
        if not self._check_save():
            return
        file_path, _ = QFileDialog.getOpenFileName(self, "Import MSD File", "", MSD_FILE_FILTER)
        if file_path:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    source = f.read()
            except OSError:
                QMessageBox.critical(self, "Error", f"Failed to read file:\n{file_path}")
                return

            from ..msd import MSDParser, MSDProjectBuilder
            parser = MSDParser()
            parse_result = parser.parse(source, filename=file_path)
            builder = MSDProjectBuilder()
            project, errors = builder.build(parse_result)

            fatal_errors = [e for e in errors if e.severity == "error"]
            warnings = [e for e in errors if e.severity == "warning"]

            if fatal_errors:
                msg = "Import failed with errors:\n\n"
                msg += "\n".join(f"- {e}" for e in fatal_errors)
                if warnings:
                    msg += "\n\nWarnings:\n"
                    msg += "\n".join(f"- {e}" for e in warnings)
                QMessageBox.critical(self, "Import Error", msg)
                return

            if warnings:
                msg = "Import succeeded with warnings:\n\n"
                msg += "\n".join(f"- {e}" for e in warnings)
                QMessageBox.warning(self, "Import Warnings", msg)

            self._set_project(project)
            self._update_status(f"Imported MSD: {file_path}")
            self._mcd_canvas.zoom_fit()

    def _on_save(self) -> bool:
        if not self._project.file_path:
            return self._on_save_as()
        if FileIO.save_project(self._project, self._project.file_path):
            self._update_title()
            self._update_status(f"Saved: {self._project.file_path}")
            return True
        else:
            QMessageBox.critical(self, "Error", "Failed to save project.")
            return False

    def _on_save_as(self) -> bool:
        file_path, _ = QFileDialog.getSaveFileName(self, "Save Project", "", FILE_FILTER)
        if file_path:
            if not file_path.lower().endswith(FILE_EXTENSION):
                file_path += FILE_EXTENSION
            basename = os.path.basename(file_path)
            self._project.name = os.path.splitext(basename)[0]
            if FileIO.save_project(self._project, file_path):
                self._update_title()
                self._update_status(f"Saved: {file_path}")
                return True
            else:
                QMessageBox.critical(self, "Error", "Failed to save project.")
                return False
        return False

    def _on_export_svg(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "Export as SVG", "", "SVG Files (*.svg)")
        if file_path:
            if not file_path.endswith(".svg"):
                file_path += ".svg"
            if self._diagram_view().export_to_svg(file_path):
                self._update_status(f"Exported: {file_path}")
            else:
                QMessageBox.critical(self, "Error", "Failed to export as SVG.")

    def _on_export_png(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "Export as PNG", "", "PNG Files (*.png)")
        if file_path:
            if not file_path.endswith(".png"):
                file_path += ".png"
            if self._diagram_view().export_to_png(file_path):
                self._update_status(f"Exported: {file_path}")
            else:
                QMessageBox.critical(self, "Error", "Failed to export as PNG.")

    def _on_export_pdf(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "Export as PDF", "", "PDF Files (*.pdf)")
        if file_path:
            if not file_path.endswith(".pdf"):
                file_path += ".pdf"
            if self._diagram_view().export_to_pdf(file_path):
                self._update_status(f"Exported: {file_path}")
            else:
                QMessageBox.critical(self, "Error", "Failed to export as PDF.")

    def _on_add_entity(self):
        self._tabs.setCurrentIndex(0)
        self._mcd_canvas.add_entity_at_center()

    def _on_add_association(self):
        self._tabs.setCurrentIndex(0)
        self._mcd_canvas.add_association_at_center()

    def _on_add_link(self):
        self._tabs.setCurrentIndex(0)
        self._mcd_canvas.add_link()

    def _on_delete_selected(self):
        self._mcd_canvas.delete_selected()

    def _on_toggle_attributes(self, checked: bool):
        self._mcd_canvas.set_show_attributes(checked)
        self._crow_view.set_show_attributes(checked)
        self._uml_view.set_show_attributes(checked)
        self._refresh_notation_view()

    def _on_validate(self):
        self._output_panel.run_validation(self._project)

    def _on_project_properties(self):
        from .dialogs.project_properties_dialog import ProjectPropertiesDialog
        dialog = ProjectPropertiesDialog(self._project, parent=self)
        if dialog.exec():
            dialog.apply_to_project()
            # An undo step of its own, or undoing a later edit would also bring
            # back the old name, author and description
            self._on_modified()
            self._update_status("Project properties updated")

    def _on_about(self):
        from PySide6.QtWidgets import QSpacerItem, QSizePolicy
        msgbox = QMessageBox(self)
        msgbox.setWindowTitle(f"About {APP_NAME}")
        msgbox.setText(f"<h2>{APP_NAME}</h2><p><b>Version {APP_VERSION}</b></p>")
        msgbox.setInformativeText(
            "<p>A modern MERISE database modeling tool.</p>"
            "<p>Built with Python and PySide6.</p><br>"
            "<p><b>Author:</b> Achraf SOLTANI</p>"
        )
        spacer = QSpacerItem(450, 0, QSizePolicy.Minimum, QSizePolicy.Expanding)
        layout = msgbox.layout()
        layout.addItem(spacer, layout.rowCount(), 0, 1, layout.columnCount())
        msgbox.exec()

    def _on_link_style_changed(self, style: str):
        self._curved_links_action.setChecked(style == "curved")
        self._orthogonal_links_action.setChecked(style == "orthogonal")
        self._straight_links_action.setChecked(style == "straight")
        self._mcd_canvas.set_link_style(style)

    def _on_diagram_colors(self):
        from .dialogs.color_settings_dialog import ColorSettingsDialog
        dialog = ColorSettingsDialog(self._project, parent=self)
        if dialog.exec():
            dialog.apply_to_project()
            self._mcd_canvas.apply_colors(self._project.colors)
            # An undo step of its own: now that snapshots are copies, undoing a later
            # edit would otherwise also bring back the colours from before the change.
            self._on_modified()
            self._update_status("Diagram colors updated")

    def _on_zoom_in(self):
        self._diagram_view().zoom_in()

    def _on_zoom_out(self):
        self._diagram_view().zoom_out()

    def _on_zoom_reset(self):
        self._diagram_view().zoom_reset()

    def _on_zoom_fit(self):
        self._diagram_view().zoom_fit()

    def _on_view_zoom_changed(self, view, percentage: int):
        # Each diagram keeps its own zoom; the status bar shows the visible one's.
        if view is self._diagram_view():
            self._on_zoom_changed(percentage)

    def _sync_zoom_controls(self):
        self._on_zoom_changed(self._diagram_view().get_zoom_level())

    def _on_zoom_changed(self, percentage: int):
        self._zoom_label.setText(f"{percentage}%")
        self._zoom_slider.blockSignals(True)
        self._zoom_slider.setValue(percentage)
        self._zoom_slider.blockSignals(False)

    def _on_zoom_slider_changed(self, value: int):
        self._diagram_view()._apply_zoom(value / 100.0)

    def closeEvent(self, event):
        if self._check_save():
            event.accept()
        else:
            event.ignore()
