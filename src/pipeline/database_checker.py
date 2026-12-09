from pathlib import Path 
from src.pipeline.db_utilities import get_table_names, query_db, SQLite3DatabaseConnection
import logging 
from collections import deque 
from tempfile import NamedTemporaryFile
from pandas import read_sql_query, DataFrame
import datetime as dt
import json
import sys
import os

logger = logging.getLogger(__name__)

class IncomingDatabaseCheck:
    def __init__(self, source_db: str, db_version_log_path:str = "logs/db_version_log.json"):
        self.source_db = source_db
        self.db_version_log_path = db_version_log_path
        self.origional_db_version_info = None
        self.previous_db_version_info = None
        
    def db_version_info(self):
        "database version log info"
        with open(self.db_version_log_path, encoding='utf-8') as db_version_logs:
            try:
                raw_line = db_version_logs.readline().strip()
                if raw_line == "":
                    return "first_run"
                else:
                    self.origional_db_version_info = json.loads(raw_line)

                self.origional_db = self.origional_db_version_info["source_db_path"]
                logger.info("origional_db_version_info:\n'%s'", self.origional_db_version_info)

            except Exception as e:
                logger.critical("couldn't get origional_db_version_info \n'%s'", e)
            try:
                db_version_logs.seek(0)
                self.previous_db_version_info = json.loads(deque((line.strip() for line in db_version_logs if line.strip()), maxlen=1)[0])
                self.previous_db = self.previous_db_version_info["source_db_path"]
                logger.info("previous_db_version_info:\n'%s'", self.previous_db_version_info)

            except Exception as e:
                logger.critical("couldn't get previous_db_version_info \n'%s'", e)
                raise     
        return self
    
    def has_expected_tables(self):
        "makes sure the db is compatible to the pipeline"
        logger.debug("Getting table names from database")
        try:
            source_db_table_names = tuple(sorted(get_table_names(self.source_db)))
            logger.debug("tables in database '%s:\n %s'", self.source_db, source_db_table_names)
            try:
                valid_table_names = tuple(sorted(get_table_names(self.origional_db)))
                if source_db_table_names == valid_table_names:
                    logger.debug("database has valid tables")
                    return True 
                elif source_db_table_names != valid_table_names:
                    logger.debug("database doesnt have valid tables")
                    return False
            except Exception as e:
                logger.critical("Failed to compare tables in '%s' to valid tables\n%s", self.source_db, e)
                raise
        except Exception as e:
            logger.critical("Failed to get tables from database: '%s'\n%s", self.source_db, e)
            raise
                 

    def has_compatible_schema(self):
        "Ensures schema of the incomeing db is compatible with the pipeline and is valid"

        source_db_cademycode_students_schema = tuple(sorted(query_db(self.source_db, "PRAGMA table_info(cademycode_students)")["name"].to_list()))
        valid_cademycode_students_schema = tuple(sorted(query_db(self.origional_db, "PRAGMA table_info(cademycode_students)")["name"].to_list()))
        
        if source_db_cademycode_students_schema == valid_cademycode_students_schema:
            logger.debug("")
            return True
        else:
            return False
        
    def compare_against_previous_db(self):
        "Check the raw data from previous and current data base against eachother for chanegs "
        current_db = self.source_db
        try:
            with SQLite3DatabaseConnection(current_db) as conn:
                cursor = conn.cursor()
                cursor.execute("ATTACH DATABASE ? AS previous_db;",(self.previous_db,))
                row_changes = read_sql_query("""
                                SELECT 
                ( 
                    SELECT COUNT(*) 
                    FROM main.cademycode_students AS c
                    WHERE NOT EXISTS (
                        SELECT 1
                        FROM previous_db.cademycode_students AS p
                        WHERE p.uuid = c.uuid 
                    ) 
                ) as rows_added,
                ( 
                    SELECT COUNT(*) 
                    FROM previous_db.cademycode_students AS p
                    WHERE NOT EXISTS ( 
                            SELECT 1
                            FROM main.cademycode_students AS c
                            WHERE p.uuid = c.uuid 
                            )
                ) AS rows_deleted;
                """, conn)

            
            self.rows_added = int(row_changes["rows_added"].iloc[0])
            self.rows_deleted = int(row_changes["rows_deleted"].iloc[0])

            return self
        except Exception as e:
            raise 

        


    def log_current_version(self):
        "logs the verison of the databsae"
        #write to version log 
        try:
            current_db_version_info = {
                    "version": self.previous_db_version_info["version"] + 1,
                    "captured at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "source_db_path": self.source_db,
                    "rows_added": self.rows_added,
                    "rows_deleted": self.rows_deleted
            }

            with open(self.db_version_log_path, mode="a", encoding="utf-8") as db_version_logs:
                db_version_logs.write(json.dumps(current_db_version_info) + "\n")

        except Exception as e:
            logger.debug(e)
            raise

    def run_checks(self):
        if self.db_version_info() == "first_run":
            self.previous_db_version_info = {"version": -1}
            self.rows_added = int(query_db(self.source_db,"SELECT COUNT(*) as rows_added FROM cademycode_students;")["rows_added"].iloc[0])
            self.rows_deleted = 0
            self.log_current_version()
            logger.info("Baseline database detected (initial ETL run); recording as original version and proceeding with ETL.")
            return True
        else:
            self.db_version_info() #to get the origional_db_version_info
            if self.has_expected_tables():
                if self.has_compatible_schema():
                    self.compare_against_previous_db()
                    if (self.rows_added >  0) or (self.rows_deleted > 0):
                        logger.debug("%s rows_added and %s rows deleted from previous_db '%s'", self.rows_added, self.rows_deleted, self.previous_db)
                        self.log_current_version()
                        logger.info("Database is Valid and updated, requiring ETL.")
                        return True
                    if self.rows_added == 0 and self.rows_deleted == 0:
                        logger.info("Database is valid, but there are no updates, no ETL required")
                        return None
                else:
                    logger.critical("Database has invalid schema, cannot proceed with ETL")
                    return False
            else:
                logger.info("Checks failed, cannnot run ETL pipeline on database '%s'", self.source_db)
                return False




