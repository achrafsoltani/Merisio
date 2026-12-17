# Changelog

All notable changes to Merisio will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed
- `merisio-cli --help` and the `merisio-cli(1)` man page no longer say that every command reads `.msd` files: only `parse` does, and the other commands take a `.merisio` project.
- The `merisio(1)` man page now documents File > Import MSD and the MSD text format.

## [1.7.0] - 2026-12-16

### Added
- Crow's Foot and UML tabs (Ctrl+3 and Ctrl+4) draw the MCD in crow's foot notation and as a UML class diagram. They are read-only, are redrawn from the model when shown and whenever it changes, and keep the MCD's layout. Each binary association becomes a line whose cardinalities move to the far end, where these notations write them. In crow's foot, an association with attributes, or with three or more entities, becomes an associative entity. In UML, an association with attributes gets an association class, and one of three or more entities is drawn with a diamond whose multiplicities state only what the MERISE cardinalities imply. Identifiers are marked `PK` in crow's foot and `{id}` in UML.
- `merisio-cli export --notation crow` and `--notation uml` export these views headlessly. Without `--notation`, export draws the notation the project records, or the MCD if it records none, as before.
- Each project records the notation it opens in, MERISE, Crow's Foot or UML, chosen in Options > Project Notation and saved in its file; opening the project shows that notation's tab, while the model is still edited in MERISE. New projects take the default notation set in the new Options > Preferences dialog, and so do files that record none, such as those of Merisio 1.6 and earlier. `merisio-cli info` shows the notation.

### Fixed
- On a desktop with a dark colour scheme, much of the interface was unreadable: table and tree rows alternated between dark and light, and the text of the MLD, the dictionary, the project tree, the SQL preview and dialog fields was near-white on light backgrounds. Merisio now sets a complete light palette of its own, and white rows alternating with light grey in every table and tree, so its light theme no longer mixes with the desktop's colours.
- On a dark desktop, the icons of dialog buttons came from the desktop's icon theme and were nearly invisible on Merisio's light buttons; dialog buttons now carry text only.
- Undo did not revert a column renamed in the MLD tab, nor a waypoint moved, added or removed on a link: the undo history shared these values with the open project, so each change reached the earlier steps as well. The history now keeps copies of its own, and a change of diagram colours is an undo step of its own, as the documentation already stated.
- Undoing an edit also brought back the project's previous name, author and description when they had been changed before it in Project Properties; such a change is now an undo step of its own.
- Fit to View on the MCD could scale the diagram beyond the 25% to 400% zoom range while the status bar showed a value within it, so the following zoom steps started from the wrong level.
- The MLD and the SQL now follow the MERISE rules for every association. A one-to-one association produced no foreign key, and the relationship vanished; its key now goes into the table on the (1,1) side, NOT NULL and unique. The attributes of a one-to-many association went into a table of their own, beside the foreign key; they now go into the table that receives the key. An association of three or more entities with a maximum cardinality of 1 produced both foreign keys and a table; it now gets its table only. A reflexive one-to-many association produced nothing; it now gives a foreign key to the same table.
- The generated SQL failed on PostgreSQL for a reflexive many-to-many association, for two associations between the same entities (a column named twice), and for a reference to an entity with a composite key (one foreign key per column). Column names that clash now take the association's name, or a number, as a suffix, and a composite key is referenced by one foreign key over all its columns.
- Foreign keys from a (1,1) side were nullable in the SQL although the MLD showed them NOT NULL, and a column renamed in the MLD tab kept its old name in the SQL when its table's name had a space or a hyphen. The SQL is now built from the MLD itself.
- The MLD tab cut long column types short, such as `VARCHAR(100)`; its name, type and constraint columns now widen to fit.

### Changed
- File > Export Diagram and the zoom controls act on the diagram of the current tab: the crow's foot or UML view on its own tab, and the MCD on the MCD and MLD tabs, as before.
- File format **v2.3** adds the optional `notation`. Earlier files load unchanged; Merisio 1.6 opens 2.3 files and ignores the notation.
- The GitHub Release now waits for the snap build, without depending on its success, so the `.snap` is attached to the release; it never was, as the release finished before the snap was built.

## [1.6.1] - 2026-11-24

### Security
- Project files are now validated when they are opened: each attribute's type must be one of Merisio's data types and its size a positive integer. A crafted `.merisio` file could previously place arbitrary SQL statements in the generated script, and `validate` did not notice. Such files are now refused, with the reason.

