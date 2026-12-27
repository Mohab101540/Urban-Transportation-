"""Checks the schema file, and the live database if .env exists. Run with: python -m pytest"""
import re
import sys
from pathlib import Path

import mysql.connector
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from mysql.connector import errorcode  # noqa: E402

from load_database import GROUPS, TABLES, connect, read_settings, statements  # noqa: E402

SCHEMA = (ROOT / "sql" / "schema.sql").read_text("utf-8")
CREATED = {re.match(r"CREATE TABLE (\w+)", s)[1]: s for s in statements(SCHEMA)
           if s.startswith("CREATE")}
needs_database = pytest.mark.skipif(not (ROOT / ".env").exists(), reason="no .env file")


def test_every_table_has_a_primary_key_and_is_loaded():
    assert set(CREATED) == set(TABLES) and len(TABLES) == 17
    assert all("PRIMARY KEY" in text for text in CREATED.values())


def test_every_table_is_in_the_data_dictionary():
    dictionary = (ROOT / "documentation" / "data_dictionary.md").read_text("utf-8")
    assert [table for table in TABLES if f"`{table}`" not in dictionary] == []


def test_parents_are_loaded_in_an_earlier_group():
    group_of = {table: i for i, group in enumerate(GROUPS) for table in group}
    for table, text in CREATED.items():
        for parent in re.findall(r"REFERENCES (\w+)", text):
            assert group_of[parent] < group_of[table], f"{table} needs {parent} first"


def test_comments_do_not_break_the_statements():
    assert statements("-- a; b\nSELECT 1; -- c\n\nSELECT 2;\n") == ["SELECT 1", "SELECT 2"]


def test_a_missing_password_stops_the_run(tmp_path):
    env = tmp_path / ".env"
    with pytest.raises(SystemExit):
        read_settings(env)
    env.write_text("MYSQL_HOST=x\nMYSQL_PORT=1\nMYSQL_USER=u\nMYSQL_PASSWORD=\nMYSQL_DATABASE=d\n")
    with pytest.raises(SystemExit, match="MYSQL_PASSWORD"):
        read_settings(env)


@needs_database
@pytest.mark.parametrize("rule, insert", [
    (errorcode.ER_DUP_ENTRY, "INSERT INTO calendar SELECT * FROM calendar LIMIT 1"),
    (errorcode.ER_NO_REFERENCED_ROW_2, "INSERT INTO bus_hourly_share "
     "SELECT 'NOPE', weekday_riders_per_day, " + ", ".join(f"hour_{h}" for h in range(24)) + " FROM bus_hourly_share LIMIT 1"),
    (errorcode.ER_CHECK_CONSTRAINT_VIOLATED, "INSERT INTO express_load VALUES "
     "('X27', 'N', 20230403, 'Weekend', 24, 0.50, 9, 0)"),
    (errorcode.ER_CHECK_CONSTRAINT_VIOLATED, "INSERT INTO express_load VALUES "
     "('X27', 'N', 20230403, 'Weekend', 3, 1.2, 9, 0)"),
    (errorcode.ER_CHECK_CONSTRAINT_VIOLATED, "INSERT INTO site_stop_links "
     "SELECT s.site_id, b.stop_id, 251 FROM count_sites AS s, bus_stops AS b LIMIT 1"),
])
def test_the_database_rejects_bad_rows(rule, insert):
    connection = connect()
    try:
        with pytest.raises(mysql.connector.Error) as error:
            connection.cursor().execute(insert)
        assert error.value.errno == rule  # not a typing mistake, but the rule itself
    finally:
        connection.rollback()
        connection.close()
