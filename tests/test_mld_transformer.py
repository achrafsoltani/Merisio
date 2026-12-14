"""The MERISE rules of the MCD to MLD transformation, and the SQL built from them."""

from src.controllers.mld_transformer import MLDTransformer
from src.controllers.sql_generator import SQLGenerator
from src.models import Association, Attribute, Entity, Link, Project


def build(*associations):
    """A project from (name, [(entity, min, max), ...], [attribute names]) triples. Each
    entity has an INT key named <entity>_id."""
    project, entities = Project(), {}
    for name, legs, attributes in associations:
        association = Association(name=name, attributes=[Attribute(a, "DATE") for a in attributes])
        project.add_association(association)
        for entity_name, minimum, maximum in legs:
            if entity_name not in entities:
                entities[entity_name] = Entity(name=entity_name, attributes=[
                    Attribute(f"{entity_name.lower()}_id", "INT", is_primary_key=True)])
                project.add_entity(entities[entity_name])
            project.add_link(Link(entity_id=entities[entity_name].id, association_id=association.id,
                                  cardinality_min=minimum, cardinality_max=maximum))
    return project


def tables(project):
    return {table.name: table for table in MLDTransformer(project).transform()}


def names(table):
    return [column.name for column in table.columns]


def test_one_to_many_puts_the_key_on_the_x1_side():
    result = tables(build(("places", [("Order", "1", "1"), ("Customer", "0", "N")], [])))
    assert set(result) == {"order", "customer"}
    key = result["order"].get_column("fk_customer_customer_id")
    assert key.is_foreign_key and not key.is_nullable  # (1,1): mandatory
    assert names(result["customer"]) == ["customer_id"]
    optional = tables(build(("places", [("Order", "0", "1"), ("Customer", "0", "N")], [])))
    assert optional["order"].get_column("fk_customer_customer_id").is_nullable  # (0,1)


def test_one_to_many_attributes_move_with_the_key():
    result = tables(build(("holds", [("Person", "1", "1"), ("Passport", "0", "N")], ["since"])))
    assert set(result) == {"person", "passport"}  # no table for the association
    assert names(result["person"]) == ["person_id", "fk_passport_passport_id", "since"]


def test_one_to_one_puts_a_unique_key_on_the_11_side():
    result = tables(build(("holds", [("Person", "0", "1"), ("Passport", "1", "1")], [])))
    assert set(result) == {"person", "passport"}
    assert names(result["person"]) == ["person_id"]
    passport = result["passport"]
    assert not passport.get_column("fk_person_person_id").is_nullable
    assert passport.unique_constraints == [["fk_person_person_id"]]


def test_one_to_one_with_equal_sides_uses_the_first_side():
    for minimum, nullable in (("0", True), ("1", False)):
        result = tables(build(("pairs", [("Husband", minimum, "1"), ("Wife", minimum, "1")], [])))
        assert result["husband"].get_column("fk_wife_wife_id").is_nullable is nullable
        assert result["husband"].is_unique("fk_wife_wife_id")
        assert names(result["wife"]) == ["wife_id"]


def test_many_to_many_makes_a_table():
    result = tables(build(("enrols", [("Student", "0", "N"), ("Course", "1", "N")], ["grade"])))
    enrols = result["enrols"]
    assert names(enrols) == ["fk_student_student_id", "fk_course_course_id", "grade"]
    assert [c.name for c in enrols.get_primary_keys()] == ["fk_student_student_id", "fk_course_course_id"]


def test_three_entities_make_a_table_whatever_the_cardinalities():
    result = tables(build(("teaches", [("Course", "1", "1"), ("Teacher", "0", "N"), ("Room", "0", "N")], [])))
    assert names(result["course"]) == ["course_id"]  # no foreign keys beside the table
    assert len(result["teaches"].get_primary_keys()) == 3


def test_a_reflexive_one_to_many_references_its_own_table():
    result = tables(build(("manages", [("Employee", "0", "1"), ("Employee", "0", "N")], [])))
    key = result["employee"].get_column("fk_employee_employee_id")
    assert key.references_table == "employee" and key.is_nullable


