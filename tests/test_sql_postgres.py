"""Runs the generated DDL on a real PostgreSQL server.

Skipped locally unless MERISIO_TEST_PG holds a connection string and psql is
installed. CI provides both, and there (CI is set) the tests never skip, so a
broken setup fails loudly. Each script runs inside a transaction that is rolled back.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from src.controllers.sql_generator import SQLGenerator
from src.models.association import Association
from src.models.attribute import Attribute
from src.models.entity import Entity
from src.models.link import Link
from src.models.project import Project
from src.utils.constants import DATA_TYPES, SIZED_DATA_TYPES
from src.utils.file_io import FileIO

PG = os.environ.get("MERISIO_TEST_PG")
pytestmark = pytest.mark.skipif(
    not (PG and shutil.which("psql")) and not os.environ.get("CI"),
    reason="set MERISIO_TEST_PG to a PostgreSQL connection string and install psql",
)

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "ecommerce.merisio"


def run_on_postgres(sql: str):
    script = f"BEGIN;\n{sql}\nROLLBACK;\n"
    result = subprocess.run(
        ["psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-d", PG, "-f", "-"],
        input=script, capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stderr


def _link(project, entity, assoc, card_min, card_max):
    project.add_link(Link(entity_id=entity.id, association_id=assoc.id,
                          cardinality_min=card_min, cardinality_max=card_max))


def stress_project() -> Project:
    """Reserved-word names, every data type, and two tables that reference each other."""
    project = Project()
    order = Entity(name="Order", attributes=[
        Attribute(name="id", data_type="INT", is_primary_key=True),
        Attribute(name="select", data_type="TEXT"),
    ])
    user = Entity(name="User", attributes=[
        Attribute(name="user", data_type="BIGINT", is_primary_key=True),
    ] + [
        Attribute(name=f"col_{t.lower()}", data_type=t, size=10 if t in SIZED_DATA_TYPES else None)
        for t in DATA_TYPES
    ])
    group = Entity(name="2fa group", attributes=[
        Attribute(name="id", data_type="INT", is_primary_key=True),
    ])
    for entity in (order, user, group):
        project.add_entity(entity)

    places = Association(name="Places")
    owns = Association(name="Table")          # cycle: user -> order and order -> user
    member = Association(name="Group", attributes=[Attribute(name="since", data_type="DATE")])
    for assoc in (places, owns, member):
        project.add_association(assoc)

    _link(project, order, places, "1", "1")
    _link(project, user, places, "0", "N")
    _link(project, user, owns, "1", "1")
    _link(project, order, owns, "0", "N")
    _link(project, user, member, "0", "N")
    _link(project, group, member, "0", "N")
    return project


def test_bundled_example_runs_on_postgres():
    run_on_postgres(SQLGenerator(FileIO.read_project(str(EXAMPLE))).generate())


def test_reserved_words_types_and_cycles_run_on_postgres():
    run_on_postgres(SQLGenerator(stress_project()).generate())


def associations_project() -> Project:
    """One association of each kind that the MLD rules distinguish."""
    project = Project()

    def entity(name, *keys):
        e = Entity(name=name, attributes=[Attribute(name=k, data_type="INT", is_primary_key=True)
                                          for k in keys or (f"{name.lower()}_id",)])
        project.add_entity(e)
        return e

    def association(name, *legs, attributes=()):
        a = Association(name=name, attributes=[Attribute(name=n, data_type="DATE") for n in attributes])
        project.add_association(a)
        for e, card_min, card_max in legs:
            _link(project, e, a, card_min, card_max)

    person, passport, customer, order = (entity(n) for n in ("Person", "Passport", "Customer", "Order"))
    course, teacher, room, employee = (entity(n) for n in ("Course", "Teacher", "Room", "Employee"))
    flight, airport, booking = (entity(n) for n in ("Flight", "Airport", "Booking"))
    hall = entity("Hall", "building", "number")
    association("Owns", (person, "0", "1"), (passport, "1", "1"))                   # one to one
    association("Places", (order, "1", "1"), (customer, "0", "N"), attributes=["placed_on"])
    association("Teaches", (course, "1", "1"), (teacher, "0", "N"), (room, "0", "N"))
    association("Manages", (employee, "0", "1"), (employee, "0", "N"))             # reflexive
    association("Knows", (person, "0", "N"), (person, "0", "N"))                   # reflexive N-N
    association("Departs", (flight, "1", "1"), (airport, "0", "N"))
    association("Arrives", (flight, "1", "1"), (airport, "0", "N"))                # same entities
    association("Reserves", (booking, "1", "1"), (hall, "0", "N"))                 # composite key
    return project


# Checks that PostgreSQL itself runs after the DDL: each raises, and stops psql, if it fails
CONSTRAINT_CHECKS = """
DO $$ BEGIN
  IF (SELECT is_nullable FROM information_schema.columns
      WHERE table_name = 'passport' AND column_name = 'fk_person_person_id') <> 'NO' THEN
    RAISE EXCEPTION 'passport.fk_person_person_id should be NOT NULL';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM information_schema.table_constraints
                 WHERE table_name = 'passport' AND constraint_type = 'UNIQUE') THEN
    RAISE EXCEPTION 'passport should have a UNIQUE constraint';
  END IF;
  IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name IN ('owns', 'places')) THEN
    RAISE EXCEPTION 'one-to-one and one-to-many associations need no table';
  END IF;
  IF (SELECT count(*) FROM information_schema.table_constraints
      WHERE table_name = 'booking' AND constraint_type = 'FOREIGN KEY') <> 1 THEN
    RAISE EXCEPTION 'booking should have one foreign key, over both columns of hall''s key';
  END IF;
END $$;
"""


def test_every_kind_of_association_runs_on_postgres():
    run_on_postgres(SQLGenerator(associations_project()).generate() + CONSTRAINT_CHECKS)
