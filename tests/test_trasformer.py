import unittest 
from pipeline.transformer import Transform
from datetime import datetime, date
import pandas
from pandas.testing import assert_series_equal, assert_frame_equal
from unittest.mock import MagicMock, patch


class TestTransform(unittest.TestCase):

    def setUp(self):
        self.logger_name = "pipeline.transformer"
        self.raw_tables = {
                'cademycode_students': pandas.DataFrame({
                'uuid': [1,1,2,3],
                'name': ['John Doe', 'John Doe', 'Mary-Sue Smith', 'Jake the Snake'],
                'dob': ['1999-01-01', '1999-01-01', '2000-12-30', 'i_wasn\'t_born_yesterday'],
                'sex': ['Male', 'Male', 'Female', 'Snake'],
                'contact_info': [
                    '{"mailing_address":"123 Main Street, Anywhere, Somewhere, 4567","email":"john.doe@example.com"}',
                    '{"mailing_address":"123 Main Street, Anywhere, Somewhere, 4567","email":"john.doe@example.com"}',
                    '{"mailing_address":"456 Elm Street, Springfield, IL, 62701","email":"sue@example.com"}',
                    'The Amazon'
                    ],
                'job_id': ['1','1','5','hss'],
                'num_course_taken': ['1','1','2', 'hss'],
                'current_career_path_id': ['1','1', '5', 'hss'],
                'time_spent_hrs': ['140.3', '140.3', '260', 'asleep'],
            }),
            'cademycode_courses': pandas.DataFrame({
                'career_path_id': ['1', '2' ,'3'],
                'career_path_name': ['data scientist', 'ux/ui designer', 'iOS developer'],
                'hours_to_complete': ['20', '25', '30']
                }),
            'cademycode_student_jobs': pandas.DataFrame({
                'job_id': ['1', '2' ,'3'], 
                'job_category': ['software engineer', 'financial services', 'creative'],
                'avg_salary': ['65000', '70000', '60000']
                })
        }
        self.transformer = Transform(self.raw_tables)
        self.transformer.cademycode_students = self.raw_tables['cademycode_students']


                                                                                            ########################################################TEST TABLE ISOLATION########################################################
    def test_isolate_tables_success(self):
        del self.transformer.cademycode_students
        expected = list(self.raw_tables.keys())
        actual = self.transformer.isolate_tables()
        self.assertIs(actual, self.transformer)
        
        for table in expected:
            self.assertTrue(hasattr(actual, table))

    def test_isolate_tables_none_logs_critical_and_raises_attribute_error(self):
        self.transformer.raw_tables = None
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(AttributeError):
                self.transformer.isolate_tables()


    def test_isolate_tables_non_string_key_logs_critical_and_raises_type_error(self):
        self.transformer.raw_tables = {1: pandas.DataFrame()}
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(TypeError):
                self.transformer.isolate_tables()
########################################################################################################################################
#                                            TEST DATA TRANSFORMATION
########################################################################################################################################
############################TEST [drop_null_and_duplicates]############################

    def test_drop_null_and_duplicates(self):
        expected ={
            'cademycode_students': pandas.DataFrame({
                'uuid': [1,2,3],
                'name': ['John Doe', 'Mary-Sue Smith', 'Jake the Snake'],
                'dob': ['1999-01-01', '2000-12-30', 'i_wasn\'t_born_yesterday'],
                'sex': ['Male', 'Female', 'Snake'],
                'contact_info': [
                    '{"mailing_address":"123 Main Street, Anywhere, Somewhere, 4567","email":"john.doe@example.com"}',
                    '{"mailing_address":"456 Elm Street, Springfield, IL, 62701","email":"sue@example.com"}',
                    'The Amazon'
                    ],
                'job_id': ['1','5','hss'],
                'num_course_taken': ['1', '2', 'hss'],
                'current_career_path_id': ['1', '5', 'hss'],
                'time_spent_hrs': ['140.3', '260', 'asleep'],
            }),
            'cademycode_courses': pandas.DataFrame({
                'career_path_id': ['1', '2' ,'3'],
                'career_path_name': ['data scientist', 'ux/ui designer', 'iOS developer'],
                'hours_to_complete': ['20', '25', '30']
                }),
            'cademycode_student_jobs': pandas.DataFrame({
                'job_id': ['1', '2' ,'3'], 
                'job_category': ['software engineer', 'financial services', 'creative'],
                'avg_salary': ['65000', '70000', '60000']
                })
        }

        self.transformer.drop_null_and_duplicates()

        actual = self.transformer.raw_tables
        for table in expected:
            assert_frame_equal(actual[table], expected[table])

