import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from pathlib import Path
from pipeline.database_checker import IncomingDatabaseCheck
import json
from pipeline.db_utilities import SQLite3DatabaseConnection
from pandas import DataFrame
import datetime as dt 

class TestIncomingDatabaseCheck(unittest.TestCase):

    def setUp(self):
        self.logger_name = IncomingDatabaseCheck.__module__

        self.tmp_ctx = TemporaryDirectory()
        self.addCleanup(self.tmp_ctx.cleanup)
        
        tmp_path = Path(self.tmp_ctx.name)
        self.original_db = str(tmp_path / "original_db.db")
        self.source_db_w_update = str(tmp_path / "source_db_w_update.db")
        self.source_db_invalid_tables = str(tmp_path / "source_db_invalid_tables.db")
        self.source_db_invalid_schema = str(tmp_path / "source_db_invalid_schema.db")
        self.db_version_logs = tmp_path / "db_version_logs.json"
        self.db_version_logs.touch()
        original_db_data = {
        'cademycode_students': DataFrame({
            'uuid': [1,2,3],
            'name': ['John Doe', 'Mary-Sue Smith', 'Jake the Snake'],
            'dob': ['1999-01-01', '2000-12-30', 'i_wasn\'t_born_yesterday'],
            'sex': ['Male', 'Female', 'Snake'],
            'contact_info': [
                '{"mailing_address":"123 Main Street, Anywhere, Somewhere, 4567","email":"john.doe@example.com"}',
                '{"mailing_address":"456 Elm Street, Springfield, IL, 62701","email":"sue@example.com"}',
                'The Amazon'
                ],
            'job_id': ['1','2','hss'],
            'num_course_taken': ['1', '2', 'hss'],
            'incoming_career_path_id': ['1', '2', 'hss'],
            'time_spent_hrs': ['140.3', '260', 'asleep'],
        }),
        'cademycode_jobs': DataFrame({
            'career_path_id': ['1', '2' ,'3'],
            'career_path_name': ['data scientist', 'ux/ui designer', 'iOS developer'],
            'hours_to_complete': ['20', '25', '30']
            }),
        'cademycode_student_jobs': DataFrame({
            'job_id': ['1', '2' ,'3'], 
            'job_category': ['software engineer', 'financial services', 'creative'],
            'avg_salary': ['65000', '70000', '60000']
            })
    }
        source_db_w_update_data = {
        'cademycode_students': DataFrame({
            'uuid': [1,2,3,4],
            'name': ['John Doe', 'Mary-Sue Smith', 'Jake the Snake', "Lighting McQueen"],
            'dob': ['1999-01-01', '2000-12-30', 'i_wasn\'t_born_yesterday', '2006-09-05'],
            'sex': ['Male', 'Female', 'Snake', 'Car'],
            'contact_info': [
                '{"mailing_address":"123 Main Street, Anywhere, Somewhere, 4567","email":"john.doe@example.com"}',
                '{"mailing_address":"456 Elm Street, Springfield, IL, 62701","email":"sue@example.com"}',
                'The Amazon',
                '{"mailing_address":"Pisoton Cup Way, Radiator Springs, AZ 86001", "email":"kahow95@example.org"}'
                ],
            'job_id': ['1','2','hss', 'Racer'],
            'num_course_taken': ['1', '2', 'hss', '95'],
            'incoming_career_path_id': ['1', '2', 'hss', '100'],
            'time_spent_hrs': ['140.3', '260', 'asleep', '~=-o--o>'],
        }),
        'cademycode_jobs': DataFrame({
            'career_path_id': ['1', '2' ,'3'],
            'career_path_name': ['data scientist', 'ux/ui designer', 'iOS developer'],
            'hours_to_complete': ['20', '25', '30']
            }),
        'cademycode_student_jobs': DataFrame({
            'job_id': ['1', '2' ,'3'], 
            'job_category': ['software engineer', 'financial services', 'creative'],
            'avg_salary': ['65000', '70000', '60000']
            })
    }
        source_db_invalid_tables_data = {
        'cademycode_students': DataFrame({
            'uuid': [1,2,3,4],
            'name': ['John Doe', 'Mary-Sue Smith', 'Jake the Snake', "Lighting McQueen"],
            'dob': ['1999-01-01', '2000-12-30', 'i_wasn\'t_born_yesterday', '2006-09-05'],
            'sex': ['Male', 'Female', 'Snake', 'Car'],
            'contact_info': [
                '{"mailing_address":"123 Main Street, Anywhere, Somewhere, 4567","email":"john.doe@example.com"}',
                '{"mailing_address":"456 Elm Street, Springfield, IL, 62701","email":"sue@example.com"}',
                'The Amazon',
                '{"mailing_address":"Pisoton Cup Way, Radiator Springs, AZ 86001", "email":"kahow95@example.org"}'
                ],
            'course_name': ['Chess', 'Snakes and Ladders', 'Mice', '95'],
            'incoming_career_path_id': ['1', '2', 'hss', '100'],
            'time_spent_hrs': ['140.3', '260', 'asleep', '~=-o--o>'],
        }),
        'Games': DataFrame({
            'career_path_id': ['1', '2' ,'3'],
            'career_path_name': ['data scientist', 'ux/ui designer', 'iOS developer'],
            'hours_to_complete': ['20', '25', '30']
            }),
        'cademycode_student_jobs': DataFrame({
            'job_id': ['1', '2' ,'3'], 
            'job_category': ['software engineer', 'financial services', 'creative'],
            'avg_salary': ['65000', '70000', '60000']
            })
    }
        source_db_invalid_schema_data = {
        'cademycode_students': DataFrame({
            'uuid': [1,2,3,4],
            'full_name': ['John Doe', 'Mary-Sue Smith', 'Jake the Snake', "Lighting McQueen"],
            'dob': ['1999-01-01', '2000-12-30', 'i_wasn\'t_born_yesterday', '2006-09-05'],
            'sex': ['Male', 'Female', 'Snake', 'Car'],
            'contact_info': [
                '{"mailing_address":"123 Main Street, Anywhere, Somewhere, 4567","email":"john.doe@example.com"}',
                '{"mailing_address":"456 Elm Street, Springfield, IL, 62701","email":"sue@example.com"}',
                'The Amazon',
                '{"mailing_address":"Pisoton Cup Way, Radiator Springs, AZ 86001", "email":"kahow95@example.org"}'
                ],
            'job_id': ['1','2','hss', 'Racer'],
            'num_course_taken': ['1', '2', 'hss', '95'],
            'incoming_career_path_id': ['1', '2', 'hss', '100'],
            'time_spent_hrs': ['140.3', '260', 'asleep', '~=-o--o>'],
        }),
        'cademycode_jobs': DataFrame({
            'career_path_id': ['1', '2' ,'3'],
            'career_path_name': ['data scientist', 'ux/ui designer', 'iOS developer'],
            'hours_to_complete': ['20', '25', '30']
            }),
        'cademycode_student_jobs': DataFrame({
            'job_id': ['1', '2' ,'3'], 
            'job_category': ['software engineer', 'financial services', 'creative'],
            'avg_salary': ['65000', '70000', '60000']
            })
    }
        for database, data in [
            (self.original_db, original_db_data), 
            (self.source_db_w_update, source_db_w_update_data), 
            (self.source_db_invalid_tables, source_db_invalid_tables_data),
            (self.source_db_invalid_schema, source_db_invalid_schema_data)]:
            with SQLite3DatabaseConnection(database) as connection:
                for table_name, df in data.items():
                    df.to_sql(table_name, connection, if_exists='replace', index=False)

        self.call_on_original_db = IncomingDatabaseCheck(source_db=self.original_db, db_version_log_path=self.db_version_logs)
        self.call_on_updated_db = IncomingDatabaseCheck(source_db=self.source_db_w_update, db_version_log_path=self.db_version_logs)
        self.call_on_invalid_tables_db = IncomingDatabaseCheck(source_db=self.source_db_invalid_tables, db_version_log_path=self.db_version_logs)
        self.call_on_invalid_schema_db = IncomingDatabaseCheck(source_db=self.source_db_invalid_schema, db_version_log_path=self.db_version_logs)
 
