from pathlib import Path
from .db_utilities import SQLite3DatabaseConnection, query_db
import pandas as pd 
import logging
import datetime as dt
from tempfile import TemporaryDirectory
import sqlite3

logger = logging.getLogger(__name__)

class Load:
    """Load clean data onto new database and csv file"""
    def __init__(self, staged_tables: dict, target_db: str, csv_file_path: str):
        self.staged_tables = staged_tables
        self.target_db = target_db
        self.csv_file_path = csv_file_path

    def load_to_target_db(self):
        """Load cleaned dataframes to target data base"""
        logger.debug("Loading clean dataframes to target database '%s'", self.target_db)
        try:
            if not isinstance(self.staged_tables, dict):
                logger.critical("staged_tables must be of type: dict")
                raise TypeError
            with SQLite3DatabaseConnection(self.target_db) as conn:
                for table_name, df in self.staged_tables.items():
                    df.to_sql(table_name, conn, if_exists='replace', index=False)
            logger.debug("Successfully uploaded clean data to database '%s'", self.target_db)
        except (AttributeError, OSError) as e:
            logger.critical("Failed to upload clean data to database '%s':\n    %s", self.target_db, e)
            raise 
        
    def create_analytics_view(self):
        """Created a view of joined tables for CSV extraction an analytics"""
        logger.debug("create analytics view in target database '%s'", self.target_db)
        query = """CREATE VIEW IF NOT EXISTS analytics_joined_cademycode_view AS
        SELECT 
            s.uuid,
            s.first_name,
            s.last_name,
            s.dob,
            s.sex,
            s.job_id,
            s.num_course_taken,
            s.current_career_path_id,
            s.time_spent_mins,
            s.mailing_address,
            s.email,
            c.career_path_name,
            c.hours_to_complete,
            j.job_category,
            j.avg_salary
        FROM cademycode_students s 
        LEFT JOIN cademycode_courses c
        ON s.current_career_path_id = c.career_path_id
        LEFT JOIN cademycode_student_jobs j
        ON s.job_id = j.job_id;
        """
    
        query_db(self.target_db ,query)
        logger.debug("Successfully created analytics view in databse '%s'", self.target_db)

            
    def load_to_csv_file(self):
        """Load analytics view from target database onto csv file"""
        logger.debug("Loading analytics view onto csv...")
        try:
            query_db(self.target_db, "SELECT * FROM analytics_joined_cademycode_view").to_csv(self.csv_file_path, index=False)
            logger.debug("Successfully loaded analytics view from database '%s' to CSV file '%s'",self.target_db, self.csv_file_path)
        except (TypeError, OSError, sqlite3.DatabaseError) as e:
            logger.critical("Failed to load analytics view from database '%s' to CSV file '%s':\n    %s", self.target_db, self.csv_file_path, e)
            raise
        
    def run_load(self):
        logger.info("Loading Data to target...")
        self.load_to_target_db()
        self.create_analytics_view()
        self.load_to_csv_file()
        logger.info("Load complete")

# if __name__ == "__main__":
#     logging.basicConfig(level=logging.DEBUG)
#     staged_tables = {
#         'cademycode_students': pd.DataFrame({
#             'uuid': [1,2,3],
#             'first_name': ['John Doe', 'Mary-Sue', 'Jake'],
#             'last_name': ['Doe', 'Smith', 'the Snake'],
#             'dob': [dt.datetime(year=1999, month=1, day=1), dt.datetime(year=2000, month=12, day=30), None],
#             'sex': ['Male', 'Female', 'Snake'],
#             'mailing_address': ["123 Main Street, Anywhere, Somewhere, 4567", "456 Elm Street, Springfield, IL, 62701", None],
#             'email': ["john.doe@example.com", "sue@example.com", None],
#             'job_id': [1, 2, None],
#             'num_course_taken': [1, 2, None],
#             'current_career_path_id': [1, 2, None],
#             'time_spent_mins': [8418, 15600, None]
#         }),
#         'cademycode_courses': pd.DataFrame({
#             'career_path_id': ['1', '2' ,'3'],
#             'career_path_name': ['data scientist', 'ux/ui designer', 'iOS developer'],
#             'hours_to_complete': ['20', '25', '30']
#             }),
#         'cademycode_student_jobs': pd.DataFrame({
#             'job_id': ['1', '2' ,'3'], 
#             'job_category': ['software engineer', 'financial services', 'creative'],
#             'avg_salary': ['65000', '70000', '60000']
#             })
#     }
#     with TemporaryDirectory() as tmp_dir:
#         tmp_path = Path(tmp_dir)
#         tmp_target_db = tmp_path / "target_db.db"
#         tmp_csv_file_path = tmp_path / "csv_file.csv"
#         Load(staged_tables=staged_tables, target_db=tmp_target_db, csv_file_path=tmp_csv_file_path).run_load()
  