############################TEST [calculate_time_spent]############################
    def test_calculate_time_spent_success(self):
        actual = self.transformer.cademycode_students
        expected = pandas.Series([8418, 8418, 15600, None], dtype='Int64', name="time_spent_mins")
        self.transformer.calculate_time_spent()
        assert_series_equal(actual["time_spent_mins"], expected)
     
    def test_calculate_time_spent_missing_DataFrame_handling_logs_critical_raises(self):
        self.transformer.cademycode_students = None
        with self.assertLogs(logger=self.logger_name, level="WARNING"):
            with self.assertRaises(TypeError):
                self.transformer.calculate_time_spent()

    def test_calculate_time_spent_missing_column_handling_logs_level_raises(self):
        del self.transformer.cademycode_students['time_spent_hrs']
        with self.assertLogs(logger=self.logger_name, level="WARNING"):
            with self.assertRaises(KeyError):
                self.transformer.calculate_time_spent()
        
############################TEST [parse_dob]############################
    def test_parse_dob_success(self):
        actual = self.transformer.cademycode_students  
        self.transformer.parse_dob()
        expected_dob =  pandas.Series([date(year=1999, month=1, day=1), date(year=1999, month=1, day=1), date(year=2000, month=12, day=30), pandas.NaT], name='dob')
        assert_series_equal(actual["dob"], expected_dob)

    def test_parse_dob_missing_column_logs_error_raise(self):
        del self.transformer.cademycode_students['dob']
        with self.assertLogs(logger=self.logger_name, level="ERROR"):
            with self.assertRaises(KeyError):
               self.transformer.parse_dob()

    def test_parse_dob_logs_critical_raise(self):
        self.transformer.cademycode_students = None
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(TypeError):
                self.transformer.parse_dob()
############################TEST [parse_numeric_feilds]############################

    def test_parse_numeric_feilds_success(self):
        actual = self.transformer.cademycode_students  
        self.transformer.parse_numeric_feilds()
        expected_num_course_taken = pandas.Series([1, 1, 2, None], dtype='Int64', name='num_course_taken')

        assert_series_equal(actual["num_course_taken"], expected_num_course_taken)


    def test_parse_numeric_feilds_error_handling(self):
        del self.transformer.cademycode_students["num_course_taken"]
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(KeyError):
                self.transformer.parse_numeric_feilds()


############################TEST [parse_contact_info]############################
    def test_parse_contact_info_success(self):
        self.transformer.parse_contact_info()
        actual = self.transformer.cademycode_students
        expected_mailing_address = pandas.Series(["123 Main Street, Anywhere, Somewhere, 4567", "123 Main Street, Anywhere, Somewhere, 4567", "456 Elm Street, Springfield, IL, 62701", None], name='mailing_address')
        assert_series_equal(actual['mailing_address'], expected_mailing_address)

        expected_email = pandas.Series(["john.doe@example.com","john.doe@example.com", "sue@example.com", None], name='email')
        assert_series_equal(actual['email'], expected_email)

    def test_parse_contact_missing_exception_handling_log_error(self):
        del self.transformer.cademycode_students['contact_info']
        with self.assertLogs(logger=self.logger_name, level='WARNING'):
            with self.assertRaises(KeyError):
                    self.transformer.parse_contact_info()
########################################################TEST [validate_fk_values]#####################################################################
    def test_validate_fk_values_success(self):
        self.transformer.cademycode_courses = self.raw_tables['cademycode_courses']
        self.transformer.cademycode_student_jobs = self.raw_tables['cademycode_student_jobs']
        self.transformer.validate_fk_values()

        expected_job_id = pandas.Series(['1','1', pandas.NA, pandas.NA], name="job_id")
        actual_job_id = self.transformer.cademycode_students["job_id"]

        assert_series_equal(expected_job_id, actual_job_id)

        expected_career_id = pandas.Series(['1','1', pandas.NA, pandas.NA], name="current_career_path_id")
        actual_career_id = self.transformer.cademycode_students["current_career_path_id"]

        assert_series_equal(expected_career_id, actual_career_id)
        