############################################################TEST: db_version_info()#############################################################
    def test_db_version_info_first_run_success(self):
        #Test case - first run(the logs are empty)
        outcome_first_run = self.call_on_original_db.db_version_info()
        self.assertEqual(outcome_first_run, "first_run")

        #Test case - second run (there is only one log):
    def test_db_version_info_second_run_success(self):
        expected_original_db_version_info = {"version": 0, "captured at": "2026-12-03T17:00:00Z", "source_db_path": self.original_db, "rows_added": 3, "rows_deleted": 0}
        with open(Path(self.db_version_logs), 'w') as log_file:
                    log_file.write(json.dumps(expected_original_db_version_info) + "\n")

        self.call_on_updated_db.db_version_info()

        expected_original_db = self.original_db
        actual_original_db = self.call_on_updated_db.original_db
        
        self.assertEqual(expected_original_db, actual_original_db)
        
        actual_previous_db_info = self.call_on_updated_db.previous_db_version_info
        self.assertEqual(expected_original_db_version_info, actual_previous_db_info)

        #Test case - nth run (there are two or more logs):
    def test_db_version_info_nth_run_success(self):
        expected_original_db_version_info = {"version": 0, "captured at": "2026-12-03T17:00:00Z", "source_db_path": self.original_db, "rows_added": 3, "rows_deleted": 0}      
        expected_previous_db_version_info = {"version": 1, "captured at": "2026-12-03T17:00:00Z", "source_db_path": self.source_db_w_update, "rows_added": 1, "rows_deleted": 0}
        with open(Path(self.db_version_logs), 'a') as log_file:
            log_file.write(json.dumps(expected_original_db_version_info) + "\n")
            log_file.write(json.dumps(expected_previous_db_version_info) + "\n")
        
        self.call_on_original_db.db_version_info()

        actual_original_db = self.call_on_original_db.original_db
        actual_previous_db_info_nth_run = self.call_on_original_db.previous_db_version_info
        self.assertEqual(expected_original_db_version_info["source_db_path"], actual_original_db)
        self.assertEqual(expected_previous_db_version_info, actual_previous_db_info_nth_run)

       
    def test_db_version_info_missing_file_logs_critical_and_raises(self):
        self.db_version_logs.unlink()
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(FileNotFoundError):
                self.call_on_original_db.db_version_info()

    def test_db_version_info_corrupt_json_logs_critical_and_raises(self):
        corrupt_json_log = '{"version": 1, "captured at": "2026-12-03T17:00:00Z", "source_db_path": self.source_db_w_update, "rows_added": 1, "rows_deleted": 0'
        with open(self.db_version_logs, "w") as log_file:
            log_file.write(corrupt_json_log)

        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(json.JSONDecodeError):
                self.call_on_original_db.db_version_info()

    def test_db_version_info_missing_source_db_path_key_logs_critical_and_raises(self):
        missing_source_db_path_key_log = {"version": 1, "captured at": "2026-12-03T17:00:00Z", "rows_added": 1, "rows_deleted": 0}
        with open(self.db_version_logs, "w") as log_file:
            log_file.write(json.dumps(missing_source_db_path_key_log) + "\n")

        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(KeyError):
                self.call_on_original_db.db_version_info()

