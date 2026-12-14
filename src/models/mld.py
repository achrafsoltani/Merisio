from dataclasses import dataclass, field
from typing import TYPE_CHECKING, List, Optional

if TYPE_CHECKING:
    from .attribute import Attribute


@dataclass
class MLDColumn:
    """Represents a column in a logical table."""
    name: str
    data_type: str
    is_primary_key: bool = False
    is_foreign_key: bool = False
    references_table: Optional[str] = None
    references_column: Optional[str] = None
    is_nullable: bool = True
    # The attribute whose type the column takes: its own, or for a foreign key the
    # referenced key. The SQL generator checks the type against it.
    attribute: Optional["Attribute"] = None


@dataclass
class MLDForeignKey:
    """A foreign key: one column, or several when the referenced key is composite."""
    columns: List[str]
    references_table: str
    references_columns: List[str]


@dataclass
class MLDTable:
    """Represents a table in the logical data model."""
    name: str
    columns: List[MLDColumn] = field(default_factory=list)
    source_type: str = "entity"  # "entity" or "association"
    source_id: Optional[str] = None
    foreign_keys: List[MLDForeignKey] = field(default_factory=list)
    # Groups of columns whose values must be unique together (one-to-one associations)
    unique_constraints: List[List[str]] = field(default_factory=list)

    def get_primary_keys(self) -> List[MLDColumn]:
        """Get all primary key columns."""
        return [col for col in self.columns if col.is_primary_key]

    def get_foreign_keys(self) -> List[MLDColumn]:
        """Get all foreign key columns."""
        return [col for col in self.columns if col.is_foreign_key]

    def get_column(self, name: str) -> Optional[MLDColumn]:
        return next((col for col in self.columns if col.name == name), None)

    def is_unique(self, column_name: str) -> bool:
        """Whether the column belongs to a unique constraint."""
        return any(column_name in group for group in self.unique_constraints)
