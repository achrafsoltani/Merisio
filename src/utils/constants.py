# Application constants

APP_NAME = "Merisio"
APP_VERSION = "1.6.1"
FILE_EXTENSION = ".merisio"
FILE_FILTER = "Merisio Projects (*.merisio);;All Files (*)"
# The Open dialog also lists *.asip: Save As wrongly gave new projects that
# extension in v1.1.0 to v1.6.0 (GitHub issue #1), so those files must stay findable.
OPEN_FILE_FILTER = "Merisio Projects (*.merisio *.asip);;All Files (*)"
MSD_FILE_EXTENSION = ".msd"
MSD_FILE_FILTER = "MSD Files (*.msd);;All Files (*)"

# Data types for dictionary
DATA_TYPES = [
    "INT",
    "BIGINT",
    "SMALLINT",
    "VARCHAR",
    "CHAR",
    "TEXT",
    "BOOLEAN",
    "DATE",
    "TIME",
    "TIMESTAMP",
    "DECIMAL",
    "FLOAT",
    "DOUBLE",
]

# Data types that take a size, as in VARCHAR(50)
SIZED_DATA_TYPES = ("VARCHAR", "CHAR", "DECIMAL")

# Diagram notations. The model is always the MCD, edited in MERISE; the other
# notations draw it. Each project records the one it opens in.
NOTATION_MERISE = "merise"
NOTATION_CROWS_FOOT = "crow"
NOTATION_UML = "uml"
NOTATIONS = (NOTATION_MERISE, NOTATION_CROWS_FOOT, NOTATION_UML)
NOTATION_NAMES = {
    NOTATION_MERISE: "MERISE",
    NOTATION_CROWS_FOOT: "Crow's Foot",
    NOTATION_UML: "UML",
}

# Cardinality values
CARDINALITY_MIN = ["0", "1"]
CARDINALITY_MAX = ["1", "N"]

# Canvas settings
ENTITY_WIDTH = 120
ENTITY_HEIGHT = 80
ASSOCIATION_WIDTH = 100
ASSOCIATION_HEIGHT = 60

# Colors
ENTITY_COLOR = "#E3F2FD"
ENTITY_BORDER = "#1976D2"
ASSOCIATION_COLOR = "#FFF3E0"
ASSOCIATION_BORDER = "#F57C00"
LINK_COLOR = "#000000"  # Black
SELECTED_COLOR = "#FF5722"