############################################################TEST: has_expected_table()#############################################################

    def test_has_expected_tables_success(self):
        
        #Test case: no_updates
        self.call_on_original_db.original_db = self.original_db
        outcome_no_update = self.call_on_original_db.has_expected_tables() 
        self.assertTrue(outcome_no_update)

        #Test case: updates
        self.call_on_updated_db.original_db = self.original_db
        outcome_w_update = self.call_on_updated_db.has_expected_tables()
        self.assertTrue(outcome_w_update)

        #Test case:invalid database
        self.call_on_invalid_tables_db.original_db = self.original_db
        outcome_w_invalid_db = self.call_on_invalid_tables_db.has_expected_tables()
        self.assertFalse(outcome_w_invalid_db)


############################################################TEST: has_compatible_schema()#############################################################

    def test_has_compatible_schema_succes(self):
        #Test case - has compatilbe schema:
        self.call_on_original_db.original_db = self.original_db
        outcome_w_compatible_schema = self.call_on_original_db.has_compatible_schema()
        self.assertTrue(outcome_w_compatible_schema)

        #Test case - incompatible schema:
        self.call_on_invalid_tables_db.original_db = self.original_db
        outcome_w_incompatible_schema = self.call_on_invalid_tables_db.has_compatible_schema()
        self.assertFalse(outcome_w_incompatible_schema)

