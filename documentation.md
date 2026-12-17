# Merisio - Documentation

A modern MERISE database modeling tool built with Python and PySide6.

## Table of Contents

1. [Installation](#installation)
2. [Quick Start](#quick-start)
3. [Features](#features)
4. [GUI Usage](#gui-usage)
5. [CLI Usage](#cli-usage)
6. [Man Pages](#man-pages)
7. [File Format](#file-format)
8. [MSD Text Format](#msd-text-format)
9. [Architecture](#architecture)
10. [Development](#development)

---

## Installation

### Prerequisites

- Python 3.11 or higher
- pip (Python package manager)

### Setup

On Linux and macOS, `run.sh` creates a virtual environment in `.venv` and installs the dependencies on its first run, then starts the application:

```bash
cd Merisio
./run.sh
```

To set it up by hand:

1. Navigate to the project directory:
   ```bash
   cd Merisio
   ```

2. Create a virtual environment:
   ```bash
   python3 -m venv .venv
   ```

3. Activate the virtual environment:
   ```bash
   # Linux/macOS
   source .venv/bin/activate

   # Windows
   .venv\Scripts\activate
   ```

4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Running the Application

```bash
./.venv/bin/python main.py
```

Or with activated virtual environment:
```bash
python main.py
```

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

---

## Quick Start

To explore a complete model first, open `examples/ecommerce.merisio` with File > Open. A model can also be written as text and imported: see [MSD Text Format](#msd-text-format).

### Creating Your First Model

1. **Create Entities**
   - On the MCD canvas, right-click or use the toolbar to click "Add Entity"
   - Enter entity name (e.g., `Client`)
   - Add attributes: enter name (e.g., `id_client`), select type (e.g., `INT`), check "Primary Key"
   - Repeat for other attributes (e.g., `nom` VARCHAR(100), `email` VARCHAR(255))

2. **Create Associations**
   - Click "Add Association" or right-click on canvas > "Add Association"
   - Enter association name (e.g., `Passer`)
   - Optionally add carrying attributes

3. **Create Links**
   - Click "Add Link" or right-click on an entity/association
   - Select entity and association to connect
   - Choose cardinality (e.g., `1,N`)

4. **Inspect with the Sidebar**
   - Browse entities and associations in the project tree (left sidebar)
   - Click an item to select it on the canvas and view its properties
   - Use the properties panel Edit button or inline cardinality dropdowns to make changes

5. **View the MLD**
   - Switch to the MLD tab (Ctrl+2) to see the auto-generated logical data model
   - Double-click column names to rename them

6. **View the Model in Crow's Foot or UML**
   - Switch to the Crow's Foot tab (Ctrl+3) or the UML tab (Ctrl+4) to see the same model in those notations

7. **Validate and Generate SQL**
   - Press F5 or use Model > Validate to check the model
   - Check the SQL tab in the bottom output panel, or use Model > Generate SQL

---

## Features

### Data Dictionary

The dictionary manages all attributes used in the model:

| Field | Description |
|-------|-------------|
| Name | Attribute identifier (e.g., `id_client`) |
| Type | SQL data type (INT, VARCHAR, DATE, etc.) |
| Size | Size for VARCHAR, CHAR, DECIMAL types |
| Primary Key | Marks attribute as primary key |

**Supported Data Types:**
- INT, BIGINT, SMALLINT
- VARCHAR, CHAR, TEXT
- BOOLEAN
- DATE, TIME, TIMESTAMP
- DECIMAL, FLOAT, DOUBLE

### MCD Editor

Visual canvas for creating MERISE Conceptual Data Models:

- **Entities** - Rounded rectangles (blue)
- **Associations** - Rounded, pill-shaped boxes (orange)
- **Links** - Lines with cardinality labels

**Canvas Interactions:**
- Drag items to reposition
- Right-click for context menu
- Ctrl + Scroll to zoom (25%-400%)
- Delete key to remove selected items
- Rubber band selection (click and drag)

**Link Styles:**
- Curved (Bezier curves, default)
- Orthogonal (right-angle lines)
- Straight (direct lines)

Curved links bend *away* from the diagram's visual centroid so each curve bows outward — never inward through another item. Curves through multiple waypoints use a Catmull-Rom cubic Bezier spline so the path stays smooth (C¹ continuous) at every waypoint, with no kink at the joins. Orthogonal multi-waypoint paths use one-corner-per-segment (L-shape) routing for a clean staircase.

**Diagram Colours:**
- Customisable via Options > Diagram Colours
- Colours saved per-project in the `.merisio` file

### Editing Relation Links

Each relation link is fully editable — its shape, the position of its cardinality label, and which path style it uses.

**Reshaping the path with waypoints.** Click any link to select it; the canvas reveals two kinds of handles along its path:

| Handle | Look | Action |
|---|---|---|
| **Waypoint handle** | Solid 8 px blue square at an existing waypoint | Drag to move the bend point. Right-click for menu (see below). |
| **Segment handle** | Outlined 6 px square at the midpoint of each segment | Drag to insert a new waypoint at that point and continue the drag. |

Handles stay at a constant on-screen pixel size regardless of zoom level so they remain usable at any scale. They appear only while the link is selected.

**Magnetic snap during drag.** While dragging a waypoint or a segment handle, if the proposed position is within 20 scene units of the line through its neighbours AND that projection lies inside the segment, the cursor sticks to the line. Pull harder than 20 units perpendicular to break free. This prevents tiny accidental bends and helps align waypoints cleanly.

**Orthogonal axis-lock.** On an orthogonal-style link, dragging a segment handle whose underlying segment is clearly horizontal or vertical locks the cursor's non-perpendicular axis to the segment midpoint. So pulling down on a horizontal segment moves the cursor in Y only, producing a clean rectangular detour rather than a diagonal one. Switch to curved or straight style for unconstrained drag.

**Right-click menu on a waypoint:**
- **Remove waypoint** - delete just this bend point
- **Tidy Up Link** - remove every waypoint whose perpendicular distance to the line through its neighbours is below 40 scene units. Iterates until stable, so a chain of barely-bent waypoints collapses fully. Use this to clean up "ugly accumulated midpoints" without losing meaningful bends.
- **Straighten Link** - remove all waypoints at once; the link reverts to its auto-routed shape.

The same Tidy Up / Straighten entries appear on the link's own right-click menu (only when waypoints exist).

**Moving the cardinality label.** Grab the "1,N" / "0,1" box and drag — it slides along the link's path, constrained so it never leaves the line. The position is stored as a fractional distance `card_t` (0 at the entity edge, 1 at the association edge) in the `.merisio` file, so it survives save/reload and tracks the link if entities are repositioned.

### Undo / Redo

The editor maintains an undo history of up to 100 recent changes. Every modification — adding or removing items, drag moves, attribute edits, cardinality changes, waypoint operations, label drags, column renames in the MLD, colour changes, project properties — is captured automatically. Use `Ctrl+Z` (or **Edit → Undo**) to step back and `Ctrl+Shift+Z` (or **Edit → Redo**) to step forward. Opening or creating a project re-seeds history so undo can't cross into a previous session.

### Cardinalities

| Cardinality | Meaning |
|-------------|---------|
| (0,1) | Optional, at most one |
| (0,N) | Optional, many |
| (1,1) | Mandatory, exactly one |
| (1,N) | Mandatory, at least one |

### MLD View

- Auto-generated Logical Data Model from the MCD
- Table/column tree view
- Editable column names: double-click or right-click to rename
- Custom names saved in project and used in SQL generation
- Constraints shown per column: `PK`, `FK`, `NOT NULL` and `UNIQUE`; the name, type and constraint columns widen to fit their contents

### Crow's Foot and UML Views

The **Crow's Foot** (Ctrl+3) and **UML** (Ctrl+4) tabs draw the MCD in two other notations, for readers who know those better. They are read-only: each is redrawn from the model when its tab is shown and whenever the model changes, and keeps the positions of the MCD. The model is edited in the MCD tab or the sidebar. Show Attributes and the diagram colours apply to these views as well.

MERISE writes a cardinality next to the entity it describes, whereas crow's foot and UML write it at the far end of the relationship. A binary association therefore appears with its two cardinalities swapped, and their meaning unchanged: Customer (1,N) — places — Order (1,1) reads in UML as Customer `1` — `1..*` Order, since an order has exactly one customer and a customer places one or more orders.

| MCD | Crow's foot | UML |
|-----|-------------|-----|
| Entity | Entity, with its identifiers marked `PK` | Class, with its identifiers marked `{id}` |
| Binary association without attributes | Relationship line | Association |
| Binary association with attributes | Associative entity | Association with an association class |
| Association of three or more entities | Associative entity | Association drawn with a diamond |
| Cardinality (0,1), (1,1), (0,N), (1,N) | Zero or one, exactly one, zero or more, one or more | `0..1`, `1`, `0..*`, `1..*` |

An associative entity is joined to each participant by a line that reads "exactly one" at the participant and carries the participant's MERISE cardinality at the associative entity.

On a UML diamond, the multiplicity at one end counts the objects at that end for each combination of objects at the other ends, which MERISE cardinalities do not state. Merisio shows only what they imply: `0..1` at an end when another end has a maximum of 1, since a combination that includes that partner can occur only once, and `0..*` otherwise. The lower bound is always 0, which the UML specification notes is typical for the ends of an n-ary association.

Each project records the notation it opens in, MERISE, Crow's Foot or UML, chosen in Options > Project Notation and saved in its file: opening the project shows the tab of that notation. The model is still edited in MERISE, on the MCD tab. New projects take the notation set in Options > Preferences, MERISE unless changed there, and so do files that record none, such as those saved by Merisio 1.6 and earlier; such a file records the notation when it is next saved. Choosing a notation marks the project as modified, and undo and redo leave it unchanged.

Each view is exported from its tab with File > Export Diagram, or from the command line with `merisio-cli export`, which draws the project's notation unless `--notation crow`, `--notation uml` or `--notation merise` names another.

### SQL Generation

Generates PostgreSQL DDL from the MLD, so that the SQL always matches the MLD tab, with the column names renamed there:
- CREATE TABLE statements for entities, and for the associations that need a table
- Primary key constraints, `NOT NULL` on mandatory foreign keys, and `UNIQUE` on one-to-one foreign keys
- Foreign keys as ALTER TABLE statements after the tables, one per relationship, over several columns when the referenced key is composite
- The association's attributes in the table that receives its foreign key, or in its own table

The rules are listed under [Transformation Rules](#transformation-rules-mcd-to-mld).

### Diagram Export

Export diagrams via File > Export Diagram. The diagram of the current tab is exported: the MCD from the MCD and MLD tabs, and the crow's foot or UML view from its own tab.
- **SVG** - Scalable vector graphics
- **PNG** - Raster images (configurable scale factor)
- **PDF** - Print-ready documents

### File Operations

- **New Project** (Ctrl+N) - Create empty project
- **Open** (Ctrl+O) - Load `.merisio` file
- **Import MSD** - Build a project from an MSD text file (see [MSD Text Format](#msd-text-format))
- **Save** (Ctrl+S) - Save current project
- **Save As** (Ctrl+Shift+S) - Save with new name
- **Project Properties** - The project's name, author and description

---

## GUI Usage

### Layout

The interface uses a MySQL Workbench-inspired layout with three main areas:

- **Left Sidebar** (toggle with Ctrl+B) — contains three stacked panels:
  - **Minimap** — bird's eye overview of the MCD diagram; click to navigate, viewport tracks zoom and scroll
  - **Project Tree** — hierarchical list of all entities and associations; click to select and centre on canvas
  - **Properties Panel** — displays details of the selected entity, association, or link; includes an Edit button to open the full dialog, and inline Min/Max dropdowns for link cardinality editing

- **Central Area** — tabbed workspace:
  - **MCD** (Ctrl+1) — visual diagram canvas
  - **MLD** (Ctrl+2) — logical data model tree view
  - **Crow's Foot** (Ctrl+3) — the MCD in crow's foot notation, read-only
  - **UML** (Ctrl+4) — the MCD as a UML class diagram, read-only

- **Bottom Output Panel** (toggle with Ctrl+J) — tabbed panel:
  - **Dictionary** — attribute overview; highlights selected entity's attributes in blue
  - **Validation** — model validation results (also triggered via Model > Validate or F5)
  - **SQL** — the generated PostgreSQL DDL, refreshed when the tab is selected

Selection is synchronised bidirectionally: clicking an item on the canvas updates the project tree and properties panel, and clicking in the project tree highlights and centres the item on the canvas.

### Command-Line Flags

The GUI binary accepts the following flags:

```bash
merisio --help       # Print usage summary and exit
merisio -h           # Same as --help
merisio --version    # Print version and exit
merisio -v           # Same as --version
```

When launched without arguments, the graphical editor opens.

### Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| Ctrl+N | New project |
| Ctrl+O | Open project |
| Ctrl+S | Save project |
| Ctrl+Shift+S | Save as |
| Ctrl+Z | Undo |
| Ctrl+Shift+Z | Redo |
| Ctrl+B | Toggle sidebar |
| Ctrl+J | Toggle output panel |
| F5 | Validate model |
| Ctrl+1 | Switch to MCD tab |
| Ctrl+2 | Switch to MLD tab |
| Ctrl+3 | Switch to Crow's Foot tab |
| Ctrl+4 | Switch to UML tab |
| Delete | Delete selected items |
| Ctrl+Scroll | Zoom in/out (MCD, crow's foot and UML diagrams) |
| Ctrl++ | Zoom in |
| Ctrl+- | Zoom out |
| Ctrl+0 | Fit to view |
| Ctrl+Shift+0 | Reset zoom (100%) |

### Model Menu

| Action | Description |
|--------|-------------|
| Validate (F5) | Run model validation and display results in the Validation output tab |
| Generate MLD | Regenerate the logical data model and show the MLD tab |
| Generate SQL | Regenerate the PostgreSQL DDL and show it in the output panel's SQL tab |

### Options Menu

| Option | Description |
|--------|-------------|
| Show Attributes | Toggle attribute visibility in MCD entities/associations |
| Link Style > Curved | Bezier curve links (default) |
| Link Style > Orthogonal | Right-angle links |
| Link Style > Straight | Direct line links |
| Diagram Colours | Customise colours for entities, associations, and links |
| Project Notation | The notation the project opens in: MERISE, Crow's Foot or UML, saved with the project |
| Preferences | The notation given to new projects, kept between sessions |

### Workflow Tips

1. **Start with Entities** - Create entities with their attributes before creating associations
2. **Use Primary Keys** - Every entity should have at least one PK attribute
3. **Use the Sidebar** - Browse the project tree to navigate large models; use the properties panel to inspect and edit items without opening dialogs
4. **Check the MLD** - Review the auto-generated logical model after creating links
5. **Rename Columns** - Use the MLD view to rename auto-generated column names
6. **Validate Often** - Press F5 or check the Validation tab to catch issues early
7. **Save Frequently** - Save your work to avoid losing changes

### Validation Rules

The validator checks for:
- A project without entities
- Entities without primary keys
- Associations with fewer than 2 links
- Orphan entities (not connected to any association)

---

## CLI Usage

The `merisio-cli` tool allows you to work with `.merisio` project files from the command line, useful for CI pipelines and scripting.

### Synopsis

```
merisio-cli [--help] [--version] <file> <command> [options]
```

`<file>` is a `.merisio` project, or an MSD text file for the `parse` command.

### Global Options

```bash
merisio-cli --help       # Print usage and exit
merisio-cli --version    # Print version and exit
```

### Commands

| Command | Description |
|---------|-------------|
| `info` | Show project metadata and statistics |
| `validate` | Validate the MCD model (exit code 1 on errors) |
| `sql` | Generate PostgreSQL DDL |
| `mld` | Show the logical data model (MLD tables) |
| `export` | Export diagram to PNG, SVG, or PDF, in MERISE, crow's foot or UML notation |
| `parse` | Convert an MSD text file into a `.merisio` project |

### Command Details

#### info

```bash
merisio-cli project.merisio info
```

Displays project name, author, description, creation and modification timestamps, the notation the project records, and counts of entities, associations, links, and attributes.

#### validate

```bash
merisio-cli project.merisio validate
```

Checks the model for errors. Exits with code 0 on success, code 1 on validation failure.

#### sql

```bash
merisio-cli project.merisio sql              # Print SQL to stdout
merisio-cli project.merisio sql -o schema.sql  # Write SQL to file
```

**Options:**
- `-o, --output PATH` - Write SQL to a file instead of stdout

#### mld

```bash
merisio-cli project.merisio mld
```

Prints all tables with their columns, primary keys, foreign keys, and nullability constraints.

#### export

```bash
merisio-cli project.merisio export --format png -o diagram.png
merisio-cli project.merisio export --format svg -o diagram.svg
merisio-cli project.merisio export --format pdf -o diagram.pdf
merisio-cli project.merisio export --format png -o diagram.png --scale 3.0
merisio-cli project.merisio export --notation crow --format svg -o crows-foot.svg
merisio-cli project.merisio export --notation uml --format pdf -o uml.pdf
```

**Options:**
- `--format FORMAT` - Export format: `png`, `svg`, or `pdf` (required)
- `-o, --output PATH` - Output file path (required)
- `--scale FACTOR` - Scale factor for PNG export (default: 2.0)
- `--notation NOTATION` - Diagram notation: `merise` (the MCD), `crow` (crow's foot) or `uml` (UML class diagram); by default, the notation the project records, or `merise` if it records none

#### parse

```bash
merisio-cli schema.msd parse                     # Writes schema.merisio
merisio-cli schema.msd parse -o project.merisio  # Writes project.merisio
```

Reads an MSD text file (see [MSD Text Format](#msd-text-format)), lays out the diagram and saves it as a `.merisio` project. Errors are reported with their line, and nothing is written.

**Options:**
- `-o, --output PATH` - Output file (default: the input's name with the `.merisio` extension)

### Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Validation failed (one or more errors in the MCD model), or the MSD file has errors |
| 2 | Runtime error (file not found, write failure, unsupported format) |

---

## Man Pages

Man pages are provided for both binaries: `merisio(1)` and `merisio-cli(1)`.

### Installation

```bash
# Install system-wide (requires root)
sudo python build.py install-man

# Read the man pages
man merisio
man merisio-cli

# Uninstall
sudo python build.py uninstall-man
```

### Reading Without Installation

```bash
man ./man/merisio.1
man ./man/merisio-cli.1
```

---

## File Format

Projects are saved as JSON files with the `.merisio` extension (format version 2.3). Version 2.2 added each link's `waypoints` and `card_t`, and version 2.3 the optional `notation`, which is `merise`, `crow` or `uml`; a file without it opens in the user's default notation.

When it opens a file, Merisio checks that each attribute's type is one of its data types and that each size is a positive integer, and refuses a file that fails, giving the reason, so that a crafted file cannot slip SQL into the generated script.

### Schema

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
    "entities": [
      {
        "id": "uuid-string",
        "name": "Client",
        "attributes": [
          {
            "name": "id_client",
            "type": "INT",
            "size": null,
            "pk": true
          }
        ],
        "x": 100.0,
        "y": 100.0
      }
    ],
    "associations": [
      {
        "id": "uuid-string",
        "name": "Passer",
        "attributes": [],
        "x": 300.0,
        "y": 100.0
      }
    ],
    "links": [
      {
        "id": "uuid-string",
        "entity_id": "entity-uuid",
        "association_id": "assoc-uuid",
        "card_min": "1",
        "card_max": "N",
        "waypoints": [],
        "card_t": 0.2
      }
    ]
  },
  "mld": {
    "column_overrides": {
      "TABLE.original_col": "renamed_col"
    }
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

---

## MSD Text Format

MSD (Merisio Schema Definition) describes an MCD as text, which suits version control and teaching material. File > Import MSD opens such a file in the editor, and `merisio-cli schema.msd parse` converts it into a `.merisio` project; in both cases Merisio lays out the diagram.

```
# An online shop (a line starting with # is a comment)

project {
    name: Shop
    author: Merisio
    description: Customers, orders and products
}

entity Customer {
    *customer_id: INT
    name: VARCHAR(100)
    email: VARCHAR(100)
}

entity Order {
    *order_id: INT
    order_date: DATE
}

entity Product {
    *product_id: INT
    name: VARCHAR(100)
    price: DECIMAL(10)
}

association places {
}

association contains {
    quantity: INT
}

link Customer (0,N) places
link Order (1,1) places
link Order (1,N) contains
link Product (0,N) contains
```

- **project** (optional) gives the name, author and description; without it, the project is named "Untitled Project".
- **entity** lists its attributes as `name: TYPE`, with `*` before each identifier; several `*` make a composite identifier.
- **association** lists the attributes it carries, if any.
- **link** joins an entity to an association with the entity's cardinality: `(0,1)`, `(0,N)`, `(1,1)` or `(1,N)`.
- Types are those of the [Data Dictionary](#data-dictionary), in upper or lower case; `VARCHAR`, `CHAR` and `DECIMAL` take a size, as in `VARCHAR(100)`.
- The words `project`, `entity`, `association` and `link` may also serve as names.

Errors are reported with their line, for example `shop.msd:3: error: unknown data type: 'VARCHR'`, and nothing is imported; a size given to a type that takes none only produces a warning.

---

## Architecture

### Project Structure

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
│   └── icons/
│       ├── app_icon.svg    # Vector icon
│       └── app_icon.png    # PNG icon (256x256)
├── src/
│   ├── models/             # Data models (dataclasses)
│   │   ├── attribute.py    # Attribute definition
│   │   ├── entity.py       # MCD entity
│   │   ├── association.py  # MCD association
│   │   ├── link.py         # Entity-Association link
│   │   ├── dictionary.py   # Attribute collection
│   │   ├── mld.py          # MLD table/column models
│   │   └── project.py      # Project container
│   ├── views/              # UI components (PySide6)
│   │   ├── main_window.py       # Main window with splitter layout
│   │   ├── dictionary_view.py   # Dictionary table
│   │   ├── mcd_canvas.py        # Graphics view
│   │   ├── mcd_items.py         # Graphics items
│   │   ├── mld_view.py          # MLD tree view
│   │   ├── notation_scene.py    # Crow's foot and UML drawing
│   │   ├── notation_view.py     # Crow's Foot and UML tabs
│   │   ├── sql_view.py          # SQL display
│   │   ├── output_panel.py      # Bottom output panel (Dictionary, Validation, SQL)
│   │   ├── sidebar/             # Left sidebar
│   │   │   ├── minimap.py       # Bird's eye diagram overview
│   │   │   ├── project_tree.py  # Entities/associations navigator
│   │   │   └── properties_panel.py  # Selected item properties editor
│   │   └── dialogs/             # Entity, association, link, colour, project properties and preferences dialogs
│   ├── controllers/        # Business logic
│   │   ├── mcd_controller.py    # Validation and statistics
│   │   ├── mld_transformer.py   # MCD to MLD transformation
│   │   ├── notation_mapper.py   # MCD to crow's foot and UML mapping
│   │   ├── project_history.py   # Undo and redo snapshots
│   │   └── sql_generator.py     # DDL generation
│   ├── export/             # Headless rendering
│   │   ├── renderer.py     # Offscreen diagram export
│   │   └── scene_export.py # PNG, SVG and PDF writers
│   ├── msd/                # MSD text format
│   │   ├── lexer.py        # Tokens
│   │   ├── parser.py       # Syntax and checks
│   │   ├── builder.py      # Parsed model to Project
│   │   ├── layout.py       # Automatic placement
│   │   └── errors.py       # Error reporting
│   └── utils/              # Utilities
│       ├── constants.py    # App constants and version
│       ├── file_io.py      # JSON serialisation
│       ├── settings.py     # User settings (the default notation)
│       └── theme.py        # Light palette, style and stylesheet
└── tests/                  # pytest suite: models, MSD, MLD rules, SQL (also run on PostgreSQL), file loading, undo, notation views, settings and theme
```

### Design Patterns

- **MVC Architecture** - Models, Views, and Controllers are separated
- **Qt Signals/Slots** - For event handling between components
- **Dataclasses** - For data models
- **Factory Pattern** - `from_dict()` class methods for deserialisation

### Key Classes

| Class | Purpose |
|-------|---------|
| `Project` | Root container for all model data |
| `Entity` | Represents an MCD entity |
| `Association` | Represents an MCD relationship |
| `Link` | Connects entity to association with cardinality |
| `MLDTable` | Logical model table |
| `MainWindow` | Application main window |
| `MCDCanvas` | QGraphicsView for diagram editing |
| `MCDController` | Validation and statistics |
| `MLDTransformer` | MCD to MLD transformation |
| `SQLGenerator` | Transforms MLD to PostgreSQL DDL |
| `NotationMapper` | Maps the MCD onto crow's foot and UML notation |
| `NotationView` | Read-only crow's foot or UML tab |
| `AppSettings` | The user's settings, kept between sessions (the default notation) |
| `PreferencesDialog` | Options > Preferences |
| `HeadlessRenderer` | Offscreen diagram export (used by CLI) |
| `ProjectHistory` | Undo and redo history of project snapshots |
| `FileIO` | Reads, checks and writes `.merisio` files |
| `MSDParser` | Parses MSD text |
| `MSDProjectBuilder` | Builds a project from parsed MSD, with its layout |

---

## Development

### Building

```bash
# Build both GUI and CLI (default)
python build.py build-all

# Build GUI only
python build.py build

# Build CLI only
python build.py build-cli

# Install man pages (Linux, requires root)
sudo python build.py install-man

# Uninstall man pages
sudo python build.py uninstall-man

# Create .ico from PNG (Windows, requires ImageMagick)
python build.py ico

# Clean build files
python build.py clean
```

### Running Tests

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest
```

The interface tests run off screen. The tests that run the generated SQL on PostgreSQL are skipped unless `psql` is installed and `MERISIO_TEST_PG` names a database:

```bash
MERISIO_TEST_PG=postgresql://user:password@localhost:5432/postgres QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest
```

### Adding New Features

1. **New Data Type** - Add to `DATA_TYPES` in `src/utils/constants.py`
2. **New Cardinality** - Add to `CARDINALITY_MIN/MAX` in constants
3. **New SQL Dialect** - Create new generator class based on `SQLGenerator`

### Code Style

- Python 3.11+ type hints
- PEP 8 naming conventions
- Dataclasses for models
- Qt naming conventions for UI classes

---

## MERISE Methodology Reference

### Conceptual Data Model (MCD)

The MCD represents the business domain with:
- **Entities** - Real-world objects (Client, Product, Order)
- **Associations** - Relationships between entities (places, contains)
- **Attributes** - Properties of entities and associations
- **Cardinalities** - Constraints on relationships

### Transformation Rules (MCD to MLD)

1. **Entity to table** - Each entity becomes a table, its identifier the primary key.
2. **One to many, (x,1)-(x,N)** - The table of the entity on the (x,1) side receives the key of the other entity as a foreign key, `NOT NULL` when that side is (1,1). The association's attributes move into the same table, and no table is created for the association.
3. **One to one, (x,1)-(x,1)** - The same, into the table of the entity on the (1,1) side, or on the first side when both sides are (1,1) or both (0,1); the foreign key is also `UNIQUE`.
4. **Many to many, (x,N)-(x,N)** - A table whose primary key is made of the keys of both entities, with the association's attributes.
5. **Three or more entities** - A table whose primary key is made of the keys of all the entities, with the association's attributes, whatever the cardinalities.
6. **Names** - A foreign key is named `fk_<entity>_<key>`. A name already taken in its table gets the association's name as a suffix, or a number, so that a reflexive association and two associations between the same entities keep their own columns.

---

## License

GNU GPL v2

## Credits

- Original AnalyseSI: https://launchpad.net/analysesi
- Built with PySide6 (Qt for Python)

## Author

**Achraf SOLTANI**
- Email: achraf.soltani@pm.me
- GitHub: [@AchrafSoltani](https://github.com/AchrafSoltani)