#Smoke test
if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG, handlers=[logging.StreamHandler(sys.stdout)], force=True, format='%(lineno)d, %(message)s')
    temp_source_db = NamedTemporaryFile(suffix=".db", delete=False)
    temp_source_db.close()
    temp_origional_db = NamedTemporaryFile(suffix=".db", delete=False)
    temp_origional_db.close()
    temp_db_version_logs = NamedTemporaryFile(mode='w', encoding='utf-8', suffix=".json", delete=False)
    temp_db_version_logs.write(json.dumps({"version": 0, "captured at": "2026-12-03T17:00:00Z", "source_db_path":  temp_origional_db.name, "rows_added": 3, "rows_deleted": 0}) + "\n")
    temp_db_version_logs.close()
    try:
        source_db_tables = {
            'cademycode_students': DataFrame({
                'uuid': [1,2,3,4],
                'name': ['John Doe', 'Mary-Sue Smith', 'Jake the Snake', "Lighting McQueen"],
                'dob': ['1999-01-01', '2000-12-30', 'i_wasn\'t_born_yesterday', '2006-09-05'],
                'sex': ['Male', 'Female', 'Snake', 'Car'],
                'contact_info': [
                    '{"mailing_address":"123 Main Street, Anywhere, Somewhere, 4567","email":"john.doe@example.com"}',
                    '{"mailing_address":"456 Elm Street, Springfield, IL, 62701","email":"sue@example.com"}',
                    'The Amazon',
                    '{"mailing_address":"Pisoton Cup Way, Radiator Springs, AZ 86001", "email":"kahow95@example.org"}'
                    ],
                'job_id': ['1','2','hss', 'Racer'],
                'num_course_taken': ['1', '2', 'hss', '95'],
                'current_career_path_id': ['1', '2', 'hss', '100'],
                'time_spent_hrs': ['140.3', '260', 'asleep', '~=-o--o>'],
            }),
            'cademycode_jobs': DataFrame({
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
        origional_db_tables = {
            'cademycode_students': DataFrame({
                'uuid': [1,2,3],
                'name': ['John Doe', 'Mary-Sue Smith', 'Jake the Snake'],
                'dob': ['1999-01-01', '2000-12-30', 'i_wasn\'t_born_yesterday'],
                'sex': ['Male', 'Female', 'Snake'],
                'contact_info': [
                    '{"mailing_address":"123 Main Street, Anywhere, Somewhere, 4567","email":"john.doe@example.com"}',
                    '{"mailing_address":"456 Elm Street, Springfield, IL, 62701","email":"sue@example.com"}',
                    'The Amazon'
                    ],
                'job_id': ['1','2','hss'],
                'num_course_taken': ['1', '2', 'hss'],
                'current_career_path_id': ['1', '2', 'hss'],
                'time_spent_hrs': ['140.3', '260', 'asleep'],
            }),
            'cademycode_jobs': DataFrame({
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
        with SQLite3DatabaseConnection(temp_source_db.name) as conn:
            for table_name, df in source_db_tables.items():
                df.to_sql(table_name, conn, if_exists='replace', index=False)

            for table_name in source_db_tables:
                count = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
                logger.debug(f"{table_name}: {count} rows")

        with SQLite3DatabaseConnection(temp_origional_db.name) as conn:
            for table_name, df in origional_db_tables.items():
                df.to_sql(table_name, conn, if_exists='replace', index=False)

            for table_name in origional_db_tables:
                count = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
                logger.debug(f"{table_name}: {count} rows")

                
        
        IncomingDatabaseCheck(temp_source_db.name, temp_db_version_logs.name).run_checks()

    finally:
        for temp_file in [temp_db_version_logs, temp_origional_db, temp_source_db]:
            path = Path(temp_file.name)
            if path.exists():
                path.unlink()

