"""MCD to MLD transformation, following the MERISE rules.

Each entity becomes a table. Each association is then translated by its legs:

- Binary, one leg with a maximum of 1 and the other with a maximum of N (one to
  many): the table of the entity on the (x,1) leg receives the key of the other
  entity as a foreign key, NOT NULL when the leg is (1,1), together with the
  association's attributes. No table is created.
- Binary, both legs with a maximum of 1 (one to one): the same, into the table of
  the entity on the (1,1) leg, or on the first leg when both legs are (1,1) or both
  (0,1); the foreign key is also unique.
- Binary with both legs at N, and any association of three or more entities
  whatever its cardinalities: a table whose primary key is made of the keys of all
  the entities, with the association's attributes.

A column whose name is already taken in its table gets the association's name as a
suffix, or else a number, so that reflexive associations and two associations
between the same entities each keep their own columns.

The SQL generator builds its DDL from these tables, so the MLD view, `merisio-cli
mld` and the SQL always agree.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional

from ..models.association import Association
from ..models.link import Link
from ..models.mld import MLDColumn, MLDForeignKey, MLDTable
from ..models.project import Project


@dataclass
class _Plan:
    """How one association is translated."""
    association: Association
    links: List[Link]
    makes_table: bool
    receiver: Optional[Link] = None  # without a table: the leg whose table receives the key
    target: Optional[Link] = None  # without a table: the leg whose entity's key migrates
    one_to_one: bool = False


class MLDTransformer:
    """Transforms MCD (Conceptual Data Model) to MLD (Logical Data Model)."""

    def __init__(self, project: Project):
        self._project = project

    def transform(self) -> List[MLDTable]:
        """Transform the MCD to a list of MLD tables: the entities' tables, then the
        associations' tables, each in the project's order."""
        tables: List[MLDTable] = []
        entity_tables: Dict[str, MLDTable] = {}
        for entity in self._project.get_all_entities():
            table = self._transform_entity(entity)
            entity_tables[entity.id] = table
            tables.append(table)

        plans = [plan for plan in map(self._plan, self._project.get_all_associations()) if plan]

        # Keys and attributes migrate into the entity tables in the order of each
        # entity's links, the order Merisio has always given these columns.
        receivers = {plan.receiver.id: plan for plan in plans if not plan.makes_table}
        for entity in self._project.get_all_entities():
            for link in self._project.get_links_for_entity(entity.id):
                plan = receivers.get(link.id)
                if plan is not None:
                    self._migrate(entity_tables[entity.id], plan)

        for plan in plans:
            if plan.makes_table:
                tables.append(self._association_table(plan))
        return tables

    def _transform_entity(self, entity) -> MLDTable:
        """Transform an entity to an MLD table."""
        table = MLDTable(
            name=self._safe_name(entity.name),
            source_type="entity",
            source_id=entity.id
        )

        # Add columns from entity attributes
        for attr in entity.attributes:
            column = MLDColumn(
                name=self._safe_name(attr.name),
                data_type=attr.get_sql_type(),
                is_primary_key=attr.is_primary_key,
                is_nullable=not attr.is_primary_key,
                attribute=attr,
            )
            table.columns.append(column)

        return table

    def _plan(self, assoc: Association) -> Optional[_Plan]:
        """Decide how an association is translated; None if it links fewer than two
        entities."""
        links = [link for link in self._project.get_links_for_association(assoc.id)
                 if self._project.get_entity(link.entity_id)]
        if len(links) < 2:
            return None
        if len(links) > 2:
            return _Plan(assoc, links, makes_table=True)

        first, second = links
        first_one, second_one = first.cardinality_max == "1", second.cardinality_max == "1"
        if not (first_one or second_one):
            return _Plan(assoc, links, makes_table=True)
        if first_one and second_one:
            # One to one: into the (1,1) leg's table, or the first leg's
            receiver = second if second.cardinality_min == "1" and first.cardinality_min != "1" else first
        else:
            receiver = first if first_one else second
        target = second if receiver is first else first
        return _Plan(assoc, links, makes_table=False, receiver=receiver, target=target,
                     one_to_one=first_one and second_one)

    def _migrate(self, table: MLDTable, plan: _Plan):
        """Add the target entity's key, and the association's attributes, to the
        table of the entity on the receiving leg."""
        target = self._project.get_entity(plan.target.entity_id)
        foreign_key = self._add_key_columns(
            table, target, suffix=self._safe_name(plan.association.name),
            primary_key=False, nullable=plan.receiver.cardinality_min == "0")
        if foreign_key and plan.one_to_one:
            table.unique_constraints.append(list(foreign_key.columns))
        self._add_attribute_columns(table, plan.association,
                                    suffix=self._safe_name(plan.association.name))

    def _association_table(self, plan: _Plan) -> MLDTable:
        """A table for the association: the keys of all its entities, as its primary
        key, then its attributes."""
        table = MLDTable(
            name=self._safe_name(plan.association.name),
            source_type="association",
            source_id=plan.association.id
        )
        for link in plan.links:
            entity = self._project.get_entity(link.entity_id)
            self._add_key_columns(table, entity, suffix=None, primary_key=True, nullable=False)
        self._add_attribute_columns(table, plan.association, suffix=None)
        return table

    def _add_key_columns(self, table: MLDTable, entity, suffix: Optional[str],
                         primary_key: bool, nullable: bool) -> Optional[MLDForeignKey]:
        """Add columns referencing the entity's key, and the foreign key over them."""
        referenced = self._safe_name(entity.name)
        columns, referenced_columns = [], []
        for pk_attr in entity.get_primary_keys():
            name = self._free_name(table, f"fk_{referenced}_{pk_attr.name}", suffix)
            table.columns.append(MLDColumn(
                name=name,
                data_type=pk_attr.get_sql_type(),
                is_primary_key=primary_key,
                is_foreign_key=True,
                references_table=referenced,
                references_column=self._safe_name(pk_attr.name),
                is_nullable=nullable,
                attribute=pk_attr,
            ))
            columns.append(name)
            referenced_columns.append(self._safe_name(pk_attr.name))
        if not columns:
            return None
        foreign_key = MLDForeignKey(columns, referenced, referenced_columns)
        table.foreign_keys.append(foreign_key)
        return foreign_key

    def _add_attribute_columns(self, table: MLDTable, assoc: Association, suffix: Optional[str]):
        """Add the association's own attributes as columns."""
        for attr in assoc.attributes:
            table.columns.append(MLDColumn(
                name=self._free_name(table, self._safe_name(attr.name), suffix),
                data_type=attr.get_sql_type(),
                is_nullable=True,
                attribute=attr,
            ))

    def _free_name(self, table: MLDTable, name: str, suffix: Optional[str]) -> str:
        """The name, or if the table already has it, the name followed by the suffix,
        or by the first number from 2 that is free."""
        taken = {self._safe_name(column.name) for column in table.columns}
        candidates = [name] + ([f"{name}_{suffix}"] if suffix else [])
        for candidate in candidates:
            if self._safe_name(candidate) not in taken:
                return candidate
        number = 2
        while self._safe_name(f"{name}_{number}") in taken:
            number += 1
        return f"{name}_{number}"

    def _safe_name(self, name: str) -> str:
        """Convert name to safe SQL identifier."""
        safe = name.lower().replace(" ", "_").replace("-", "_")
        safe = "".join(c for c in safe if c.isalnum() or c == "_")
        return safe
