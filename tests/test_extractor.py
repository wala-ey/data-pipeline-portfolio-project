from pathlib import Path
import unittest
from src.pipeline.extractor import Extract
from pandas import DataFrame, Series
from pandas.testing import assert_frame_equal
from unittest.mock import Mock, patch, MagicMock
# mock _query_source_db so as not to actually connect to a db
# side_effect tests the error handling
# for dunder methods use MagicMock (e.g. context manager)
class TestExtract(unittest.TestCase):
    "Test the extraction works"

    def setUp(self):
        self.extractor = Extract("dud_path.db")

    def tearDown(self):
        del self.extractor

###################################TEST RAW TABLES RETURNED [return_raw_tables]###################################
    @patch("pipeline.extractor.query_db")
    def test_return_raw_tables_success(self, mock_query_db):
        mock_query_db.return_value = DataFrame({'col_x': [1, 2, 3]})
        self.extractor.table_names = ['table_x']
        self.extractor.return_raw_tables()
        actual = self.extractor.raw_tables
        expected = {'table_x': DataFrame({'col_x': [1, 2, 3]})}

        self.assertEqual(actual.keys(), expected.keys())

        assert_frame_equal(actual['table_x'], expected['table_x'])

    @patch("pipeline.extractor.query_db")
    def test_return_raw_tables_exception_handling(self, mock_query_db):
        mock_query_db.side_effect = Exception
        self.extractor.table_names = ['table_x']
        with self.assertRaises(Exception):
            self.extractor.return_raw_tables()

    @patch("pipeline.extractor.query_db")
    def test_return_raw_tables_logs_error_message(self, mock_query_db):
        pass