########################################################TEST [normalise_name_to_first_and_last]########################################################
    def test_normalise_name_to_first_and_last(self):
        actual = self.transformer.cademycode_students
        self.transformer.normalise_name_to_first_and_last()
        expected_firstname = pandas.Series(["John", "John", "Mary-Sue", "Jake"], name='first_name')
        expected_lastname = pandas.Series(["Doe", "Doe", "Smith", "the Snake"], name='last_name')

        assert_series_equal(actual["first_name"], expected_firstname)
        assert_series_equal(actual["last_name"], expected_lastname)
        self.assertNotIn("name", self.transformer.cademycode_students.columns)

    def test_normalise_name_to_first_and_last_already_exist_log_critical_raise(self):
        self.transformer.cademycode_students['first_name'] = pandas.Series(["John", "John", "Mary-Sue", "Jake"])
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):    
            with self.assertRaises(ValueError):
                self.transformer.normalise_name_to_first_and_last()

    def test_normalise_name_to_first_and_last_type_error_log_critical_raise(self):
        self.transformer.cademycode_students["name"] = b"1"
        with self.assertLogs(logger=self.logger_name, level="CRITICAL"):
            with self.assertRaises(TypeError):
                self.transformer.normalise_name_to_first_and_last()
                
########################################################TEST ORCHESTRATION########################################################
    @patch.object(Transform, 'normalise_name_to_first_and_last')
    @patch.object(Transform, 'return_staged_tables')
    @patch.object(Transform, 'validate_fk_values')
    @patch.object(Transform, 'drop_null_and_duplicates')
    @patch.object(Transform, 'parse_contact_info')
    @patch.object(Transform, 'parse_numeric_feilds')
    @patch.object(Transform, 'parse_dob')
    @patch.object(Transform, 'calculate_time_spent')
    @patch.object(Transform, 'isolate_tables')
    def test_run_transformation_success(
        self,
        mock_isolate_tables,
        mock_calculate_time_spent,
        mock_parse_dob,
        mock_parse_numeric_feilds,
        mock_parse_contact_info,
        mock_drop_null_and_duplicates,
        mock_validate_fk_values,
        mock_normalise_name_to_first_and_last,
        mock_return_staged_tables
    ):
        mocked_methods = [
            ('isolate_tables', mock_isolate_tables),
            ('calculate_time_spent', mock_calculate_time_spent),
            ('parse_dob', mock_parse_dob),
            ('parse_numeric_feilds', mock_parse_numeric_feilds),
            ('parse_contact_info', mock_parse_contact_info),
            ('drop_null_and_duplicates', mock_drop_null_and_duplicates),
            ('validate_fk_values', mock_validate_fk_values),
            ('return_staged_tables', mock_return_staged_tables),
            ('normalise_name_to_first_and_last', mock_normalise_name_to_first_and_last)
        ]

        for mocked_method in mocked_methods:
            mocked_method[1].return_value = MagicMock()
        
        self.transformer.run_transformation()

        for  mocked_method_name, mocked_method in mocked_methods:
            mocked_method.assert_called_once()

    @patch.object(Transform, 'normalise_name_to_first_and_last')
    @patch.object(Transform, 'return_staged_tables')
    @patch.object(Transform, 'validate_fk_values')
    @patch.object(Transform, 'drop_null_and_duplicates')
    @patch.object(Transform, 'parse_contact_info')
    @patch.object(Transform, 'parse_numeric_feilds')
    @patch.object(Transform, 'parse_dob')
    @patch.object(Transform, 'calculate_time_spent')
    @patch.object(Transform, 'isolate_tables')
    def test_run_transformation_error_handling(
        self,
        mock_isolate_tables,
        mock_calculate_time_spent,
        mock_parse_dob,
        mock_parse_numeric_feilds,
        mock_parse_contact_info,
        mock_drop_null_and_duplicates,
        mock_validate_fk_values,
        mock_normalise_name_to_first_and_last,
        mock_return_staged_tables
    ):
        mocked_methods = [
            ('isolate_tables', mock_isolate_tables),
            ('calculate_time_spent', mock_calculate_time_spent),
            ('parse_dob', mock_parse_dob),
            ('parse_numeric_feilds', mock_parse_numeric_feilds),
            ('parse_contact_info', mock_parse_contact_info),
            ('drop_null_and_duplicates', mock_drop_null_and_duplicates),
            ('validate_fk_values', mock_validate_fk_values),
            ('return_staged_tables', mock_return_staged_tables),
            ('normalise_name_to_first_and_last', mock_normalise_name_to_first_and_last)
        ]
        for failing_step_name, failing_mock in mocked_methods:
            with self.subTest(failing_step=failing_step_name):
                for _, m in mocked_methods:
                    m.reset_mock()
                    m.return_value = MagicMock()

                failing_mock.side_effect = Exception

                with self.assertRaises(Exception):
                    self.transformer.run_transformation()

                failing_mock.side_effect = None
