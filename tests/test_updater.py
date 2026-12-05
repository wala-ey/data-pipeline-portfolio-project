from tempfile import NamedTemporaryFile
import unittest
from db_changelogger import Update

class TestUpdate(unittest.TestCase):
    
    def test_version_num(self):
    
        dummy_version_logs = NamedTemporaryFile
        dummy_version_logs.name("logs/db_version.log")
        dummy_version_logs.write("version 1 \n version 2 \n version 3")

