import unittest
from pipeline.db_utilities import SQLite3DatabaseConnection, query_db, get_table_names
from tempfile import TemporaryDirectory
from pathlib import Path
import pandas
import sqlite3
from unittest.mock import patch, MagicMock

class TestSQLite3DatabaseConnection(unittest.TestCase):
    def setUp(self):
        self.logger_name = SQLite3DatabaseConnection.__module__

        tmp_dir = TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)

        self.dummy_db = str(Path(tmp_dir.name) / "database.db")

        dummy_data = {
            "Starters": pandas.DataFrame({
                "food_code": [1,2,3],
                "name": ["Soup", "Salad", "Garlic Bread"],
                "price": ["£14", "£5", "£5"],
                "calories": [200, 150, 400]
            }),
            "Tables": pandas.DataFrame({
                "table_id": [1,2,3],
                "description": ["by the window", "main area", "balcony"],
                "seats": [4, 6, 2],
                "price": [None, None, "£10"],
                "booking": [False, False, True]
            }),
            "Staff": pandas.DataFrame({
                "staff_id": [1,2,3],
                "name": ["John Doe", "Mary-Sue Smith", "Hengry IV"],
                "email": ["john@example.com", "sue@example.com", None],
                "wages(£/hr)": [20.55, 50, None]
            })
        }
        for table_name, df in dummy_data.items():
            with sqlite3.connect(self.dummy_db) as conn:
                df.to_sql(table_name, conn, if_exists='replace', index=False)
                conn.commit()
            conn.close()

    def test_sqlite3dbconnection_context_manager_commits_and_closes_on_success(self):
        with SQLite3DatabaseConnection (self.dummy_db) as conn:
            self.assertIsInstance(conn, sqlite3.Connection)
            curs = conn.cursor()
            curs.execute("""INSERT INTO 'Staff' VALUES (4, "Jack Frost", "jack@example.com", 30.50);""")
        with self.assertRaises(sqlite3.ProgrammingError):
            curs.execute("""SELECT * FROM "Staff";""").fetchall()

        with SQLite3DatabaseConnection (self.dummy_db) as conn:
            curs = conn.cursor()
            staff_members = curs.execute("""SELECT name FROM "Staff";""").fetchall()  
        self.assertIn(("Jack Frost",), staff_members)

        with self.assertRaises(sqlite3.ProgrammingError):
            curs.execute("""SELECT * FROM "Staff";""").fetchall()

    def test_sqlite3dbconnection_context_manager_exception_in_with_block_rollsback_propagates_and_logs_critical(self):
        with self.assertLogs(logger=self.logger_name, level="WARNING"):
            with self.assertRaises(sqlite3.OperationalError):
                with SQLite3DatabaseConnection(self.dummy_db) as conn:
                    curs = conn.cursor()
                    curs.execute("""INSERT INTO 'Staff' VALUES (4, "Jack Frost", "jack@example.com", 30.50);""")
                    curs.execute("""SELECT * FROM "Drinks";""")

            with self.assertRaises(sqlite3.ProgrammingError):
                conn.execute("SELECT 1")

            with SQLite3DatabaseConnection(self.dummy_db) as conn:
                count = conn.cursor().execute("""SELECT COUNT(*) as num_staff FROM "Staff";""").fetchall()
            self.assertListEqual(count, [(3,)])

    @patch("pipeline.db_utilities.sqlite3.connect")
    def test_sqlite3dbconnection_context_manager_enter_failure_commits_and_closes(self, mock_sqlite3_connect):
        mock_sqlite3_connect.side_effect = sqlite3.Error("connect Failed")

        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(sqlite3.Error):
                with SQLite3DatabaseConnection(self.dummy_db) as conn:
                    conn.cursor().execute("""SELECT * FROM "Staff";""")
                    self.assertIsNone(conn)


    @patch("pipeline.db_utilities.sqlite3.connect")
    def test_sqlite3dbconnection_context_manager_clean_exit_rollsback_closes_and_logs_critical(self, mock_sqlite3_connect):
        mock_sqlite3_connect.return_value.commit.side_effect = sqlite3.Error
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(sqlite3.Error):
                with SQLite3DatabaseConnection(self.dummy_db) as conn:
                    conn.cursor().execute("""SELECT * FROM "Staff";""")


    @patch("pipeline.db_utilities.sqlite3.connect")
    def test_sqlite3dbconnection_context_manager_exception_exit_rollsback_closes_and_logs_critical(self, mock_sqlite3_connect):
        mock_sqlite3_connect.return_value.rollback.side_effect = sqlite3.Error
        mock_sqlite3_connect.return_value.close.side_effect = sqlite3.Error

        with self.assertLogs(logger=self.logger_name, level="WARNING"):
            with self.assertRaises(sqlite3.Error):
                with SQLite3DatabaseConnection(self.dummy_db) as conn:
                    conn.cursor().execute("""INSERT INTO 'Staff' VALUES (4, "Jack Frost", "jack@example.com", 30.50);""")


