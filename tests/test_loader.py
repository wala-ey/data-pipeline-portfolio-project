import unittest
from tempfile import TemporaryFile
from datetime import datetime
from pandas import DataFrame, csv
from src.pipeline.loader import Load

class TestLoad(unittest.TestCase):
    def setUp(self):
        self.staged_tables = {
            'cademycode_students': DataFrame({
                'uuid': [1,2,3],
                'first_name': ['John Doe', 'Mary-Sue', 'Jake'],
                'last_name': ['Doe', 'Smith', 'the Snake'],
                'dob': [datetime(year=1999, month=1, day=1), datetime(year=2000, month=12, day=30), None],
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
                'avg_salary': ['65000', '70000', '60000']
                })
        }
        self.target_db = TemporaryFile()
        self.csv_file_path = TemporaryFile()

        self.loader = Load(self.staged_tables, self.target_db, self.csv_file_path)

    def tearDown(self):
        del self 

    def test_load_to_target_db_success(self):
        
        pass
    
    def test_load_to_target_db_error_handling(self):
        pass

    def test_load_to_target_db_logs_error_message(self):
        pass

    def test_create_analytics_view_success(self):
        #read the actual outcome of calling th efunction and test it against the expected outcome
        pass

    def test_create_analytics_view_error_handling(self):
        pass

    def test_create_analytics_view_logs_error_message(self):
        pass

    def test_load_to_csv_file_db_success(self):
        self.loader.load_to_csv_file_path()
        expected = TemporaryFile()
        expected.write(
            """uuid,first_name,last_name,dob,sex,job_id,num_course_taken,current_career_path_id,time_spent_mins,mailing_address,email,career_path_name,hours_to_complete,job_category,avg_salary
1,John Doe,Doe,1999-01-01,Male,1.0,1.0,1.0,8418.0,"123 Main Street, Anywhere, Somewhere, 4567",john.doe@example.com,data scientist,20,software engineer,65000
2,Mary-Sue,Smith,2000-12-30,Female,2.0,2.0,2.0,15600.0,"456 Elm Street, Springfield, IL, 62701",sue@example.com,ux/ui designer,25,financial services,70000
3,Jake,the Snake,,Snake,,,,,,,,,,"""
        )
        self,
        pass

    def test_load_to_csv_file_error_handling(self):
        pass

    def test_load_to_csv_file_logs_error_message(self):
        pass

    def test_run_load_success(self):
        #read the actual outcome of calling th efunction and test it against the expected outcome
        pass

    def test_run_load_error_handling(self):
        pass

    def test_run_load_error_message(self):
        pass