### Fixed
- Save As now writes `.merisio` files. Since v1.1.0 it gave new projects the extension `.asip`, which the Open dialog's filter hid ([#1](https://github.com/achrafsoltani/Merisio/issues/1)). The Open dialog now also lists `*.asip`, so projects saved that way can still be opened.
- The generated SQL now runs on PostgreSQL. Names that PostgreSQL reserves, such as `order` or `user`, are quoted; foreign keys are added once every table exists, so the order of the tables no longer matters, even when two tables reference each other; and `DOUBLE` is written `DOUBLE PRECISION`. The bundled e-commerce example previously created only 5 of its 8 tables.
- The MSD parser no longer hangs, consuming memory without limit, on a missing `}` or on a keyword used as a name. The keywords `project`, `entity`, `association` and `link` can now name attributes, entities and associations, a missing `}` is reported as such, and parsing stops after 100 errors.
- Opening an invalid project now explains why it failed, in the editor and in `merisio-cli`.
- The minimap no longer prints a traceback when the application closes.
- The Flatpak manifest, which was not valid YAML and used a source type that flatpak-builder does not support, now builds on Flathub's PySide base app with the KDE 6.11 runtime.

### Changed
- Foreign keys are generated as `ALTER TABLE … ADD FOREIGN KEY` statements after the tables, instead of inside `CREATE TABLE`.
- The release archives and the `.deb` package now include the GPL v2 licence text (`LICENSE`).
- Continuous integration runs the test suite, including the generated SQL on PostgreSQL 18, before building, test-builds the Flatpak, and uses the Node 24 versions of its actions.

## [1.6.0] - 2026-05-17

### Added
- **Undo / Redo** — Ctrl+Z and Ctrl+Shift+Z in the Edit menu, status-bar feedback on each action. Snapshot-based: every modification pushes a `project.to_dict()` snapshot onto a bounded 100-entry stack, so it covers waypoint drags, label slides, field edits, colour changes — everything that flips `project.modified`. Opening or creating a project re-seeds history so undo can't cross into a previous session.
- Draggable link geometry — select a link to reveal waypoint handles (drag to move a bend) and segment-midpoint handles (drag to insert a new waypoint). Constant on-screen pixel size at any zoom.
- Magnetic snap during waypoint drag — within 20 scene units of the line through its neighbours, the cursor sticks to that line.
- Orthogonal segment-axis-lock — when the dragged segment is clearly horizontal or vertical (≥3:1 aspect) on an orthogonal-style link, the cursor's non-perpendicular axis locks to the segment midpoint so the inserted waypoint produces a clean rectangular detour.
- Right-click waypoint menu — "Remove waypoint", "Tidy Up Link" (collapse waypoints within 40 units of their neighbour line, iterates until stable), "Straighten Link" (wipe all waypoints).
- Conditional "Tidy Up Link" and "Straighten Link" entries on the link's own right-click menu (shown only when waypoints exist).
- Draggable cardinality label — the "1,N" / "0,1" box slides along the link's path; the position is stored as `card_t` in the `.merisio` file and survives save/reload.
- Wider link hit-area (8 scene units around the visible 1 px stroke) so thin links are easy to click without changing their appearance.

### Changed
- Curved single-segment links now bend *away* from the diagram's visual centroid, so mirrored links never bow inward through other items.
- Curved multi-waypoint links use a Catmull-Rom cubic Bezier spline (C¹-continuous at every waypoint) instead of per-segment quadratic Bezier — no kink at joins, clean re-routing when a waypoint is removed.
- Orthogonal multi-waypoint links use one-corner-per-segment (L-shape) routing instead of two-corner Z-routing, producing a clean staircase. Single-segment orthogonal links keep the centred Z corner.
- File format bumped to **v2.2**: `Link` now carries `waypoints: list[list[float]]` (absolute scene coordinates) and `card_t: float` (label position along the path). Both fields default such that v2.1 files load unchanged.

## [1.5.0] - 2026-03-25

### Added
- Properties panel Edit button opens full entity/association dialog
- Link cardinality inline editing (Min/Max dropdowns) in properties panel
- Canvas emits selection_changed for links

### Changed
- Native Qt combo box rendering instead of custom CSS (cleaner on KDE/GNOME)

## [1.4.3] - 2026-03-25

### Fixed
- SQL tab auto-generates when selected in output panel
- Dictionary highlights selected entity's attributes in blue
- Canvas selection propagates highlight to dictionary

## [1.4.2] - 2026-03-25

### Fixed
- Minimap viewport tracking verified working with zoom/scroll
- Click-to-navigate in minimap verified working

## [1.4.1] - 2026-03-25

### Fixed
- Bidirectional sync between canvas, project tree, and properties panel
- Canvas selection updates tree highlight and properties
- Tree selection highlights item on canvas and centres view
- Fixed private method access in MCDCanvas (added public wrappers)
- Fixed project tree using correct API (get_all_entities/associations)
- Fixed properties panel attribute type field (data_type not type)

## [1.4.0] - 2026-03-25

