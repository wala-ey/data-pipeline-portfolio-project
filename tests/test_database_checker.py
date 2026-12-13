import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from pathlib import Path
from src.pipeline.database_checker import IncomingDatabaseCheck
import json
from src.pipeline.db_utilities import SQLite3DatabaseConnection
from pandas import DataFrame
import datetime as dt 

class TestIncomingDatabaseCheck(unittest.TestCase):

    def setUp(self):
        self.tmp_ctx = TemporaryDirectory()
        self.addCleanup(self.tmp_ctx.cleanup)

        tmp_path = Path(self.tmp_ctx.name)
        self.origional_db = str(tmp_path / "origional_db.db")
        self.source_db_w_update = str(tmp_path / "source_db_w_update.db")
        self.source_db_invalid_tables = str(tmp_path / "source_db_invalid_tables.db")
        self.source_db_invalid_schema = str(tmp_path / "source_db_invalid_schema.db")
        self.db_version_logs = tmp_path / "db_version_logs.json"
        self.db_version_logs.touch()
        origional_db_data = {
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
            'current_career_path_id': ['1', '2', 'hss'],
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
            'current_career_path_id': ['1', '2', 'hss', '100'],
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
            'current_career_path_id': ['1', '2', 'hss', '100'],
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
            'current_career_path_id': ['1', '2', 'hss', '100'],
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
            (self.origional_db, origional_db_data), 
            (self.source_db_w_update, source_db_w_update_data), 
            (self.source_db_invalid_tables, source_db_invalid_tables_data),
            (self.source_db_invalid_schema, source_db_invalid_schema_data)]:
            with SQLite3DatabaseConnection(database) as connection:
                for table_name, df in data.items():
                    df.to_sql(table_name, connection, if_exists='replace', index=False)

        self.call_on_origional_db = IncomingDatabaseCheck(source_db=self.origional_db, db_version_log_path=self.db_version_logs)
        self.call_on_updated_db = IncomingDatabaseCheck(source_db=self.source_db_w_update, db_version_log_path=self.db_version_logs)
        self.call_on_invalid_tables_db = IncomingDatabaseCheck(source_db=self.source_db_invalid_tables, db_version_log_path=self.db_version_logs)
        self.call_on_invalid_schema_db = IncomingDatabaseCheck(source_db=self.source_db_invalid_schema, db_version_log_path=self.db_version_logs)
############################################################TEST: db_version_info()#############################################################
    def test_db_version_info_success(self):
        #Test case - first run(the logs are empty)
        outcome_first_run = self.call_on_origional_db.db_version_info()
        self.assertEqual(outcome_first_run, "first_run")

        #Test case - second run (there is only one log):

        expected_origional_db_verison_info = {"version": 0, "captured at": "2026-12-03T17:00:00Z", "source_db_path": self.origional_db, "rows_added": 3, "rows_deleted": 0}
        with open(Path(self.db_version_logs), 'w') as log_file:
            log_file.write(json.dumps(expected_origional_db_verison_info) + "\n")
        actual_origional_db_info_2nd_run = self.call_on_updated_db.db_version_info().origional_db_version_info
        self.assertEqual(expected_origional_db_verison_info, actual_origional_db_info_2nd_run)
        actual_previous_db_info_2nd_run = self.call_on_updated_db.db_version_info().previous_db_version_info
        self.assertEqual(actual_origional_db_info_2nd_run, actual_previous_db_info_2nd_run)

        #Test case - nth run (there are two or more logs):

        expected_previous_db_verison_info = {"version": 1, "captured at": "2026-12-03T17:00:00Z", "source_db_path": self.source_db_w_update, "rows_added": 1, "rows_deleted": 0}
        with open(Path(self.db_version_logs), 'a') as log_file:
            log_file.write(json.dumps(expected_previous_db_verison_info) + "\n")
        actual_origional_db_info_nth_run = self.call_on_origional_db.db_version_info().origional_db_version_info
        actual_previous_db_info_nth_run = self.call_on_origional_db.db_version_info().previous_db_version_info
        self.assertEqual(expected_origional_db_verison_info, actual_origional_db_info_nth_run)
        self.assertEqual(expected_previous_db_verison_info, actual_previous_db_info_nth_run)

       
    def test_db_version_info_exception_handling(self):

        corrupt_log = {"version": 1, "captured at": "2026-12-03T17:00:00Z", "path": self.source_db_w_update, "rows_added": 1, "rows_deleted": 0}
        with open(self.db_version_logs, 'w') as log_file:
            log_file.write(json.dumps(corrupt_log) + "\n")
        with self.assertRaises(Exception):
            self.call_on_origional.db_version_info()

    def test_db_version_info_logs_error_message(self):
        pass

