import unittest
from pipeline.db_utilities import SQLite3DatabaseConnection

class TestSQLite3DatabaseConnection(unittest.TestCase):
    def __init__(self):
        self.contextmanager = SQLite3DatabaseConnection
        pass
            