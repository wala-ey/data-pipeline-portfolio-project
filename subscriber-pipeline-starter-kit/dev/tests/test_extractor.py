from pathlib import Path
import unittest
from pipeline.extractor import Extract
import pandas
from tempfile import TemporaryDirectory
from pandas.testing import assert_frame_equal
from unittest.mock import patch


class TestExtract(unittest.TestCase):
    "Test the extraction works"

    def setUp(self):
        tmp_dir = TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)

        self.dummy_db = str(Path(tmp_dir.name) / "database.db")
        self.starters_df = pandas.DataFrame({
                "food_code": [1,2,3],
                "name": ["Soup", "Salad", "Garlic Bread"],
                "price": ["£14", "£5", "£5"],
                "calories": [200, 150, 400]
            })
        self.tables_df =  pandas.DataFrame({
                "table_id": [1,2,3],
                "description": ["by the window", "main area", "balcony"],
                "seats": [4, 6, 2],
                "price": [None, None, "£10"],
                "booking": [False, False, True]
            })
        self.staff_df =  pandas.DataFrame({
                "staff_id": [1,2,3],
                "name": ["John Doe", "Mary-Sue Smith", "Hengry IV"],
                "email": ["john@example.com", "sue@example.com", None],
                "wages(£/hr)": [20.55, 50, None]
            })
       
        self.extractor = Extract(self.dummy_db)

    @patch("pipeline.extractor.query_db")
    @patch("pipeline.extractor.get_table_names")
    def test_run_extraction_success(self, mock_get_table_names, mock_query_db):
        def _fake_query_db(source_db: str, query: str) -> pandas.DataFrame:
            """Helper function to mock query_db"""
            source_db == self.dummy_db
            if "Starters" in query:
                return self.starters_df
            elif "Tables" in query:
                return self.tables_df
            elif "Staff" in query:
                return self.staff_df
            else:
                raise ValueError(f"Unexpected query {query}")

        tables = ["Starters", "Tables", "Staff"]
        mock_get_table_names.return_value = tables
        mock_query_db.side_effect = _fake_query_db

        expected_raw_tables = {
            "Starters": self.starters_df,
            "Tables": self.tables_df,
            "Staff": self.staff_df
            }

        self.extractor.run_extraction()
        actual_raw_tables = self.extractor.raw_tables

        self.assertListEqual(list(actual_raw_tables.keys()), tables)
        self.assertEqual(mock_query_db.call_count, len(tables))
        for table_name in tables:
            assert_frame_equal(actual_raw_tables[table_name], expected_raw_tables[table_name])

        mock_get_table_names.assert_called_once_with(self.dummy_db)
    
    