############################################################TEST: has_expected_table()#############################################################

    def test_has_expected_tables_success(self):
        
        #Test case: no_updates
        self.call_on_origional_db.origional_db = self.origional_db
        outcome_no_update = self.call_on_origional_db.has_expected_tables() 
        self.assertTrue(outcome_no_update)

        #Test case: updates
        self.call_on_updated_db.origional_db = self.origional_db
        outcome_w_update = self.call_on_updated_db.has_expected_tables()
        self.assertTrue(outcome_w_update)

        #Test case:invalid database
        self.call_on_invalid_tables_db.origional_db = self.origional_db
        outcome_w_invalid_db = self.call_on_invalid_tables_db.has_expected_tables()
        self.assertFalse(outcome_w_invalid_db)

    def test_has_expected_tables_exception_handling(self):
        with self.assertRaises(Exception):
            self.call_on_origional_db.has_expected_tables()

    def test_has_expected_tables_logs_error_message(self):
        pass
############################################################TEST: has_compatible_schema()#############################################################

    def test_has_compatible_schema_succes(self):
        #Test case - has compatilbe schema:
        self.call_on_origional_db.origional_db = self.origional_db
        outcome_w_compatible_schema = self.call_on_origional_db.has_compatible_schema()
        self.assertTrue(outcome_w_compatible_schema)

        #Test case - incompatible schema:
        self.call_on_invalid_tables_db.origional_db = self.origional_db
        outcome_w_incompatible_schema = self.call_on_invalid_tables_db.has_compatible_schema()
        self.assertFalse(outcome_w_incompatible_schema)

    def test_has_compatible_schema_exception_handling(self):
        with self.assertRaises(Exception):
            self.call_on_invalid_schema_db.has_compatible_schema()

    def test_has_compatible_schema_logs_error_message(self):
        pass

############################################################TEST: compare_against_previous_db()#############################################################

    def test_compare_against_previous_db_none_success(self):
        #Test case - no updates:
        self.call_on_origional_db.previous_db = self.origional_db
        outcome_w_no_updates = self.call_on_origional_db.compare_against_previous_db()
        self.assertEqual(outcome_w_no_updates.rows_added, 0)
        self.assertEqual(outcome_w_no_updates.rows_deleted, 0)

        #Test case - updates:
        self.call_on_updated_db.previous_db = self.origional_db
        outcome_w_updates = self.call_on_updated_db.compare_against_previous_db()
        self.assertEqual(outcome_w_updates.rows_added, 1)
        self.assertEqual(outcome_w_updates.rows_deleted, 0)

    def test_compare_against_previous_db_exception_handling(self):
        pass

    def test_compare_against_previous_db_logs_error_message(self):
        pass
############################################################TEST: log_current_version()#############################################################
    @patch("src.pipeline.database_checker.dt.datetime", wraps=dt.datetime)
    def test_log_current_version_success(self, mock_datetime):
        fixed_dt_now = dt.datetime(2026, 12, 9, 19, 50, tzinfo=dt.timezone.utc)
        mock_datetime.now.return_value = fixed_dt_now
        with open(self.db_version_logs, 'w') as f:
            f.write(json.dumps({"version": 0, "captured at": "2026-12-03T17:00:00Z", "source_db_path": self.origional_db, "rows_added": 3, "rows_deleted": 0})+"\n")
        self.call_on_updated_db.previous_db_version_info = {"version": 0}
        self.call_on_updated_db.rows_added = 1
        self.call_on_updated_db.rows_deleted = 0
        self.call_on_updated_db.log_current_version() 

        expected_db_version_log = {"version": 1, "captured at": fixed_dt_now.isoformat(), "source_db_path": self.source_db_w_update, "rows_added": 1, "rows_deleted": 0}
        with open(self.db_version_logs, "r") as f:
            db_version_logs = [line.strip() for line in f if line.strip() ]
            outcome_db_version_log = json.loads(db_version_logs[-1])

        self.assertEqual(expected_db_version_log, outcome_db_version_log)

    def test_log_current_version_exception_handling(self):
        pass

    def test_log_current_version_logs_error_message(self):
        pass
