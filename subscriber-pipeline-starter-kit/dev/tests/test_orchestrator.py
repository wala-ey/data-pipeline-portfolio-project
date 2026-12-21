from pipeline.orchestrator import Orchestrate
from unittest.mock import patch, sentinel
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import pandas
import sqlite3
import json

class TestETLPipeline(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = TemporaryDirectory()
        self.addCleanup(self.tmp_dir.cleanup)

        self.source_db = str(Path(self.tmp_dir.name) / "source_db.db")
        self.target_db = str(Path(self.tmp_dir.name) / "target_db.db")
        self.csv_file_path = str(Path(self.tmp_dir.name) / "csv_file_path.csv")
        self.db_version_logs = str(Path(self.tmp_dir.name) / "db_version_logs.json")

        self.orchestrate = Orchestrate(self.source_db, self.target_db, self.csv_file_path, self.db_version_logs)
##########################################################################################################################
    @patch("pipeline.orchestrator.Load")
    @patch("pipeline.orchestrator.Transform")
    @patch("pipeline.orchestrator.Extract")
    @patch("pipeline.orchestrator.IncomingDatabaseCheck")
    def test_run_orchestration_no_update_success(
        self,
        mock_IncomingDatabackCheck,
        mock_Extract,
        mock_Transform,
        mock_Load):
        mock_IncomingDatabackCheck.return_value.run_checks.return_value = None

        self.orchestrate.run_orchestration()

        mock_IncomingDatabackCheck.assert_called_once_with(self.source_db, self.db_version_logs)

        mock_Extract.run_extraction.assert_not_called()
        mock_Transform.run_transformation.assert_not_called()
        mock_Load.assert_not_called()
##########################################################################################################################
    @patch("pipeline.orchestrator.Load")
    @patch("pipeline.orchestrator.Transform")
    @patch("pipeline.orchestrator.Extract")
    @patch("pipeline.orchestrator.IncomingDatabaseCheck")
    def test_run_orchestration_valid_db_success(
        self,
        mock_IncomingDatabackCheck,
        mock_Extract,
        mock_Transform,
        mock_Load):

        mock_IncomingDatabackCheck.return_value.run_checks.return_value = True

        mock_Extract.return_value.run_extraction.return_value = sentinel.raw_tables 
        mock_Transform.return_value.run_transformation.return_value  = sentinel.staged_tables
        self.orchestrate.run_orchestration()

        mock_IncomingDatabackCheck.assert_called_once_with(self.source_db, self.db_version_logs)
        mock_Extract.assert_called_once_with(self.source_db)
        mock_Transform.assert_called_once_with(sentinel.raw_tables)
        mock_Load.assert_called_once_with(sentinel.staged_tables, self.target_db, self.csv_file_path)
##########################################################################################################################
    @patch("pipeline.orchestrator.Load")
    @patch("pipeline.orchestrator.Transform")
    @patch("pipeline.orchestrator.Extract")
    @patch("pipeline.orchestrator.IncomingDatabaseCheck")
    def test_run_orchestration_invalid_db_success(
        self,
        mock_IncomingDatabackCheck,
        mock_Extract,
        mock_Transform,
        mock_Load):
        mock_IncomingDatabackCheck.return_value.run_checks.return_value = False

        self.orchestrate.run_orchestration()

        mock_Extract.run_extraction.assert_not_called()
        mock_Transform.run_transformation.assert_not_called()
        mock_Load.assert_not_called()
##########################################################################################################################
    @patch("pipeline.orchestrator.Load")
    @patch("pipeline.orchestrator.Transform")
    @patch("pipeline.orchestrator.Extract")
    @patch("pipeline.orchestrator.IncomingDatabaseCheck")
    def test_run_orchestration_extract_failure_halts_pipeline_and_raises(
        self,
        mock_IncomingDatabackCheck,
        mock_Extract,
        mock_Transform,
        mock_Load):
        
        mock_IncomingDatabackCheck.return_value.run_checks.return_value = True

        for exc_type in (pandas.errors.DatabaseError,
            sqlite3.Error,
            OSError, 
            TypeError, 
            KeyError, 
            AttributeError):

            with self.subTest(err=exc_type):
                mock_Extract.return_value.run_extraction.side_effect = exc_type
                with self.assertRaises(exc_type):
                    self.orchestrate.run_orchestration()

                mock_IncomingDatabackCheck.assert_called_once_with(self.source_db, self.db_version_logs)
                mock_Extract.assert_called_once_with(self.source_db)
                mock_Transform.assert_not_called()
                mock_Load.assert_not_called()

                mock_IncomingDatabackCheck.reset_mock()
                mock_Extract.reset_mock()
                mock_Transform.reset_mock()
##########################################################################################################################
    @patch("pipeline.orchestrator.Load")
    @patch("pipeline.orchestrator.Transform")
    @patch("pipeline.orchestrator.Extract")
    @patch("pipeline.orchestrator.IncomingDatabaseCheck")
    def test_run_orchestration_transform_failure_halts_pipeline_and_raises(
        self,
        mock_IncomingDatabackCheck,
        mock_Extract,
        mock_Transform,
        mock_Load):

        mock_IncomingDatabackCheck.return_value.run_checks.return_value = True

        mock_Extract.return_value.run_extraction.return_value = sentinel.raw_tables

        for exc_type in (
            TypeError,
            KeyError,
            AttributeError,
            ValueError,            
        ):

            with self.subTest(err=exc_type):
                mock_Transform.return_value.run_transformation.side_effect = exc_type
                with self.assertRaises(exc_type):
                    self.orchestrate.run_orchestration()

                mock_IncomingDatabackCheck.assert_called_once_with(self.source_db, self.db_version_logs)
                mock_Extract.assert_called_once_with(self.source_db)
                mock_Transform.assert_called_once_with(sentinel.raw_tables)
                mock_Load.assert_not_called()

                mock_IncomingDatabackCheck.reset_mock()
                mock_Extract.reset_mock()
                mock_Transform.reset_mock()







