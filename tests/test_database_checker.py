from tempfile import NamedTemporaryFile
import unittest
from database_checker import IncomingDatabaseCheck

class TestIncomingDatabaseCheck(unittest.TestCase):
    
    def test_version_num(self):
        def setUp(self):
            dummy_db_version_log = TemporaryFile()
            dummy_db_version_log.write({"version": 0, "captured at": "2026-12-03T17:00:00Z", "source_db_path": "data/raw/cademycode.db", "rows_added": "N/A", "rows_deleted": "N/A"})
            dummy_db = 
            self.database_checker = IncomingDatabaseCheck(source_db=dummy_db,db_version_log_path=dummy_db_version_log)

        def test_has_expected_tables_success(self):
            pass

        def test_has_expected_tabeles_error_handling(self):
            pass

        def test_has_compatible_schema_succes(self):
            pass

        def test_has_compatible_schema_error_handling(self):
            pass

        def test_compare_against_previous_db_success(self):
            pass

        def test_compare_against_previous_db_error_handling(self):
            pass

        def test_log_current_version_success(self):
            pass

        def test_log_current_version_error_handling(self):
            pass

        def test_run_check_success(self):
            pass

        def test_run_check_error_handling(self):
            pass
