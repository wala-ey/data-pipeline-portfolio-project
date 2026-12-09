import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from pathlib import Path
from src.pipeline.database_checker import IncomingDatabaseCheck
import json
from src.pipeline.db_utilities import SQLite3DatabaseConnection
from pandas import DataFrame

class TestIncomingDatabaseCheck(unittest.TestCase):

    def setUp(self):
        self.tmp_ctx = TemporaryDirectory()
        self.addCleanup(self.tmp_ctx.cleanup)

        tmp_path = Path(self.tmp_ctx.name)
        self.origional_db = str(tmp_path / "origional_db.db")
        self.source_db_w_update = str(tmp_path / "source_db_w_update.db")
        self.source_db_invalid = str(tmp_path / "source_db_invalid.db")
        self.db_version_logs = tmp_path / "db_version_logs.json"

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
        source_db_data_invalid = {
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

        for database, data in [(self.origional_db, origional_db_data), (self.source_db_w_update, source_db_w_update_data), (self.source_db_invalid,source_db_data_invalid)]:
            with SQLite3DatabaseConnection(database) as connection:
                for table_name, df in data.items():
                    df.to_sql(table_name, connection, if_exists='replace', index=False)

        self.call_on_origional_db = IncomingDatabaseCheck(source_db=self.origional_db, db_version_log_path=self.db_version_logs)
        self.call_on_updated_db = IncomingDatabaseCheck(source_db=self.source_db_w_update, db_version_log_path=self.db_version_logs)
        self.call_on_invalid_db = IncomingDatabaseCheck(source_db=self.source_db_invalid, db_version_log_path=self.db_version_logs)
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
        self.assertIsNone(outcome_no_update)

        #Test case: updates
        self.call_on_updated_db.origional_db = self.origional_db
        outcome_w_update = self.call_on_updated_db.has_expected_tables()
        self.assertTrue(outcome_w_update)

        #Test case:invalid database
        self.call_on_invalid_db.origional_db = self.origional_db
        outcome_w_invalid_db = self.call_on_invalid_db.has_expected_tables()
        self.assertFalse(outcome_w_invalid_db)

    def test_has_expected_tables_exception_handling(self):
        pass

    def test_has_expected_tables_logs_error_message(self):
        pass
############################################################TEST: has_compatible_schema()#############################################################

    def test_has_compatible_schema_succes(self):
        pass

    def test_has_compatible_schema_exception_handling(self):
        pass

    def test_has_compatible_schema_logs_error_message(self):
        pass

############################################################TEST: compare_against_previous_db()#############################################################

    def test_compare_against_previous_db_none_success(self):
        pass

    def test_compare_against_previous_db_true_success(self):
        pass

    def test_compare_against_previous_db_false_success(self):
        pass

    def test_compare_against_previous_db_exception_handling(self):
        pass

    def test_compare_against_previous_db_logs_error_message(self):
        pass
############################################################TEST: log_current_version()#############################################################

    def test_log_current_version_success(self):
        pass

    def test_log_current_version_exception_handling(self):
        pass

    def test_log_current_version_logs_error_message(self):
        pass
############################################################TEST: run_checks()#############################################################

    def test_run_checks_success(self):
        pass

    def test_run_checks_exception_handling(self):
        pass


    def test_run_checks_exception_handling(self):
        pass


