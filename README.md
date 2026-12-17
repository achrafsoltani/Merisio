# Merisio

A modern MERISE database modeling tool built with Python and PySide6.

![Version](https://img.shields.io/badge/version-1.7.0-blue)
![License](https://img.shields.io/badge/license-GPL%20v2-green)
![Python](https://img.shields.io/badge/python-3.11+-yellow)

## Features

- **MCD Editor** - Visual diagram editor for entities, associations, and links
  - Drag-and-drop positioning
  - Multi-selection and deletion
  - Cardinalities: (0,1), (0,N), (1,1), (1,N)
  - Link styles: Curved (Catmull-Rom smoothed), Orthogonal (L-routing), Straight
  - Toggle attribute visibility
  - Zoom controls with slider (25%-400%)
  - Customizable colors for entities, associations, and links
- **Link Editing** *(v1.6.0)* - Reshape relation paths interactively
  - Waypoint handles to drag bend points; segment-midpoint handles to insert new bends
  - Magnetic snap during drag, orthogonal segment-axis-lock
  - "Tidy Up Link" to collapse near-collinear waypoints, "Straighten Link" to wipe them all
  - Draggable cardinality label position (stored as `card_t` in the file format)
  - Curves bow outward away from the diagram centroid
- **Undo / Redo** *(v1.6.0)* - Ctrl+Z / Ctrl+Shift+Z covering every change to the model (drag, edit, waypoints, labels, MLD column renames, colours, project properties); snapshot-based 100-entry history
- **Left Sidebar** - MySQL Workbench-inspired collapsible panel (Ctrl+B)
  - Minimap: bird's eye diagram overview with click-to-navigate
  - Project Tree: entities and associations navigator with selection sync
  - Properties Panel: view and edit selected entity, association, or link
  - Link cardinality inline editing (Min/Max dropdowns)
  - Edit button opens full entity/association dialog
- **Bottom Output Panel** - Collapsible panel (Ctrl+J)
  - Dictionary: attribute overview with selection highlighting
  - Validation: model validation results (F5 to validate)
  - SQL: the generated PostgreSQL DDL
- **Crow's Foot and UML Views** *(v1.7.0)* - Two read-only tabs that draw the MCD in crow's foot notation and as a UML class diagram, redrawn from the model on the MCD's layout
  - Each binary association's cardinalities move to the far end of the line, where these notations write them, with the same meaning
  - Each project opens in the notation it records (Options > Project Notation); new projects take the default set in Options > Preferences
  - Crow's foot: an association with attributes, or with three or more entities, becomes an associative entity
  - UML: an association with attributes gets an association class; one of three or more entities is drawn with a diamond, whose multiplicities state only what the MERISE cardinalities imply
- **MSD Text Format** - Write a model as text in MSD (Merisio Schema Definition) and turn it into a diagram with File > Import MSD or `merisio-cli <file.msd> parse`; the entities and associations are laid out automatically
- **Export** - Export diagrams to SVG, PNG, or PDF formats, from the MCD, Crow's Foot or UML tab
- **CLI Tool** (`merisio-cli`) - Command-line interface for batch processing
  - Validate MCD models
  - Generate PostgreSQL DDL
  - Inspect MLD tables
  - Export diagrams (PNG, SVG, PDF) headlessly, in MERISE, crow's foot or UML notation
  - Convert MSD text files into projects
- **MLD View** - Logical Data Model with table/column tree view
  - Follows the MERISE rules for every association: one-to-many (with its attributes), one-to-one, many-to-many, three or more entities, reflexive associations and composite keys
  - Shows each column's `PK`, `FK`, `NOT NULL` and `UNIQUE` constraints
  - Editable column names (right-click or double-click to rename)
  - Custom names saved in project and used in SQL generation
- **SQL Generation** - PostgreSQL DDL built from the MLD: tables, primary keys, `NOT NULL` and `UNIQUE` constraints, and foreign keys added once every table exists; the test suite runs the generated SQL on PostgreSQL 18
- **Project Management** - Save/load projects in `.merisio` JSON format (file format v2.3)
- **Options Menu** - Show/hide attributes, link style, diagram colors, project notation, preferences

## Screenshots

![MCD Editor](resources/screenshots/mcd-editor.png)
*MCD Editor (v1.7.0) — the e-commerce example, [`examples/ecommerce.merisio`](examples/ecommerce.merisio), with the sidebar, the canvas and the SQL preview*

![Crow's Foot tab](resources/screenshots/crows-foot.png)
*The same model in the Crow's Foot tab*

![UML tab](resources/screenshots/uml.png)
*The same model in the UML tab*

## Man Pages

Man pages are provided for both binaries:

```bash
# Install system-wide (requires root)
sudo python build.py install-man

# Then use:
man merisio
man merisio-cli

# Uninstall
sudo python build.py uninstall-man
```

You can also read them directly from the source tree:

```bash
man ./man/merisio.1
man ./man/merisio-cli.1
```

## Requirements

- Python 3.11+
- PySide6

## Installation

### Pre-built Binaries

Download the latest release from the [Releases](https://github.com/AchrafSoltani/Merisio/releases) page.

**Linux:**
- `Merisio-linux-x64.tar.gz` - Portable archive
- `merisio_x.y.z_amd64.deb` - Debian/Ubuntu package

**Windows:**
- `Merisio-windows-x64.zip` - Portable archive

#### Linux Installation

**From .deb package (Debian/Ubuntu):**
```bash
sudo dpkg -i merisio_1.7.0_amd64.deb
```
This installs both `merisio` (GUI) and `merisio-cli` (CLI) to `/usr/bin/`.

**From archive:**
```bash
tar -xzvf Merisio-linux-x64.tar.gz
cd Merisio-linux-x64
./Merisio        # GUI
./merisio-cli    # CLI
```

### From Source

```bash
git clone https://github.com/AchrafSoltani/Merisio.git
cd Merisio
./run.sh                            # creates .venv on first run, then launches the GUI
```

Manual setup (any args after `python main.py` are forwarded by `run.sh`):

```bash
python3 -m venv .venv
source .venv/bin/activate           # Linux/macOS — or .venv\Scripts\activate on Windows
pip install -r requirements.txt
python main.py
```

## Building from Source

### Prerequisites

```bash
pip install pyinstaller
```

### Build Commands

```bash
# Activate virtual environment
source .venv/bin/activate   # Linux/macOS
# or: .venv\Scripts\activate  # Windows

# Build both GUI and CLI (default)
python build.py build-all

# Build GUI only
python build.py build

# Build CLI only
python build.py build-cli

# Create .ico from PNG (Windows, requires ImageMagick)
python build.py ico

# Install/uninstall man pages (Linux, requires root)
sudo python build.py install-man
sudo python build.py uninstall-man

# Clean build files
python build.py clean
```

**Output:**
- `dist/Merisio` (GUI) and `dist/merisio-cli` (CLI) on Linux
- `dist\Merisio.exe` and `dist\merisio-cli.exe` on Windows

## Usage

Both binaries support `--help` and `--version`:

```bash
merisio --help          # Print usage and exit
merisio --version       # Print version and exit
merisio-cli --help      # Print CLI usage and exit
merisio-cli --version   # Print CLI version and exit
```

### GUI Workflow

To explore a complete model first, open [`examples/ecommerce.merisio`](examples/ecommerce.merisio) with File > Open.

1. **Create Entities** - Right-click on the MCD canvas or use the toolbar to add entities
2. **Create Associations** - Add associations to define relationships between entities
3. **Link Them** - Connect entities to associations with cardinalities
4. **Use the Sidebar** - Browse entities/associations in the project tree, inspect and edit properties in the properties panel
5. **View MLD** - Switch to MLD tab to see the logical model (double-click columns to rename)
6. **View in Crow's Foot or UML** - Switch to the Crow's Foot or UML tab to see the same model in those notations
7. **Validate** - Model > Validate (F5) or check the Validation tab in the output panel
8. **Generate SQL** - Model > Generate SQL shows the PostgreSQL DDL in the output panel's SQL tab
9. **Save Project** - File > Save to save your work

### CLI Usage

The `merisio-cli` tool allows you to work with `.merisio` project files from the command line, useful for CI pipelines and scripting. Its `parse` command reads an MSD text file instead.

```bash
merisio-cli <file> <command> [options]
```

| Command | Description |
|---------|-------------|
| `info` | Show project metadata and statistics |
| `validate` | Validate the MCD model (exit code 1 on errors) |
| `sql` | Generate PostgreSQL DDL |
| `mld` | Show the logical data model (MLD tables) |
| `export` | Export diagram to PNG, SVG, or PDF, in MERISE, crow's foot or UML notation |
| `parse` | Convert an MSD text file into a `.merisio` project |

**Examples:**

```bash
# Show project info
merisio-cli project.merisio info

# Validate and fail CI on errors
merisio-cli project.merisio validate

# Generate SQL to stdout or file
merisio-cli project.merisio sql
merisio-cli project.merisio sql -o schema.sql

# View MLD tables
merisio-cli project.merisio mld

# Export diagram
merisio-cli project.merisio export --format png -o diagram.png
merisio-cli project.merisio export --format svg -o diagram.svg
merisio-cli project.merisio export --format pdf -o diagram.pdf
merisio-cli project.merisio export --format png -o diagram.png --scale 3.0

# Export in another notation than the one the project records
merisio-cli project.merisio export --notation crow --format svg -o crows-foot.svg
merisio-cli project.merisio export --notation uml --format png -o uml.png

# Convert an MSD text file into schema.merisio, or into the file named by -o
merisio-cli schema.msd parse
merisio-cli schema.msd parse -o project.merisio
```

### MSD Text Format

A model can also be written as text, in MSD (Merisio Schema Definition), and opened with File > Import MSD or converted with `merisio-cli schema.msd parse`; Merisio lays out the diagram. A `*` marks an identifier, and each `link` gives an entity's cardinality in an association:

```
# A small shop
project {
    name: Shop
}

entity Customer {
    *customer_id: INT
    name: VARCHAR(100)
}

entity Order {
    *order_id: INT
    order_date: DATE
}

association places {
}

link Customer (0,N) places
link Order (1,1) places
```

The full syntax is in [documentation.md](documentation.md#msd-text-format).

### Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| Ctrl+N | New Project |
| Ctrl+O | Open Project |
| Ctrl+S | Save Project |
| Ctrl+Shift+S | Save As |
| Ctrl+Z | Undo |
| Ctrl+Shift+Z | Redo |
| Ctrl+B | Toggle Sidebar |
| Ctrl+J | Toggle Output Panel |
| F5 | Validate Model |
| Ctrl+1 | MCD Tab |
| Ctrl+2 | MLD Tab |
| Ctrl+3 | Crow's Foot Tab |
| Ctrl+4 | UML Tab |
| Delete | Delete Selected |
| Ctrl+Scroll | Zoom In/Out |
| Ctrl++ | Zoom In |
| Ctrl+- | Zoom Out |
| Ctrl+0 | Fit to View |
| Ctrl+Shift+0 | Reset Zoom (100%) |

### Options Menu

| Option | Description |
|--------|-------------|
| Show Attributes | Toggle attribute visibility in MCD entities/associations |
| Link Style > Curved | Bezier curve links (default) |
| Link Style > Orthogonal | Right-angle links |
| Link Style > Straight | Direct line links |
| Diagram Colors | Customize colors for entities, associations, and links |
| Project Notation | The notation the project opens in: MERISE, Crow's Foot or UML, saved with the project |
| Preferences | The notation given to new projects, kept between sessions |

## Project Structure

```
Merisio/
├── main.py                 # GUI entry point
├── cli.py                  # CLI entry point (merisio-cli)
├── build.py                # Build script for PyInstaller
├── requirements.txt        # Python dependencies
├── run.sh                  # Launcher: creates .venv on first run, then starts the GUI
├── examples/
│   └── ecommerce.merisio   # Example project
├── docs/                   # GitHub Pages site
├── packaging/              # Linux integration files
│   ├── merisio.desktop                                # Desktop entry
│   ├── com.github.achrafsoltani.Merisio.yml           # Flatpak manifest
│   └── com.github.achrafsoltani.Merisio.metainfo.xml  # AppStream metadata
├── snap/
│   └── snapcraft.yaml      # Snap package manifest
├── man/
│   ├── merisio.1           # GUI man page
│   └── merisio-cli.1       # CLI man page
├── resources/
│   ├── icons/
│   │   ├── app_icon.svg    # Vector icon
│   │   └── app_icon.png    # PNG icon (256x256)
│   └── screenshots/        # Images used in this README
├── src/
│   ├── models/             # Data models (Entity, Association, Link, Project)
│   ├── views/              # UI components (Canvas, Dialogs, Views)
│   │   ├── sidebar/        # Left sidebar (Minimap, Project Tree, Properties Panel)
│   │   └── output_panel.py # Bottom output panel (Dictionary, Validation, SQL)
│   ├── controllers/        # Business logic (MLD transformer, SQL generator, notation mapper, undo history)
│   ├── export/             # Headless diagram renderer (used by CLI)
│   ├── msd/                # MSD text format: lexer, parser, project builder, layout
│   └── utils/              # Utilities, constants, theme, settings
├── tests/                  # pytest suite
└── .github/
    └── workflows/
        └── build.yml       # GitHub Actions CI/CD
```

## File Format

Merisio uses a JSON-based project format with the `.merisio` extension:

```json
{
  "version": "2.3",
  "metadata": {
    "name": "Project Name",
    "description": "Project description",
    "author": "Author Name",
    "created_at": "2026-01-20T10:00:00",
    "modified_at": "2026-02-01T15:30:00"
  },
  "mcd": {
    "entities": [...],
    "associations": [...],
    "links": [...]
  },
  "mld": {
    "column_overrides": { "TABLE.original_col": "renamed_col" }
  },
  "colors": {
    "entity_fill": "#E3F2FD",
    "entity_border": "#1976D2",
    "association_fill": "#FFF3E0",
    "association_border": "#F57C00",
    "link_color": "#000000"
  },
  "notation": "merise"
}
```

The optional `notation`, added in format 2.3, is the notation the project opens in: `merise`, `crow` or `uml`. Merisio checks a file when it opens it, and refuses one whose attributes have an unknown data type or an invalid size, giving the reason. [documentation.md](documentation.md#file-format) gives the full schema.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for version history and release notes.

## License

GNU GPL v2

## Author

**Achraf SOLTANI**
Email: achraf.soltani@pm.me
GitHub: [@AchrafSoltani](https://github.com/AchrafSoltani)

## Acknowledgments

Inspired by the original [AnalyseSI](https://launchpad.net/analysesi) Java project.
