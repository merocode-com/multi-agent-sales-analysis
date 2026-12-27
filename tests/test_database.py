"""Tests for the read-only database access. They use a small throwaway database."""

import sqlite3
import tempfile
import time
import unittest
from contextlib import closing
from pathlib import Path, PureWindowsPath
from unittest.mock import patch

from app import database
from app.database import QueryError, run_query


class DatabaseTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        # A space and a # in the folder name check that the path is handled safely.
        self.folder = Path(folder.name) / "my data #1"
        self.folder.mkdir()
        self.path = self.folder / "sales.db"
        columns = "sale_id INTEGER PRIMARY KEY, sold_at TEXT, payment TEXT, product TEXT COLLATE NOCASE, amount REAL"
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.execute(f"CREATE TABLE machine_1 ({columns}, card_id TEXT, visit_number INTEGER)")
            connection.execute(f"CREATE TABLE machine_2 ({columns})")
            connection.executemany(
                "INSERT INTO machine_1 VALUES (?, ?, 'card', ?, ?, ?, ?)",
                [(1, "2024-12-01 09:00:00", "Latte", 30.0, "ANON-0000-0000-0001", 1),
                 (2, "2024-12-01 09:30:00", "Latte", 30.0, "ANON-0000-0000-0001", 2),
                 (3, "2025-01-02 14:00:00", "Cocoa", 40.0, "ANON-0000-0000-0002", 1)])
            connection.executemany(
                "INSERT INTO machine_2 VALUES (?, '2025-02-08 10:00:00', 'cash', 'Tea', 15.0)",
                [(number,) for number in range(1, 251)])

    def query(self, sql, machine=1):
        return run_query(machine, sql, self.path)

    def assertRefused(self, sql, machine=1, message=""):
        with self.assertRaisesRegex(QueryError, message) as caught:
            self.query(sql, machine)
        self.assertNotIn("could not be run", str(caught.exception), "The query process crashed")


class NormalQuestions(DatabaseTest):
    def test_returns_column_names_and_rows(self):
        result = self.query("SELECT product, sum(amount) AS total FROM machine_1 GROUP BY product ORDER BY total DESC, product")
        self.assertEqual(result.columns, ["product", "total"])
        self.assertEqual(result.rows, [("Latte", 60.0), ("Cocoa", 40.0)])
        self.assertFalse(result.truncated)

    def test_reads_the_chosen_machine(self):
        self.assertEqual(self.query("SELECT count(*) FROM machine_2", machine=2).rows, [(250,)])

    def test_product_names_ignore_capital_letters(self):
        self.assertEqual(self.query("SELECT count(*) FROM machine_1 WHERE product = 'latte'").rows, [(2,)])

    def test_dates_can_be_grouped(self):
        result = self.query("SELECT strftime('%Y-%m', sold_at) AS month, count(*) FROM machine_1 GROUP BY month")
        self.assertEqual(result.rows, [("2024-12", 2), ("2025-01", 1)])

    def test_with_like_and_window_functions_work(self):
        result = self.query("""
            WITH visits AS (
                SELECT card_id, amount, row_number() OVER (PARTITION BY card_id ORDER BY sold_at) AS visit
                FROM machine_1 WHERE product LIKE '%a%')
            SELECT visit, round(avg(amount), 1) FROM visits GROUP BY visit ORDER BY visit;""")
        self.assertEqual(result.rows, [(1, 35.0), (2, 30.0)])

    def test_groups_can_be_counted(self):
        result = self.query("""
            WITH returning_cards AS (SELECT card_id FROM machine_1 GROUP BY card_id HAVING count(*) > 1)
            SELECT count(*) FROM returning_cards""")
        self.assertEqual(result.rows, [(1,)])

    def test_no_matching_sales_is_not_an_error(self):
        self.assertEqual(self.query("SELECT * FROM machine_1 WHERE amount > 999").rows, [])