############################################################TEST: compare_against_previous_db()#############################################################

    def test_compare_against_previous_db_no_updates_success(self):
        #Test case - no updates:
        self.call_on_original_db.previous_db = self.original_db
        self.call_on_original_db.original_db = self.original_db

        self.call_on_original_db.compare_against_previous_db()
        actual_rows_added = self.call_on_original_db.rows_added
        actual_rows_deleted = self.call_on_original_db.rows_deleted      
        self.assertEqual(actual_rows_added, 0)
        self.assertEqual(actual_rows_deleted, 0)

    def test_compare_against_previous_db_w_updates_success(self):
        #Test case - updates:
        self.call_on_updated_db.previous_db = self.original_db
        self.call_on_updated_db.original_db = self.original_db

        self.call_on_updated_db.compare_against_previous_db()
        actual_rows_added = self.call_on_updated_db.rows_added
        actual_rows_deleted = self.call_on_updated_db.rows_deleted
        self.assertEqual(actual_rows_added, 1)
        self.assertEqual(actual_rows_deleted, 0)

############################################################TEST: log_incoming_db_version()#############################################################
    @patch("src.pipeline.database_checker.dt.datetime", wraps=dt.datetime)
    def test_log_incoming_db_version_success(self, mock_datetime):
        fixed_dt_now = dt.datetime(2026, 12, 9, 19, 50, tzinfo=dt.timezone.utc)
        mock_datetime.now.return_value = fixed_dt_now
        with open(self.db_version_logs, 'w') as f:
            f.write(json.dumps({"version": 0, "captured at": "2026-12-03T17:00:00Z", "source_db_path": self.original_db, "rows_added": 3, "rows_deleted": 0})+"\n")
        self.call_on_updated_db.previous_db_version_info = {"version": 0}
        self.call_on_updated_db.rows_added = 1
        self.call_on_updated_db.rows_deleted = 0
        self.call_on_updated_db.log_incoming_db_version() 

        expected_db_version_log = {"version": 1, "captured at": fixed_dt_now.isoformat(), "source_db_path": self.source_db_w_update, "rows_added": 1, "rows_deleted": 0}
        with open(self.db_version_logs, "r") as f:
            db_version_logs = [line.strip() for line in f if line.strip() ]
            outcome_db_version_log = json.loads(db_version_logs[-1])

        self.assertEqual(expected_db_version_log, outcome_db_version_log)

    def test_log_incoming_version_missing_version_key_logs_critical_and_raises(self):
        self.call_on_updated_db.previous_db_version_info = {}
        self.call_on_updated_db.source_db = self.source_db_w_update
        self.call_on_updated_db.rows_added = 1
        self.call_on_updated_db.rows_deleted = 0

        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(KeyError):
                self.call_on_updated_db.log_incoming_db_version()

    def test_log_incoming_version_non_numeric_version_logs_critical_and_raises(self):
        self.call_on_updated_db.previous_db_version_info = {"version": "zero"}
        self.call_on_updated_db.source_db = self.source_db_w_update
        self.call_on_updated_db.rows_added = 1
        self.call_on_updated_db.rows_deleted = 0
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(TypeError):
                self.call_on_updated_db.log_incoming_db_version()

    def test_log_incoming_db_version_unserializable_rows_added_logs_critical_and_raise(self):
        self.call_on_updated_db.previous_db_version_info = {"version": 0}
        self.call_on_updated_db.source_db = self.source_db_w_update
        self.call_on_updated_db.rows_added = b"1"
        self.call_on_updated_db.rows_deleted = 0
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(TypeError):
                self.call_on_updated_db.log_incoming_db_version()

    def test_log_incoming_version_unwritable_log_file_logs_critical_and_raises(self):
        self.call_on_updated_db.previous_db_version_info = {"version": 0}
        self.call_on_updated_db.source_db = self.source_db_w_update
        self.call_on_updated_db.rows_added = 1
        self.call_on_updated_db.rows_deleted = 0
        self.db_version_logs.chmod(0o444)
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(OSError):
                self.call_on_updated_db.log_incoming_db_version()

