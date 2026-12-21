import logging
from . import logger_config 
from .extractor import Extract
from .transformer import Transform
from .loader import Load
from .database_checker import IncomingDatabaseCheck
from tempfile import TemporaryDirectory
import pandas as pd
import json
from .db_utilities import SQLite3DatabaseConnection
from pathlib import Path
logger = logging.getLogger(__name__)

class Orchestrate:
    """Orchestrate databse validation. extraction, transformation an loading.

    Coordinated ``IncomingDatabaseCheck``, ``Extract``, ``Transform`` and 
    ``Load`` to move data from a source SQLite database into a target SQLite 
    database and an analytics ready CSV file.

    
    Attributes:
        source_db (str): Path to the source database containing raw data.
        target_db (str): Path to the target database for cleaned data.
        csv_file_path (str): Path the output CSV file for analytics.
        db_version_logs (str): Path to the JSON log file tracking databse versions.
    """
    def __init__(self, source_db:str, target_db:str, csv_file_path:str, db_version_logs:str = 'logs/db_version_log.json'):
        """ Initialises the ETL pipeline wiht, source, trget and log paths.

        Args:
            source_db (str): Path to the source database containing raw data.
            target_db (str): Path to the target database for cleaned data.
            csv_file_path (str): Path to the output CSV file for analytics.
            db_version_logs (str): Path to the JSON file containing database
                version logs. Defaults to ``'logs/db_version_log.json'``.
        """
        self.source_db = source_db
        self.target_db = target_db
        self.csv_file_path = csv_file_path
        self.db_version_logs = db_version_logs

    def run_orchestration(self):
        """Run incoming database checks, extraction, transformation, and loading in order.

        Executes ``IncomingDatabaseCheck.run_checks()`` first; if checks pass,
        runs ``Extract.run_extraction()``, ``Transform.run_transformation()``,
        and ``Load.run_load()``. Catches and logs unexpected exceptions as
        ``CRITICAL``.
        """
        logger.info("Starting ETL Pipeline Execution...")
        
        if IncomingDatabaseCheck(self.source_db, self.db_version_logs).run_checks():
            raw_tables = Extract(self.source_db).run_extraction()
            staged_tables = Transform(raw_tables).run_transformation()
            Load(staged_tables, self.target_db, self.csv_file_path).run_load()
            logger.info("Successfully executed ETL Pipeline")



######################
#   smoketest
######################
# if __name__ == "__main__":
#     logging.basicConfig(level=logging.INFO, format="[%(levelname)s] line:%(lineno)s, module: %(module)s, %(message)s")
#     tmp_source_db_data = {
#             'cademycode_students': pd.DataFrame({
#                 'uuid': [1,2,3],
#                 'name': ['John Doe', 'Mary-Sue Smith', 'Jake the Snake'],
#                 'dob': ['1999-01-01', '2000-12-30', 'i_wasn\'t_born_yesterday'],
#                 'sex': ['Male', 'Female', 'Snake'],
#                 'contact_info': [
#                     '{"mailing_address":"123 Main Street, Anywhere, Somewhere, 4567","email":"john.doe@example.com"}',
#                     '{"mailing_address":"456 Elm Street, Springfield, IL, 62701","email":"sue@example.com"}',
#                     'The Amazon'
#                     ],
#                 'job_id': ['1','2','hss'],
#                 'num_course_taken': ['1', '2', 'hss'],
#                 'current_career_path_id': ['1', '2', 'hss'],
#                 'time_spent_hrs': ['140.3', '260', 'asleep'],
#             }),
#             'cademycode_courses': pd.DataFrame({
#                 'career_path_id': ['1', '2' ,'3'],
#                 'career_path_name': ['data scientist', 'ux/ui designer', 'iOS developer'],
#                 'hours_to_complete': ['20', '25', '30']
#                 }),
#             'cademycode_student_jobs': pd.DataFrame({
#                 'job_id': ['1', '2' ,'3'], 
#                 'job_category': ['software engineer', 'financial services', 'creative'],
#                 'avg_salary': ['65000', '70000', '60000']
#                 })
#         }
    
#     with TemporaryDirectory() as tmp_dir:
#         tmp_path = Path(tmp_dir)
#         tmp_source_db = tmp_path / "source_db.db"
#         tmp_target_db = tmp_path / "target_db.db"
#         tmp_csv_file = tmp_path / "csv_file.csv"
#         tmp_db_version_logs = tmp_path / "db_version_logs.logs"

#         tmp_files = [tmp_source_db, tmp_target_db, tmp_csv_file]
#         for file in tmp_files:
#             logger.debug(f"{file} filetype: {type(file)}")
#         with SQLite3DatabaseConnection(tmp_source_db) as conn:
#             for table_name, df in tmp_source_db_data.items():
#                 df.to_sql(table_name, conn, if_exists='replace')
#                 logger.debug("tmp_source_db created")
#         tmp_db_version_logs.write(json.dumps({"version": 0, "captured at": "2026-12-03T17:00:00Z", "source_db_path":  tmp_source_db, "rows_added": 3, "rows_deleted": 0}) + "\n")
#         ETLPipeline(source_db=tmp_source_db, target_db=tmp_target_db, csv_file_path=tmp_csv_file, db_version_logs=tmp_db_version_logs).run_orchestration()
#         with open(tmp_csv_file, newline='', encoding='utf-8') as csv_file:
#             print(csv_file.read())

