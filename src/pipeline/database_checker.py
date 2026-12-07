from db_utilities import get_table_names, query_db, SQLite3DatabaseConnection
import logging 
from collections import deque 
import tempfile
from pandas import read_sql_query
import datetime as dt
import json
import sys

logger = logging.getLogger(__name__)

class IncomingDatabaseCheck:
    def __init__(self, source_db: str, db_version_log_path:str = "logs/db_version_log.json"):
        self.source_db = source_db
        self.db_version_log_path = db_version_log_path
        
    def _db_version_info(self):
        "database version log info"
        with open(self.db_version_log_path, encoding='utf-8') as db_version_logs:
            try:
                self.origional_db_version_info = json.loads(db_version_logs.readline().strip())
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

    def has_expected_tables(self):
        "makes sure the db is compatible to the pipeline"
        logger.debug("Getting table names from database")
        try:
            source_db_table_names = tuple(sorted(get_table_names(self.source_db)))
            logger.debug("tables in database '%s:\n %s'", self.source_db, source_db_table_names)
            try:
                self._db_version_info()
                valid_table_names = tuple(sorted(get_table_names(self.origional_db)))
                if source_db_table_names == valid_table_names:
                    logger.debug("database has valid tables")
                    return True 
                elif source_db_table_names != valid_table_names:
                    logger.debug("database doesnt have valid tables")
                    return False
            except Exception as e:
                logger.critical("Failed to compare tables in '%s' to valid tables\n%s", self.source_db, e)
                
        except Exception as e:
            logger.critical("Failed to get tables from database: '%s'\n%s", self.source_db, e)
            raise
                 

    def has_compatible_schema(self):
        "Ensures schema of the incomeing db is compatible with the pipeline and is valid"

        source_db_cademycode_students_schema = tuple(sorted(query_db(self.source_db, "PRAGMA table_info(cademycode_students)")["name"].to_list()))
        self._db_version_info()
        valid_cademycode_students_schema = tuple(sorted(query_db(self.origional_db, "PRAGMA table_info(cademycode_students)")["name"].to_list()))
        
        if source_db_cademycode_students_schema == valid_cademycode_students_schema:
            logger.debug("")
            return True
        else:
            return False
        
    def compare_against_previous_db(self):
        "Check the raw data from previous and current data base against eachother for chanegs "
        self._db_version_info()
        current_db = self.source_db
        try:
            with SQLite3DatabaseConnection(current_db) as conn:
                cursor = conn.cursor()
                cursor.execute(f"ATTACH DATABASE '{self.previous_db}' AS previous_db;")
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

    def run_check(self):
        if self.has_expected_tables():
            if self.has_compatible_schema():
                self.compare_against_previous_db()
                if (self.rows_added >  0) or (self.rows_deleted > 0):
                    logger.debug("%s rows_added and %s rows deleted from previous_db '%s'", self.rows_added, self.rows_deleted, self.previous_db)
                    self.log_current_version()
                    logger.info("Database is Valid and updatied, requiring ETL.")
                    return True
                if self.rows_added == 0 and self.rows_deleted == 0:
                    logger.info("Database is valid, but there are no updates")
                    return None
            else:
                logger.critical("database is invalid")
                False
        else:
            logger.info("Checks failed, cannnot run ETL pipeline on database '%s'", self.source_db)
            




# check if there is a database to update or not , if not rutrn a value to stipulate nothing to update
if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG, handlers=[logging.StreamHandler(sys.stdout)], force=True, format='%(lineno)d, %(message)s')
    print(IncomingDatabaseCheck("data/raw/cademycode_updated.db").run_check())


