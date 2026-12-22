import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from datetime import datetime, date
from pandas import DataFrame
from pandas.testing import assert_frame_equal
from pipeline.loader import Load
from pathlib import Path
import sqlite3
from pipeline.db_utilities import query_db, SQLite3DatabaseConnection, get_table_names
class TestLoad(unittest.TestCase):
    def setUp(self):
        self.logger_name = Load.__module__
        self.staged_tables = {
            'cademycode_students': DataFrame({
                'uuid': [1,2,3],
                'first_name': ['John Doe', 'Mary-Sue', 'Jake'],
                'last_name': ['Doe', 'Smith', 'the Snake'],
                'dob': ["1999-01-01", "2000-12-01 ", None],
                'sex': ['Male', 'Female', 'Snake'],
                'mailing_address': ["123 Main Street, Anywhere, Somewhere, 4567", "456 Elm Street, Springfield, IL, 62701", None],
                'email': ["john.doe@example.com", "sue@example.com", None],
                'job_id': [1, 2, None],
                'num_course_taken': [1, 2, None],
                'current_career_path_id': [1, 2, None],
                'time_spent_mins': [8418, 15600, None]
            }),
            'cademycode_courses': DataFrame({
                'career_path_id': ['1', '2' ,'3'],
                'career_path_name': ['data scientist', 'ux/ui designer', 'iOS developer'],
                'hours_to_complete': ['20', '25', '30']
                }),
            'cademycode_student_jobs': DataFrame({
                'job_id': ['1', '2' ,'3'], 
                'job_category': ['software engineer', 'financial services', 'creative'],
                'avg_salary': ['651000', '70000', '60000']
                })
        }

        tmp_dir = TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)

        self.target_db = str(Path(tmp_dir.name) / "target_db.db")
        self.target_csv = str(Path(tmp_dir.name) / "target_csv.csv")
         
        self.loader = Load(self.staged_tables, self.target_db, self.target_csv)
####################################TEST load_to_target_db####################################
    def test_load_to_target_db_success(self):
        self.loader.load_to_target_db() #call the function
        actual_table_names = get_table_names(self.target_db) #list of the names of the tables that were loaded to the target_db via the funciton
        expected_table_names = [key for key in self.staged_tables.keys()]#list of excpected table names 
        self.assertListEqual(actual_table_names,expected_table_names)#check expected and actual values r the same 
        #check the contents of the databases were loaded successfully#:
        for table in expected_table_names:
            setattr(self, table, query_db(self.target_db, f"SELECT * FROM {table}"))
            
            assert_frame_equal(self.staged_tables[table], getattr(self, table), check_dtype=True)

    def test_load_to_target_db_attribute_error_logs_critical_and_raises(self): 
        self.loader.staged_tables = None      #if somethign goes wrong check that it was logged and raises an error:
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(AttributeError):
                self.loader.load_to_target_db()

    @patch("pipeline.loader.SQLite3DatabaseConnection")
    def test_load_to_target_db_file_system_error_logs_critical_and_raises(self, mock_db_conn): 
        mock_db_conn.return_value.__enter__.side_effect = OSError
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(OSError):
                self.loader.load_to_target_db()

####################################TEST create_analytics_view####################################

    def test_create_analytics_view_success(self):
        self.loader.create_analytics_view()

        with SQLite3DatabaseConnection(self.target_db) as conn:
            curs = conn.cursor()
            row = curs.execute("""
                SELECT EXISTS (
                    SELECT 1
                    FROM sqlite_master
                    WHERE type = 'view'
                    AND name = 'analytics_joined_cademycode_view'
                ) AS view_exists;
             """).fetchone()
        view_exists = int(row[0])

        self.assertTrue(view_exists)

####################################TEST load_to_csv_file####################################
    @patch("pipeline.loader.query_db")
    def test_load_to_csv_file_success(self, mock_query_db):
        mock_query_db.return_value = DataFrame({
            "uuid": [1, 2, 3],
            "first_name": ["John Doe", "Mary-Sue", "Jake"],
            "last_name": ["Doe", "Smith", "the Snake"],
            "dob": ["1999-01-01", "2000-12-30", None],
            "sex": ["Male", "Female", "Snake"],
            "job_id": [1.0, 2.0, None],
            "num_course_taken": [1.0, 2.0, None],
            "current_career_path_id": [1.0, 2.0, None],
            "time_spent_mins": [8418.0, 15600.0, None],
            "mailing_address": [
                "123 Main Street, Anywhere, Somewhere, 4567",
                "456 Elm Street, Springfield, IL, 62701",
                None,
            ],
            "email": ["john.doe@example.com", "sue@example.com", None],
            "career_path_name": ["data scientist", "ux/ui designer", None],
            "hours_to_complete": [20.0, 25.0, None],
            "job_category": ["software engineer", "financial services", None],
            "avg_salary": [65000.0, 70000.0, None]
        })
        self.loader.load_to_csv_file()
        expected_csv = """uuid,first_name,last_name,dob,sex,job_id,num_course_taken,current_career_path_id,time_spent_mins,mailing_address,email,career_path_name,hours_to_complete,job_category,avg_salary
1,John Doe,Doe,1999-01-01,Male,1.0,1.0,1.0,8418.0,"123 Main Street, Anywhere, Somewhere, 4567",john.doe@example.com,data scientist,20.0,software engineer,65000.0
2,Mary-Sue,Smith,2000-12-30,Female,2.0,2.0,2.0,15600.0,"456 Elm Street, Springfield, IL, 62701",sue@example.com,ux/ui designer,25.0,financial services,70000.0
3,Jake,the Snake,,Snake,,,,,,,,,,\n"""
        with open(self.target_csv, "r") as loaded_csv:
            actual_csv = loaded_csv.read()

        self.assertEqual(expected_csv, actual_csv)

    @patch("pipeline.loader.query_db")        
    def test_load_to_csv_file_type_error_log_critical_raises(self, mock_query_db):
        mock_query_db.return_value = DataFrame({})
        self.loader.csv_file_path = b"1"
        with self.assertLogs(logger=self.logger_name, level='CRITICAL'):
            with self.assertRaises(TypeError):
                self.loader.load_to_csv_file()
        
    @patch("pipeline.loader.query_db")        
    def test_load_to_csv_file_db_error_log_critical_raises(self, mock_query_db):
        mock_query_db.side_effect =  OSError
        with self.assertLogs(logger=self.logger_name, level='CRITICAL'):
            with self.assertRaises(OSError):
                self.loader.load_to_csv_file()

    @patch("pipeline.loader.query_db")        
    def test_load_to_csv_file_slqite3_error_log_critical_raises(self, mock_query_db):
        mock_query_db.side_effect =  sqlite3.DatabaseError
        with self.assertLogs(logger=self.logger_name, level='CRITICAL'):
            with self.assertRaises(sqlite3.DatabaseError):
                self.loader.load_to_csv_file()
####################################TEST run_load####################################
    @patch("pipeline.loader.Load.load_to_csv_file")
    @patch("pipeline.loader.Load.create_analytics_view")
    @patch("pipeline.loader.Load.load_to_target_db")
    def test_run_load_success(self, mock_load_to_target_db, mock_create_analytics_view, mock_load_to_csv_file):
        with self.assertLogs(logger=self.logger_name, level='INFO') as cm:
            self.loader.run_load()
            self.assertEqual(cm.output, ['INFO:pipeline.loader:Loading Data to target...', 'INFO:pipeline.loader:Load complete'])
        mock_load_to_target_db.assert_called_once()
        mock_create_analytics_view.assert_called_once()
        mock_load_to_csv_file.assert_called_once()