############################################################TEST: run_checks()#############################################################
    @patch.object(IncomingDatabaseCheck, "has_expected_tables")
    @patch.object(IncomingDatabaseCheck, "has_compatible_schema")
    @patch.object(IncomingDatabaseCheck, "compare_against_previous_db")
    @patch.object(IncomingDatabaseCheck,"query_db")
    @patch.object(IncomingDatabaseCheck, "log_current_version")
    @patch.object(IncomingDatabaseCheck,"db_version_info")
    def test_run_checks_first_run_success(
        self,
        mock_db_version_info,
        mock_log_current_version,
        mock_query_db,
        mock_compare_against_previous_db,
        mock_has_compatible_schema, 
        mock_has_expected_tables
    ):
        mock_db_version_info.return_value = "first_run"
        mock_query_db.return_value = DataFrame({"rows_added": 3, "rows_deleted": 0})
        self.call_on_origional_db.run_checks()
        self.assertEqual(self.call_on_origional_db.previous_db_version_info, {"version": -1})
        self.assertEqual(self.call_on_origional_db.rows_added, 3)
        self.assertEqual(self.call_on_origional_db.rows_deleted, 0)

        mock_db_version_info.assert_called_once()
        mock_query_db.assert_called_once()
        mock_log_current_version.assert_called_once()
        mock_compare_against_previous_db.assert_not_called()
        mock_has_compatible_schema.assert_not_called()
        mock_has_expected_tables.assert_not_called()
        

    @patch.object(IncomingDatabaseCheck, "has_expected_tables")
    @patch.object(IncomingDatabaseCheck, "has_compatible_schema")
    @patch.object(IncomingDatabaseCheck, "compare_against_previous_db")
    @patch.object(IncomingDatabaseCheck, "log_current_version")
    @patch.object(IncomingDatabaseCheck,"db_version_info")
    def test_run_checks_has_expected_tables_is_not_true_success(
        self,
        mock_db_version_info,
        mock_log_current_version,
        mock_compare_against_previous_db,
        mock_has_compatible_schema, 
        mock_has_expected_tables
    ):
        self.call_on_invalid_tables_db.run_checks()
        mock_db_version_info.assert_called_once()
        self.assertTrue(mock_db_version_info)

        mock_log_current_version.asset_not_called()
        mock_compare_against_previous_db.assert_not_called()
        mock_has_compatible_schema.assert_not_called()
        mock_has_expected_tables.assert_not_called()

        self.assertLogs()

    @patch.object(IncomingDatabaseCheck, "has_expected_tables")
    @patch.object(IncomingDatabaseCheck, "has_compatible_schema")
    @patch.object(IncomingDatabaseCheck, "compare_against_previous_db")
    @patch.object(IncomingDatabaseCheck, "log_current_version")
    @patch.object(IncomingDatabaseCheck,"db_version_info")
    def test_run_checks_has_compatible_schema_is_not_true_success(
        self,
        mock_db_version_info,
        mock_log_current_version,
        mock_compare_against_previous_db,
        mock_has_compatible_schema, 
        mock_has_expected_tables
    ):
        self.call_on_invalid_schema_db.has_compatible_schema()
        mock_db_version_info.assert_called_once()
        self.assertTrue(mock_db_version_info)
        mock_has_expected_tables.assert_called_once()
        self.assertTrue(mock_has_expected_tables)

        mock_log_current_version.assert_not_called()
        mock_compare_against_previous_db.assert_not_called()
        mock_has_compatible_schema.assert_not_called()

        self.assertLogs()

    @patch.object(IncomingDatabaseCheck, "has_expected_tables")
    @patch.object(IncomingDatabaseCheck, "has_compatible_schema")
    @patch.object(IncomingDatabaseCheck, "compare_against_previous_db")
    @patch.object(IncomingDatabaseCheck, "log_current_version")
    @patch.object(IncomingDatabaseCheck,"db_version_info")
    def test_run_checks_has_compatible_schema_is_true_success(
        self,
        mock_db_version_info,
        mock_log_current_version,
        mock_compare_against_previous_db,
        mock_has_compatible_schema, 
        mock_has_expected_tables
    ):
        mock_db_version_info.assert_called_once()
        self.assertTrue(mock_db_version_info)
        mock_has_expected_tables.assert_called_once()
        self.assertTrue(mock_has_expected_tables)
        mock_has_compatible_schema.assert_called_once()
        self.assertTrue(mock_has_compatible_schema)
        mock_compare_against_previous_db.assert_called_once()

        mock_log_current_version.assert_not_called()

        self.assertLogs()

    @patch.object(IncomingDatabaseCheck, "has_expected_tables")
    @patch.object(IncomingDatabaseCheck, "has_compatible_schema")
    @patch.object(IncomingDatabaseCheck, "compare_against_previous_db")
    @patch.object(IncomingDatabaseCheck, "log_current_version")
    @patch.object(IncomingDatabaseCheck,"db_version_info")
    def test_run_checks_has_updates_success(
        self,
        mock_db_version_info,
        mock_log_current_version,
        mock_compare_against_previous_db,
        mock_has_compatible_schema, 
        mock_has_expected_tables
    ):
        
        mock_db_version_info.assert_called_once()
        self.assertTrue(mock_db_version_info)
        mock_has_expected_tables.assert_called_once()
        self.assertTrue(mock_has_expected_tables)
        mock_has_compatible_schema.assert_called_once()
        self.assertTrue(mock_has_compatible_schema)
        mock_compare_against_previous_db.assert_called_once()
        mock_log_current_version.assert_called_once()
        self.assertTrue()

        self.assertLogs()
    