def test_a_reflexive_many_to_many_keeps_two_columns():
    result = tables(build(("knows", [("Person", "0", "N"), ("Person", "0", "N")], [])))
    assert names(result["knows"]) == ["fk_person_person_id", "fk_person_person_id_2"]


def test_two_associations_between_the_same_entities_keep_their_own_keys():
    result = tables(build(("departs_from", [("Flight", "1", "1"), ("Airport", "0", "N")], []),
                          ("arrives_at", [("Flight", "1", "1"), ("Airport", "0", "N")], [])))
    assert names(result["flight"]) == [
        "flight_id", "fk_airport_airport_id", "fk_airport_airport_id_arrives_at"]


def test_a_migrated_attribute_does_not_replace_a_column():
    project = build(("holds", [("Person", "1", "1"), ("Passport", "0", "N")], ["since"]))
    project.get_all_entities()[0].attributes.append(Attribute("since", "DATE"))
    assert names(tables(project)["person"]) == [
        "person_id", "since", "fk_passport_passport_id", "since_holds"]


def test_an_association_with_fewer_than_two_entities_is_ignored():
    project = build(("alone", [("Thing", "0", "N")], ["x"]))
    assert set(tables(project)) == {"thing"}


def composite_key_project():
    project = Project()
    room = Entity(name="Room", attributes=[Attribute("building", "INT", is_primary_key=True),
                                           Attribute("number", "INT", is_primary_key=True)])
    booking = Entity(name="Booking", attributes=[Attribute("booking_id", "INT", is_primary_key=True)])
    reserves = Association(name="reserves")
    project.add_entity(room)
    project.add_entity(booking)
    project.add_association(reserves)
    project.add_link(Link(entity_id=booking.id, association_id=reserves.id,
                          cardinality_min="1", cardinality_max="1"))
    project.add_link(Link(entity_id=room.id, association_id=reserves.id,
                          cardinality_min="0", cardinality_max="N"))
    return project


def test_a_composite_key_is_referenced_by_one_foreign_key():
    booking = tables(composite_key_project())["booking"]
    assert len(booking.foreign_keys) == 1
    assert booking.foreign_keys[0].columns == ["fk_room_building", "fk_room_number"]
    assert booking.foreign_keys[0].references_columns == ["building", "number"]
    assert ("ALTER TABLE booking ADD FOREIGN KEY (fk_room_building, fk_room_number) "
            "REFERENCES room(building, number);") in SQLGenerator(composite_key_project()).generate()


def test_the_sql_follows_the_mld():
    project = build(("holds", [("Person", "0", "1"), ("Passport", "1", "1")], []),
                    ("lives_in", [("Person", "1", "1"), ("City", "0", "N")], ["since"]))
    sql = SQLGenerator(project).generate()
    assert "    fk_person_person_id INT NOT NULL," in sql  # (1,1) side of the one-to-one
    assert "    UNIQUE (fk_person_person_id)" in sql
    assert "    fk_city_city_id INT NOT NULL," in sql  # (1,1) side of the one-to-many
    assert "    since DATE," in sql
    assert "CREATE TABLE lives_in" not in sql and "CREATE TABLE holds" not in sql
    for table in MLDTransformer(project).transform():
        assert f"CREATE TABLE {table.name} (" in sql
        for column in table.columns:
            assert f"    {column.name} " in sql


def test_a_column_renamed_in_the_mld_is_renamed_in_the_sql_whatever_the_table_name():
    project = Project()
    project.add_entity(Entity(name="Order Line", attributes=[
        Attribute("line_id", "INT", is_primary_key=True), Attribute("qty", "INT")]))
    project.set_mld_column_name("ORDER_LINE", "qty", "quantity")  # as the MLD tab keys it
    sql = SQLGenerator(project).generate()
    assert "    quantity INT" in sql
    assert "qty" not in sql
