from pathlib import Path 
from .db_utilities import get_table_names, query_db, SQLite3DatabaseConnection
import logging 
from collections import deque 
from tempfile import NamedTemporaryFile
from pandas import read_sql_query, DataFrame
import datetime as dt
import json
import sys

logger = logging.getLogger(__name__)

class IncomingDatabaseCheck:
    def __init__(self, source_db: str, db_version_log_path:str = "logs/db_version_log.json"):
        self.source_db = source_db
        self.db_version_log_path = db_version_log_path
        self.original_db = None
        self.previous_db = None
        self.previous_db_version_info = None
    def db_version_info(self) -> str | None:
        """Load database version paths from the version log file.
        Attributes:
            db_version_log_path (str): Path to the database version logs JSON file.
            original_db (str): Path to the initial database recorded in the log.
            previous_db (str): Path to the most recent database recorded in the log.
        
        Returns:
            str | None: ``"first_run"`` if the log file has no entries, otherwise
                ``None`` after updating ``original_db`` and ``previous_db``. 
        
        Raises:
            FileNotFoundError: If ``db_version_log_path`` does not exist.
            json.JSONDecodeError: If a log entry is not valid JSON.
            KeyError: If a log entry is missing ``"source_db_path"``.
        """
        try:
            with open(self.db_version_log_path, encoding='utf-8') as db_version_logs:
                raw_line = db_version_logs.readline().strip()
                if raw_line == "":
                    return "first_run"
                else:
                    original_db_version_info = json.loads(raw_line)

                    self.original_db = original_db_version_info["source_db_path"]
                    logger.info("original_db_version_info:\n'%s'", original_db_version_info)

                    db_version_logs.seek(0)
                    self.previous_db_version_info = json.loads(deque((line.strip() for line in db_version_logs if line.strip()), maxlen=1)[-1])
                    self.previous_db = self.previous_db_version_info["source_db_path"]
                    logger.info("previous_db_version_info:\n'%s'", self.previous_db_version_info)

        except FileNotFoundError as e:
            logger.critical("Database version logs file '%s' can't be found:\n%s", self.db_version_log_path, e)
            raise
        except json.JSONDecodeError as e:
            logger.critical("Logs in file:'%s' are corrupt:\n%s", self.db_version_log_path, e)
            raise
        except KeyError as e:
            logger.critical("'%s' database version logs has unexpected structure:\n%s", self.db_version_log_path, e)
            raise

    
    def has_expected_tables(self) -> bool:
        """Ensure the database is compatible with the ETL pipeline
        Attributes:
            original_db (str): Path to the origional database.
            previous_db (str): Path to the last last recored database version. 
       
        Returns:
            bool: ``True`` if the incoming databse has compatible tables and ``False`` if not.  
        """
        logger.debug("Getting table names from database")
        source_db_table_names = tuple(sorted(get_table_names(self.source_db)))
        logger.debug("tables in database '%s:\n %s'", self.source_db, source_db_table_names)
    
        valid_table_names = tuple(sorted(get_table_names(self.original_db)))
        if source_db_table_names == valid_table_names:
            logger.debug("database has valid tables")
            return True 
        elif source_db_table_names != valid_table_names:
            logger.debug("database doesnt have valid tables")
            return False


                 

    def has_compatible_schema(self) -> bool:
        """Ensures schema of the incoming database is compatible with the pipeline and is valid
        Attributes:
            original_db (str): Path to the origional database.
            previous_db (str): Path to the last last recored database version.  

        Returns:
            bool: ``True`` if the schema of the incoming database is valid, otherwise ``False`` is not 
        """

        source_db_cademycode_students_schema = tuple(sorted(query_db(self.source_db, "PRAGMA table_info(cademycode_students)")["name"].to_list()))
        valid_cademycode_students_schema = tuple(sorted(query_db(self.original_db, "PRAGMA table_info(cademycode_students)")["name"].to_list()))
        
        if source_db_cademycode_students_schema == valid_cademycode_students_schema:
            logger.debug("")
            return True
        else:
            return False

    def compare_against_previous_db(self) -> None:
        """Checks the raw data from previous and incoming data base against each other for changes
    
        Attributes:
            previous_db (str): Path to the last last recored database version.  
            source_db (str): Path to the incomig database.
            rows_added (int): The number of rows added to the database.
            rows_deleted (int): The number of rows deleted from the database.
        """
        incoming_db = self.source_db
        with SQLite3DatabaseConnection(incoming_db) as conn:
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

    def log_incoming_db_version(self):
        """logs the verison of the databsae
        
        Attributes:
            previous_db_version_info (dict[str, Any]):Metadata entry containing version (str), captured_at (str), and source_path (str).
            source_db (str): Path to the incoming database being validated.
            rows_added (int): The number of rows added relative to previous database.
            rows_deleted (int): The number of rows deleted relative to previous database.

        Raises:            
            KeyError: If ``"version"`` is missing from ``previous_db_version_info``.
            TypeError: If ``previous_db_version_info["version"]`` cannot be incremented or a field cannot be serialized to JSON.
            OSError: If the version log file cannot be opened or written to.
        """
        #write to version log 
        try:
            previouse_version = self.previous_db_version_info["version"]
            incoming_db_version_info = {
                    "version": previouse_version + 1,
                    "captured at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "source_db_path": self.source_db,
                    "rows_added": self.rows_added,
                    "rows_deleted": self.rows_deleted
            }

            with open(self.db_version_log_path, mode="a", encoding="utf-8") as db_version_logs:
                db_version_logs.write(json.dumps(incoming_db_version_info) + "\n")

        except KeyError as e:
            logger.critical("Information on the \"version\" of the previous databse is missing:\n%s",e)
            raise
        except TypeError as e:
            logger.critical("Invalid data type while building or serializing version log entry:\n%s", e) 
            raise
        except OSError as e:
            logger.critical("Cannot open or write to log file '%s':\n%s", self.db_version_log_path, e)
            raise

    def run_checks(self) -> bool | None:
        """Run database validation, version comparison and version loggin checks.

        Attributes:
            source_db (str): Path ot the most recent databse being validated.
            previous_db (str): Path to the most recent recorded database version.
            previous_db_version_info (dict[str, Any]: Metadata entry for the
                previous database version, set to ``{"version": -1}`` on a first run.
            rows_added (int): The number of rows added relative to previous database.
            rows_deleted (int): The number of rows deleted relative to previous database.

        Returns:
            bool | None:``True`` if the database is valid and ETL should run
                (including initial baseline runs), ``False`` if table or schema
                checks fail, or ``None`` if valid with no row changes.
        
        Raises:
                FileNotFoundError: Propagated from ``db_version_info`` if the
                    version log file is missing.
                json.JSONDecodeError: Propagated from ``db_version_info`` if a log
                    entry contains malformed JSON.
                KeyError: Propagated from ``db_version_info`` if an expected key
                    is missing from a log entry.
                TypeError: Propagated from ``log_incoming_db_version`` if version
                    incrementing or JSON serialization fails.
                OSError: Propagated from ``log_incoming_db_version`` if writing
                    to the version log file fails.
        """
        db_version_state = self.db_version_info()
    
        if db_version_state == "first_run":
            self.previous_db_version_info = {"version": -1}
            self.rows_added = int(query_db(self.source_db,"SELECT COUNT(*) as rows_added FROM cademycode_students;")["rows_added"].iloc[0])
            self.rows_deleted = 0
            self.log_incoming_db_version()
            logger.info("Baseline database detected (initial ETL run); recording as original version and proceeding with ETL.")
            return True

        if self.has_expected_tables() is not True:
            logger.info("Check FAILED: '%s' has incompatible tables, can't run ETL", self.source_db)
            return False
        
        if self.has_compatible_schema() is not True:
            logger.critical("Check FAILED: '%s' tables have invalid schema, can't run ETL", self.source_db)
            return False

        self.compare_against_previous_db()

        if self.rows_added == 0 and self.rows_deleted == 0:
            logger.info("'%s' is valid but has no updates, no ETL required", self.source_db)
            return None

        self.log_incoming_db_version()
        logger.info("rows added: %s \nrows_deleted: %s \n to previous databse - '%s' \nrunning ETL on updated database - '%s'", self.rows_added, self.rows_deleted, self.previous_db, self.source_db)
        return True
     

        