############################################################TEST: run_checks()#############################################################
    @patch.object(IncomingDatabaseCheck, "has_expected_tables")
    @patch.object(IncomingDatabaseCheck, "has_compatible_schema")
    @patch.object(IncomingDatabaseCheck, "compare_against_previous_db")
    @patch("pipeline.database_checker.query_db")
    @patch.object(IncomingDatabaseCheck, "log_incoming_db_version")
    @patch.object(IncomingDatabaseCheck,"db_version_info")
    def test_run_checks_first_run_success(
        self,
        mock_db_version_info,
        mock_log_incoming_db_version,
        mock_query_db,
        mock_compare_against_previous_db,
        mock_has_compatible_schema, 
        mock_has_expected_tables
    ):
        mock_db_version_info.return_value = "first_run"
        mock_query_db.return_value = DataFrame({"rows_added": [3], "rows_deleted": [0]})
        with self.assertLogs(logger=self.logger_name, level="INFO"):
            self.call_on_original_db.run_checks()

            self.assertEqual(self.call_on_original_db.previous_db_version_info, {"version": -1})
            self.assertEqual(self.call_on_original_db.rows_added, 3)
            self.assertEqual(self.call_on_original_db.rows_deleted, 0)

            mock_db_version_info.assert_called_once()
            mock_query_db.assert_called_once()
            mock_log_incoming_db_version.assert_called_once()
            mock_compare_against_previous_db.assert_not_called()
            mock_has_compatible_schema.assert_not_called()
            mock_has_expected_tables.assert_not_called()
        
    @patch.object(IncomingDatabaseCheck, "has_expected_tables")
    @patch.object(IncomingDatabaseCheck, "has_compatible_schema")
    @patch.object(IncomingDatabaseCheck, "compare_against_previous_db")
    @patch.object(IncomingDatabaseCheck, "log_incoming_db_version")
    @patch.object(IncomingDatabaseCheck,"db_version_info")
    def test_run_checks_has_expected_tables_is_not_true_success(
        self,
        mock_db_version_info,
        mock_log_incoming_db_version,
        mock_compare_against_previous_db,
        mock_has_compatible_schema, 
        mock_has_expected_tables
    ):
        with self.assertLogs(logger=self.logger_name, level="INFO"):

            self.call_on_invalid_tables_db.run_checks()

            mock_db_version_info.assert_called_once()
            self.assertTrue(mock_db_version_info)
            mock_has_expected_tables.assert_called_once()

            mock_has_compatible_schema.assert_not_called()
            mock_compare_against_previous_db.assert_not_called()
            mock_log_incoming_db_version.asset_not_called()

    @patch.object(IncomingDatabaseCheck, "has_expected_tables")
    @patch.object(IncomingDatabaseCheck, "has_compatible_schema")
    @patch.object(IncomingDatabaseCheck, "compare_against_previous_db")
    @patch.object(IncomingDatabaseCheck, "log_incoming_db_version")
    @patch.object(IncomingDatabaseCheck,"db_version_info")
    def test_run_checks_has_compatible_schema_is_not_true_success(
        self,
        mock_db_version_info,
        mock_log_incoming_db_version,
        mock_compare_against_previous_db,
        mock_has_compatible_schema, 
        mock_has_expected_tables
    ):
        mock_has_expected_tables.return_value = True

        with self.assertLogs(logger=self.logger_name, level="INFO"):
        
            self.call_on_invalid_schema_db.run_checks()

            mock_db_version_info.assert_called_once()
            self.assertTrue(mock_db_version_info)
            mock_has_expected_tables.assert_called_once()
            self.assertTrue(mock_has_expected_tables)
            mock_has_compatible_schema.assert_called_once()

            mock_compare_against_previous_db.assert_not_called()
            mock_log_incoming_db_version.assert_not_called()

    @patch.object(IncomingDatabaseCheck, "has_expected_tables")
    @patch.object(IncomingDatabaseCheck, "has_compatible_schema")
    @patch.object(IncomingDatabaseCheck, "compare_against_previous_db")
    @patch.object(IncomingDatabaseCheck, "log_incoming_db_version")
    @patch.object(IncomingDatabaseCheck,"db_version_info")
    def test_run_checks_has_compatible_schema_is_true_no_update_success(
        self,
        mock_db_version_info,
        mock_log_incoming_db_version,
        mock_compare_against_previous_db,
        mock_has_compatible_schema, 
        mock_has_expected_tables
    ):

        mock_has_expected_tables.return_value = True
        mock_has_compatible_schema.return_value = True

        with self.assertLogs(logger=self.logger_name, level="INFO"):

            self.call_on_updated_db.rows_added = 0
            self.call_on_updated_db.rows_deleted = 0

            self.call_on_updated_db.run_checks()

            mock_db_version_info.assert_called_once()
            self.assertTrue(mock_db_version_info)
            mock_has_expected_tables.assert_called_once()
            self.assertTrue(mock_has_expected_tables)
            mock_has_compatible_schema.assert_called_once()
            self.assertTrue(mock_has_compatible_schema)
            mock_compare_against_previous_db.assert_called_once()

            mock_log_incoming_db_version.assert_not_called()


    @patch.object(IncomingDatabaseCheck, "has_expected_tables")
    @patch.object(IncomingDatabaseCheck, "has_compatible_schema")
    @patch.object(IncomingDatabaseCheck, "compare_against_previous_db")
    @patch.object(IncomingDatabaseCheck, "log_incoming_db_version")
    @patch.object(IncomingDatabaseCheck,"db_version_info")
    def test_run_checks_has_compatible_schema_is_true_w_update_success(
        self,
        mock_db_version_info,
        mock_log_incoming_db_version,
        mock_compare_against_previous_db,
        mock_has_compatible_schema, 
        mock_has_expected_tables
    ):

        mock_has_expected_tables.return_value = True
        mock_has_compatible_schema.return_value = True

    
        self.call_on_updated_db.rows_added = 1
        self.call_on_updated_db.rows_deleted = 0
        
        with self.assertLogs(logger=self.logger_name, level="INFO"):

            self.call_on_updated_db.run_checks()

            mock_db_version_info.assert_called_once()
            self.assertTrue(mock_db_version_info)
            mock_has_expected_tables.assert_called_once()
            self.assertTrue(mock_has_expected_tables)
            mock_has_compatible_schema.assert_called_once()
            self.assertTrue(mock_has_compatible_schema)
            mock_compare_against_previous_db.assert_called_once()
            mock_log_incoming_db_version.assert_called_once()

            