### Added
- MySQL Workbench-inspired layout with QSplitter-based design
- Left sidebar: minimap (bird's eye diagram overview), project tree (entities/associations navigator), properties panel
- Bottom output panel with Dictionary, Validation, and SQL Preview tabs
- Model menu: Validate (F5), Generate MLD, Generate SQL
- Toggle sidebar (Ctrl+B) and output panel (Ctrl+J)
- Enhanced toolbar: Add Entity, Add Association, Add Link, Validate

### Changed
- Replaced flat 4-tab layout (Dictionary, MCD, MLD, SQL) with sidebar + central tabs + bottom panel
- Dictionary moved from top-level tab to bottom output panel
- Toned down theme: neutral grey buttons, subtle tab accents, native Qt combo box rendering

## [1.3.1] - 2026-02-06

### Added
- Man pages for `merisio(1)` and `merisio-cli(1)`
- `--help` and `--version` flags for the GUI binary (`merisio`)
- `--version` flag for the CLI binary (`merisio-cli`)
- Build commands: `install-man`, `uninstall-man` for system-wide man page installation

## [1.3.0] - 2026-02-06

### Added
- CLI tool (`merisio-cli`) for batch processing `.merisio` files without the GUI
  - `info` — show project metadata and statistics
  - `validate` — validate the MCD model (exit code 1 on errors)
  - `sql` — generate PostgreSQL DDL to stdout or file (`-o`)
  - `mld` — show the logical data model (MLD tables)
  - `export` — export diagram to PNG, SVG, or PDF (`--format`, `-o`, `--scale`)
- Headless diagram renderer (`src/export/renderer.py`) for offscreen export
- Build commands: `build-cli` (CLI only), `build-all` (GUI + CLI)
- `.deb` package now installs both `/usr/bin/merisio` and `/usr/bin/merisio-cli`
- Windows zip now includes both `Merisio.exe` and `merisio-cli.exe`
- Auto-size entity and association boxes to fit names using font metrics

### Changed
- Default `python build.py` now builds both GUI and CLI
- MCD tab opens by default on startup

## [1.2.0] - 2026-02-01

### Added
- Zoom controls in MCD canvas with limits (25%-400%)
- Zoom slider and round +/- buttons in status bar
- Zoom menu items in View menu with keyboard shortcuts (Ctrl++, Ctrl+-, Ctrl+0, Ctrl+Shift+0)
- Export diagram feature: File > Export Diagram (SVG, PNG, PDF formats)
- Customizable diagram colors: Options > Diagram Colors
- Color settings stored per-project in `.merisio` file

### Changed
- Project file format updated to version 2.1 with colors section
- Item position changes now mark project as modified (prompts save on close)

## [1.1.0] - 2026-01-21

### Added
- MLD column renaming (right-click or double-click to rename)
- Column overrides saved in project file under `mld.column_overrides`
- SQL generator uses renamed columns
- Options menu with "Show Attributes" toggle
- Link Style submenu: Curved, Orthogonal, Straight
- Project properties dialog (File > Project Properties)
- Project metadata: name, description, author, timestamps

### Changed
- MLD changes mark project as modified (star in title bar)
- Renamed project from "AnalyseSI" to "Merisio"
- Changed file extension to `.merisio`

## [1.0.0] - 2026-01-20

### Added
- Initial release
- MCD Editor with visual diagram editing
  - Entities with attributes
  - Associations with carrying attributes
  - Links with cardinalities (0,1), (0,N), (1,1), (1,N)
  - Drag-and-drop positioning
  - Multi-selection and deletion
- Data Dictionary tab with overview of all attributes
- MLD View with auto-generated logical model
- SQL View with PostgreSQL CREATE TABLE statements
- Project save/load in JSON format
- Light gray UI theme (Beekeeper Studio inspired)
- App icon (stylized M with nodes)
- Linux desktop integration
- Keyboard shortcuts (Ctrl+1-4 for tabs, Ctrl+N/O/S for file operations)

[1.7.0]: https://github.com/AchrafSoltani/Merisio/compare/v1.6.1...v1.7.0
[1.6.1]: https://github.com/AchrafSoltani/Merisio/compare/v1.6.0...v1.6.1
[1.6.0]: https://github.com/AchrafSoltani/Merisio/compare/v1.5.0...v1.6.0
[1.5.0]: https://github.com/AchrafSoltani/Merisio/compare/v1.4.3...v1.5.0
[1.4.3]: https://github.com/AchrafSoltani/Merisio/compare/v1.4.2...v1.4.3
[1.4.2]: https://github.com/AchrafSoltani/Merisio/compare/v1.4.1...v1.4.2
[1.4.1]: https://github.com/AchrafSoltani/Merisio/compare/v1.4.0...v1.4.1
[1.4.0]: https://github.com/AchrafSoltani/Merisio/compare/v1.3.1...v1.4.0
[1.3.1]: https://github.com/AchrafSoltani/Merisio/compare/v1.3.0...v1.3.1
[1.3.0]: https://github.com/AchrafSoltani/Merisio/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/AchrafSoltani/Merisio/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/AchrafSoltani/Merisio/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/AchrafSoltani/Merisio/releases/tag/v1.0.0