class RefusedQueries(DatabaseTest):
    def test_changes_are_refused_and_the_file_stays_the_same(self):
        before = self.path.read_bytes()
        for sql in ["DELETE FROM machine_1", "UPDATE machine_1 SET amount = 0", "DROP TABLE machine_1",
                    "INSERT INTO machine_2 (amount) VALUES (1)", "CREATE TABLE extra (x)",
                    "CREATE TEMP TABLE extra (x)", "VACUUM",
                    "WITH x AS (SELECT 1) DELETE FROM machine_1"]:
            with self.subTest(sql):
                self.assertRefused(sql)
        self.assertEqual(self.path.read_bytes(), before)

    def test_the_database_itself_refuses_changes(self):
        # run_query() stops most of these at the first word. This skips that check
        # to prove that the limits behind it work too.
        before = self.path.read_bytes()
        other = self.folder / "other.db"
        for sql in ["DELETE FROM machine_1", "UPDATE machine_1 SET amount = 0", "DROP TABLE machine_1",
                    "INSERT INTO machine_1 (amount) VALUES (1)", "CREATE TABLE extra (x)",
                    "CREATE TEMP TABLE extra (x)", "PRAGMA table_info(machine_1)", "PRAGMA query_only = OFF",
                    f"ATTACH DATABASE '{other}' AS other", f"VACUUM INTO '{other}'"]:
            with self.subTest(sql), self.assertRaisesRegex(QueryError, "authoriz|prohibited"):
                database._run_in_this_process("machine_1", sql, str(self.path), 5)
        self.assertFalse(other.exists())
        self.assertEqual(self.path.read_bytes(), before)

    def test_other_files_are_refused(self):
        other = self.folder / "other.db"
        self.assertRefused(f"ATTACH DATABASE '{other}' AS other")
        self.assertRefused(f"VACUUM INTO '{other}'")
        self.assertFalse(other.exists())

    def test_the_other_machine_is_refused(self):
        self.assertRefused("SELECT count(*) FROM machine_2", machine=1)
        self.assertRefused("SELECT amount FROM machine_1 UNION ALL SELECT amount FROM machine_2", machine=1)
        self.assertRefused("SELECT (SELECT max(card_id) FROM machine_1) FROM machine_2", machine=2)

    def test_joins_cannot_reach_the_other_machine(self):
        # SQLite does not report columns merged by USING or NATURAL to the authorizer.
        for sql in ["SELECT card_id, sold_at FROM (SELECT 'z' AS card_id, '' AS sold_at) FULL JOIN machine_1 USING (card_id, sold_at)",
                    "SELECT count(*) FROM machine_2 NATURAL JOIN machine_1",
                    "SELECT count(*) FROM machine_2 JOIN machine_1 USING (sale_id)",
                    "SELECT count(*) FROM machine_1"]:
            with self.subTest(sql):
                self.assertRefused(sql, machine=2, message="no such table: machine_1")

    def test_joins_do_not_reveal_file_paths(self):
        self.assertRefused("SELECT file FROM (SELECT 'z' AS file) FULL JOIN pragma_database_list USING (file)")

    def test_database_internals_are_refused(self):
        for sql in ["SELECT * FROM sqlite_master", "PRAGMA table_info(machine_1)",
                    "SELECT * FROM pragma_database_list", "EXPLAIN SELECT * FROM machine_1"]:
            with self.subTest(sql):
                self.assertRefused(sql)

    def test_functions_outside_the_list_are_refused(self):
        for sql in ["SELECT hex(zeroblob(1000))", "SELECT randomblob(10)", "SELECT load_extension('x')",
                    "SELECT sqlite_version()", "SELECT printf('%1000d', 1)", "SELECT * FROM json_each('[1]')"]:
            with self.subTest(sql):
                self.assertRefused(sql)

    def test_more_than_one_statement_is_refused(self):
        self.assertRefused("SELECT 1; SELECT 2")

    def test_empty_text_is_refused(self):
        for sql in ["", "   ", "-- nothing", ";"]:
            with self.subTest(sql):
                self.assertRefused(sql)

    def test_an_unknown_machine_is_refused(self):
        for machine in [3, "machine_1", None]:
            with self.subTest(machine):
                self.assertRefused("SELECT 1", machine)

    def test_a_misspelled_column_in_double_quotes_is_an_error(self):
        # SQLite would otherwise read "amout" as text and return a wrong total.
        self.assertRefused('SELECT sum("amout") FROM machine_1')

    def test_values_that_cannot_be_shown_are_refused(self):
        self.assertRefused("SELECT CAST(product AS BLOB) FROM machine_1")
        self.assertRefused("SELECT 1e999")