class TestHelpers(unittest.TestCase):
    def setUp(self):
        self.logger_name = "pipeline.db_utilities"

        tmp_dir = TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        
        self.tmp_database = Path(tmp_dir.name) / "database.db"
        self.dummy_database = str(self.tmp_database)
        dummy_data = {
            "Starters": pandas.DataFrame({
                "food_code": [1,2,3],
                "name": ["Soup", "Salad", "Garlic Bread"],
                "price": ["£14", "£5", "£5"],
                "calories": [200, 150, 400]
            }),
            "Tables": pandas.DataFrame({
                "table_id": [1,2,3],
                "description": ["by the window", "main area", "balcony"],
                "seats": [4, 6, 2],
                "price": [None, None, "£10"],
                "booking": [False, False, True]
            }),
            "Staff": pandas.DataFrame({
                "staff_id": [1,2,3],
                "name": ["John Doe", "Mary-Sue Smith", "Hengry IV"],
                "email": ["john@example.com", "sue@example.com", None],
                "wages(£/hr)": [20.55, 50, None]
            })
        }
        for table_name, df in dummy_data.items():
            with sqlite3.connect(self.dummy_database) as conn:
                df.to_sql(table_name, conn, if_exists='replace', index=False)
                conn.commit()
            conn.close()
    

############################################################TEST: query_db()#############################################################
    def test_query_db_success(self):
        query = """SELECT COUNT(*) as num_staff from "Staff" where "wages(£/hr)" < 30;"""
        actual = query_db(self.dummy_database, query)["num_staff"].iloc[0]
        expected = pandas.DataFrame({"num_staff": [1]})["num_staff"].iloc[0]

        self.assertEqual(actual, expected)

    def test_query_db_pandas_invalid_query_logs_critical_and_raises(self):
        invalid_query = """SELECT * FROM desserts;"""
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(pandas.errors.DatabaseError):
                query_db(self.dummy_database, invalid_query)

    def test_query_db_sqlite_failures_logs_critical_and_raises(self):
        failing_query = "DELETE table;"
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(sqlite3.Error):
                query_db(self.dummy_database, failing_query)
                
    @patch("pipeline.db_utilities.SQLite3DatabaseConnection")
    def test_query_db_invalid_database_path_logs_critical_and_raises(self, mock_sqlite3_database_connection):
        mock_sqlite3_database_connection.side_effect = OSError("Simulated OSError")
        valid_query = "SELECT * FROM sqlite_master;"
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(OSError):
                query_db(self.dummy_database, valid_query)


############################################################TEST: get_table_names()#############################################################

    def test_get_table_names_success(self):
        expected = ["Starters", "Tables", "Staff"]
        actual = get_table_names(self.dummy_database)
        self.assertListEqual(expected, actual)

    @patch("pipeline.db_utilities.query_db")
    def test_get_table_names_query_not_subscribable_logs_critical_and_raises(self, mock_query_db):
        mock_query_db.return_value = None
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(TypeError):
                get_table_names(self.dummy_database)

    @patch("pipeline.db_utilities.query_db")
    def test_get_table_names_missing_tbl_name_logs_critical_and_raises(self, mock_query_db):
        mock_query_db.return_value = pandas.DataFrame({"wrong_col": ["Drinks"]})
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(KeyError):
                get_table_names(self.dummy_database)

    @patch("pipeline.db_utilities.query_db")
    def test_get_table_names_non_listable_object_logs_critical_and_raises(self, mock_query_db):
        mock_query_db.return_value = {"tbl_name": ["Drinks"]}
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(AttributeError):
                get_table_names(self.dummy_database)