# #Smoke test
# if __name__ == "__main__":
#     logging.basicConfig(level=logging.DEBUG, handlers=[logging.StreamHandler(sys.stdout)], force=True, format='%(lineno)d, %(message)s')
#     temp_source_db = NamedTemporaryFile(suffix=".db", delete=False)
#     temp_source_db.close()
#     temp_original_db = NamedTemporaryFile(suffix=".db", delete=False)
#     temp_original_db.close()
#     temp_db_version_logs = NamedTemporaryFile(mode='w', encoding='utf-8', suffix=".json", delete=False)
#     temp_db_version_logs.write(json.dumps({"version": 0, "captured at": "2026-12-03T17:00:00Z", "source_db_path":  temp_original_db.name, "rows_added": 3, "rows_deleted": 0}) + "\n")
#     temp_db_version_logs.close()
#     try:
#         source_db_tables = {
#             'cademycode_students': DataFrame({
#                 'uuid': [1,2,3,4],
#                 'name': ['John Doe', 'Mary-Sue Smith', 'Jake the Snake', "Lighting McQueen"],
#                 'dob': ['1999-01-01', '2000-12-30', 'i_wasn\'t_born_yesterday', '2006-09-05'],
#                 'sex': ['Male', 'Female', 'Snake', 'Car'],
#                 'contact_info': [
#                     '{"mailing_address":"123 Main Street, Anywhere, Somewhere, 4567","email":"john.doe@example.com"}',
#                     '{"mailing_address":"456 Elm Street, Springfield, IL, 62701","email":"sue@example.com"}',
#                     'The Amazon',
#                     '{"mailing_address":"Pisoton Cup Way, Radiator Springs, AZ 86001", "email":"kahow95@example.org"}'
#                     ],
#                 'job_id': ['1','2','hss', 'Racer'],
#                 'num_course_taken': ['1', '2', 'hss', '95'],
#                 'incoming_career_path_id': ['1', '2', 'hss', '100'],
#                 'time_spent_hrs': ['140.3', '260', 'asleep', '~=-o--o>'],
#             }),
#             'cademycode_jobs': DataFrame({
#                 'career_path_id': ['1', '2' ,'3'],
#                 'career_path_name': ['data scientist', 'ux/ui designer', 'iOS developer'],
#                 'hours_to_complete': ['20', '25', '30']
#                 }),
#             'cademycode_student_jobs': DataFrame({
#                 'job_id': ['1', '2' ,'3'], 
#                 'job_category': ['software engineer', 'financial services', 'creative'],
#                 'avg_salary': ['65000', '70000', '60000']
#                 })
#         }
#         original_db_tables = {
#             'cademycode_students': DataFrame({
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
#                 'incoming_career_path_id': ['1', '2', 'hss'],
#                 'time_spent_hrs': ['140.3', '260', 'asleep'],
#             }),
#             'cademycode_jobs': DataFrame({
#                 'career_path_id': ['1', '2' ,'3'],
#                 'career_path_name': ['data scientist', 'ux/ui designer', 'iOS developer'],
#                 'hours_to_complete': ['20', '25', '30']
#                 }),
#             'cademycode_student_jobs': DataFrame({
#                 'job_id': ['1', '2' ,'3'], 
#                 'job_category': ['software engineer', 'financial services', 'creative'],
#                 'avg_salary': ['65000', '70000', '60000']
#                 })
#         }
#         with SQLite3DatabaseConnection(temp_source_db.name) as conn:
#             for table_name, df in source_db_tables.items():
#                 df.to_sql(table_name, conn, if_exists='replace', index=False)

#             for table_name in source_db_tables:
#                 count = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
#                 logger.debug(f"{table_name}: {count} rows")

#         with SQLite3DatabaseConnection(temp_original_db.name) as conn:
#             for table_name, df in original_db_tables.items():
#                 df.to_sql(table_name, conn, if_exists='replace', index=False)

#             for table_name in original_db_tables:
#                 count = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
#                 logger.debug(f"{table_name}: {count} rows")

                
        
#         IncomingDatabaseCheck(temp_source_db.name, temp_db_version_logs.name).run_checks()

#     finally:
#         for temp_file in [temp_db_version_logs, temp_original_db, temp_source_db]:
#             path = Path(temp_file.name)
#             if path.exists():
#                 path.unlink()

