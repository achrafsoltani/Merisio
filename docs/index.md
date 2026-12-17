---
layout: default
---

# Merisio

A modern **MERISE database modeling tool** built with Python and PySide6.

Create MCD (Conceptual Data Model) diagrams, automatically generate MLD (Logical Data Model) views, and export PostgreSQL SQL scripts — from the GUI or the command line.

![MCD Editor](mcd-editor.png)

*The MCD editor with the e-commerce example, which you can [download](https://github.com/AchrafSoltani/Merisio/raw/main/examples/ecommerce.merisio) and open with File > Open.*

---

## Download

<a href="https://github.com/AchrafSoltani/Merisio/releases/latest" class="btn">Download Latest Release</a>

### Available formats:
- **Linux**: `.tar.gz` (portable) or `.deb` (Debian/Ubuntu)
- **Windows**: `.zip` (portable)

All packages include both the GUI application (`merisio`) and the CLI tool (`merisio-cli`).

---

## Features

### MCD Editor
- Visual diagram editor for entities, associations, and links
- MySQL Workbench-inspired layout: collapsible sidebar (minimap, project tree, properties panel) + central canvas + bottom output panel
- Drag-and-drop positioning, multi-selection, rubber-band selection
- Cardinalities: (0,1), (0,N), (1,1), (1,N) with inline editing
- Link styles: Curved (Catmull-Rom smoothed), Orthogonal (L-routing), Straight
- Toggle attribute visibility, customisable diagram colours
- Zoom controls (25%–400%)
- Export diagrams to SVG, PNG, or PDF
- `--help` and `--version` flags

### Crow's Foot and UML Views (v1.7.0)
- Two read-only tabs draw the MCD in crow's foot notation and as a UML class diagram, redrawn from the model on the MCD's layout
- Each binary association's cardinalities move to the far end of the line, where these notations write them, with the same meaning
- Each project opens in the notation it records, chosen in Options > Project Notation; new projects take the default set in Options > Preferences
- Crow's foot turns an association with attributes, or with three or more entities, into an associative entity
- UML gives an association with attributes an association class, and draws one of three or more entities with a diamond whose multiplicities state only what the MERISE cardinalities imply
- Both views export to SVG, PNG or PDF, from their tab or with `merisio-cli export --notation crow|uml`

![Crow's Foot tab](crows-foot.png)

![UML tab](uml.png)

### Editing Relation Links (v1.6.0)
- **Draggable waypoints** — select a link to reveal handles; drag bend points to reshape, drag a segment midpoint to insert a new bend
- **Magnetic snap** during drag (20 scene units), with orthogonal segment-axis-lock when the segment is clearly horizontal or vertical
- **Tidy Up Link** — collapse near-collinear waypoints in one click (40-unit threshold, iterates until stable)
- **Straighten Link** — wipe all waypoints; the link reverts to its auto-routed shape
- **Draggable cardinality label** — slide the "1,N" / "0,1" box along the link's path; position survives save/reload
- Smooth Catmull-Rom curves through every waypoint (C¹ continuity), centroid-aware bend direction so curves bow outward

### Undo / Redo (v1.6.0)
- Snapshot-based history of every change to the model (drag, edit, waypoint, label, MLD column rename, colours, project properties)
- `Ctrl+Z` to undo, `Ctrl+Shift+Z` to redo
- 100-entry bounded stack; opening or creating a project re-seeds history

### CLI Tool (`merisio-cli`)
- Validate MCD models in CI pipelines
- Generate PostgreSQL DDL to stdout or file
- Inspect MLD tables and columns
- Export diagrams headlessly (PNG, SVG, PDF), in MERISE, crow's foot or UML notation
- Convert MSD text files into projects
- Full `--help` and `--version` support

### MSD Text Format
- Write a model as text and open it with File > Import MSD, or convert it with `merisio-cli schema.msd parse`; Merisio lays out the diagram
- A `*` marks an identifier, and each `link` gives an entity's cardinality in an association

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

### Data Dictionary
- Overview of all attributes across entities
- Define data types: INT, VARCHAR, TEXT, DATE, BOOLEAN, etc.

### MLD View
- Automatic Logical Data Model generation from MCD
- Follows the MERISE rules for every association: one-to-many (with its attributes), one-to-one, many-to-many, three or more entities, reflexive associations and composite keys
- Shows each column's `PK`, `FK`, `NOT NULL` and `UNIQUE` constraints
- Editable column names (rename auto-generated foreign keys)
- Custom names saved in project

### SQL Generation
- PostgreSQL DDL built from the MLD: tables, primary keys, `NOT NULL` and `UNIQUE` constraints
- Foreign keys added once every table exists, so tables that reference each other work
- Ready to execute: the test suite runs the generated SQL on PostgreSQL 18 for every kind of association

### Project Management
- Save/load projects in `.merisio` JSON format (file format v2.3)
- Files are checked when opened: one with an unknown data type or an invalid size is refused, with the reason
- Cross-platform compatibility

---

## Installation

### Linux (Debian/Ubuntu)

```bash
sudo dpkg -i merisio_1.7.0_amd64.deb
```

This installs both `/usr/bin/merisio` (GUI) and `/usr/bin/merisio-cli` (CLI).

### Linux (Portable)

```bash
tar -xzvf Merisio-linux-x64.tar.gz
cd Merisio-linux-x64
./Merisio        # GUI
./merisio-cli    # CLI
```

### Windows

Extract `Merisio-windows-x64.zip` and run `Merisio.exe` (GUI) or `merisio-cli.exe` (CLI).

### From Source

```bash
git clone https://github.com/AchrafSoltani/Merisio.git
cd Merisio
./run.sh                            # creates .venv on first run, then launches the GUI
```

`run.sh` forwards any arguments to `main.py`. For the CLI, use `.venv/bin/python cli.py <args>` after the first launch, or set up the venv manually:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py       # GUI
python cli.py        # CLI
```

---

## CLI Usage

```
merisio-cli <file> <command> [options]
```

| Command | Description |
|---------|-------------|
| `info` | Show project metadata and statistics |
| `validate` | Validate the MCD model (exit code 1 on errors) |
| `sql` | Generate PostgreSQL DDL |
| `mld` | Show the logical data model |
| `export` | Export diagram to PNG, SVG, or PDF, in MERISE, crow's foot or UML notation |
| `parse` | Convert an MSD text file into a `.merisio` project |

### Examples

```bash
# Project info
merisio-cli project.merisio info

# Validate (useful in CI — fails with exit code 1)
merisio-cli project.merisio validate

# Generate SQL
merisio-cli project.merisio sql
merisio-cli project.merisio sql -o schema.sql

# View MLD tables
merisio-cli project.merisio mld

# Export diagram
merisio-cli project.merisio export --format png -o diagram.png
merisio-cli project.merisio export --format svg -o diagram.svg
merisio-cli project.merisio export --format pdf -o diagram.pdf
merisio-cli project.merisio export --format png -o diagram.png --scale 3.0

# Export the crow's foot or UML view
merisio-cli project.merisio export --notation crow --format svg -o crows-foot.svg
merisio-cli project.merisio export --notation uml --format png -o uml.png

# Convert an MSD text file into a project
merisio-cli schema.msd parse -o project.merisio
```

---

## Keyboard Shortcuts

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
| Ctrl+1 | MCD Tab |
| Ctrl+2 | MLD Tab |
| Ctrl+3 | Crow's Foot Tab |
| Ctrl+4 | UML Tab |
| F5 | Validate Model |
| Delete | Delete Selected |
| Ctrl+Scroll | Zoom In/Out |
| Ctrl++ | Zoom In |
| Ctrl+- | Zoom Out |
| Ctrl+0 | Fit to View |
| Ctrl+Shift+0 | Reset Zoom (100%) |

---

## Help & Version

Both binaries support `--help` and `--version`:

```bash
merisio --help          # Print usage and exit
merisio --version       # Print version and exit
merisio-cli --help      # Print CLI usage and exit
merisio-cli --version   # Print CLI version and exit
```

---

## Man Pages

Man pages are provided for both `merisio(1)` and `merisio-cli(1)`.

```bash
# Install system-wide (requires root)
sudo python build.py install-man
man merisio
man merisio-cli

# Or read directly from source
man ./man/merisio.1
man ./man/merisio-cli.1
```

---

## About MERISE

MERISE is a French methodology for database design, widely used in France and French-speaking countries. It uses:

- **MCD** (Modèle Conceptuel de Données) - Conceptual Data Model with entities and associations
- **MLD** (Modèle Logique de Données) - Logical Data Model with tables and relationships
- **MPD** (Modèle Physique de Données) - Physical Data Model (SQL implementation)

Merisio helps you design at the conceptual level and automatically generates the logical and physical models.

---

## License

GNU GPL v2

---

## Author

**Achraf SOLTANI**

- Email: [achraf.soltani@pm.me](mailto:achraf.soltani@pm.me)
- GitHub: [@AchrafSoltani](https://github.com/AchrafSoltani)

---

## Acknowledgments

Inspired by the original [AnalyseSI](https://launchpad.net/analysesi) Java project.