class Limits(DatabaseTest):
    def test_a_slow_query_is_stopped(self):
        start = time.monotonic()
        with patch.object(database, "TIME_LIMIT", 0.3), self.assertRaisesRegex(QueryError, "too long"):
            self.query("SELECT count(*) FROM machine_2 a, machine_2 b, machine_2 c WHERE a.amount + c.amount > 99", 2)
        self.assertLess(time.monotonic() - start, 3)

    def test_an_endless_query_is_refused(self):
        self.assertRefused("WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n) SELECT x FROM n LIMIT 5")

    def test_only_the_first_200_rows_are_returned(self):
        result = self.query("SELECT sale_id FROM machine_2 ORDER BY sale_id", 2)
        self.assertEqual(len(result.rows), 200)
        self.assertEqual(result.rows[-1], (200,))
        self.assertTrue(result.truncated)

    def test_exactly_200_rows_is_not_truncated(self):
        result = self.query("SELECT sale_id FROM machine_2 LIMIT 200", 2)
        self.assertEqual(len(result.rows), 200)
        self.assertFalse(result.truncated)

    def test_a_result_with_too_much_text_is_stopped(self):
        text = "x" * 1000
        with self.assertRaisesRegex(QueryError, "too large"):
            self.query(f"SELECT '{text}' FROM machine_2", 2)

    def test_column_names_count_towards_the_size(self):
        name, tables = "x" * 5000, ", ".join(f"a t{number}" for number in range(20))
        with self.assertRaisesRegex(QueryError, "too large"):
            self.query(f'WITH a("{name}") AS (SELECT 1 WHERE 0) SELECT * FROM {tables}')

    def test_error_messages_are_short(self):
        with self.assertRaises(QueryError) as caught:
            self.query("SELECT " + "x" * 5000 + " FROM machine_1")
        self.assertLess(len(str(caught.exception)), 400)

    def test_a_very_long_query_is_refused(self):
        self.assertRefused("SELECT 1 -- " + "x" * 20_000)

    def test_text_cannot_grow_without_limit(self):
        doubled = "SELECT product || product || product || product AS t FROM machine_1"
        for _ in range(12):
            doubled = f"SELECT t || t || t || t AS t FROM ({doubled})"
        start = time.monotonic()
        with patch.object(database, "TIME_LIMIT", 0.5):
            self.assertRefused(f"SELECT length(t) FROM ({doubled})")
        self.assertLess(time.monotonic() - start, 5)

    def test_a_query_that_needs_too_much_memory_is_stopped(self):
        with patch.object(database, "TIME_LIMIT", 30), self.assertRaisesRegex(QueryError, "memory"):
            self.query("SELECT a.product || b.product || c.product AS t FROM machine_2 a, machine_2 b, machine_2 c ORDER BY t", 2)


class SeparateProcess(DatabaseTest):
    def test_api_keys_are_not_passed_to_the_query_process(self):
        with (patch.dict("os.environ", {"OPENAI_API_KEY": "test-value"}),
              patch.object(database.subprocess, "run", wraps=database.subprocess.run) as run):
            self.assertEqual(self.query("SELECT 1").rows, [(1,)])
        self.assertNotIn("OPENAI_API_KEY", run.call_args.kwargs["env"])

    def test_text_that_is_not_valid_is_refused(self):
        self.assertRefused("SELECT '\ud800'")
        self.assertRefused("SELECT 1\0")


class DatabaseAddress(unittest.TestCase):
    def test_local_and_network_folders_open_read_only(self):
        self.assertEqual(database._read_only_address(PureWindowsPath(r"C:\my data\a.db")), "file:///C:/my%20data/a.db?mode=ro")
        self.assertEqual(database._read_only_address(PureWindowsPath(r"\\server\share\a.db")), "file:////server/share/a.db?mode=ro")


class MissingDatabase(unittest.TestCase):
    def test_a_missing_database_gives_a_clear_message_and_is_not_created(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sales.db"
            with self.assertRaisesRegex(QueryError, "02_clean.ipynb"):
                run_query(1, "SELECT 1", path)
            self.assertFalse(path.exists())

    def test_a_missing_table_gives_a_clear_message(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sales.db"
            sqlite3.connect(path).close()
            with self.assertRaisesRegex(QueryError, "incomplete"):
                run_query(1, "SELECT 1", path)


if __name__ == "__main__":
    unittest.main()
