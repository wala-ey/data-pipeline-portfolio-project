from tempfile import NamedTemporaryFile
import sqlite3 
import logging
from pandas import read_sql_query
from pathlib import Path

logger = logging.getLogger(__name__)


class SQLite3DatabaseConnection():
    """Context manager:
        Establishes a SQLite3 connection with the database, commits actions and closes the database.
    """
    def __init__(self, database):
        self.database = Path(database).resolve()
        self.connection: sqlite3.Connection | None = None
        self.logger = logging.getLogger(__name__)

    def __enter__(self):
        self.logger.info("Connecting to database '%s'...", self.database)
        try:
            self.connection = sqlite3.connect(self.database)
            if self.database.exists():
                self.logger.info("Successfully connected to existing database '%s'", self.database)
            else:
                self.logger.info("Successfully connected to new database '%s'", self.database)
        except sqlite3.Error as e:
            self.logger.critical("Failed to connect to database '%s' : %s", self.database,e)
            raise e
        
        return self.connection


    def __exit__(self, exc_type, exc_val, traceback):
        self.logger.debug("Exiting context manager for '%s'. Finalising transaction...", self.database)
        if self.connection:
            if exc_type is not None:   
                self.logger.error("Transaction aborted due to error: %s - %s", exc_type, exc_val)

                self.logger.info("Initialising rollback for '%s'", self.database)
                try:
                    self.connection.rollback()
                    self.logger.info("Rollback successful for '%s'", self.database)
                except sqlite3.Error as e:
                    self.logger.critical("Failed to rollback transacion on '%s': - %s", self.database, e)
                    raise e

            else:
                self.logger.debug("No errors detected. Commiting transaction...")
                try:
                    self.connection.commit()
                    self.logger.info("Transaction successfully committed to '%s'", self.database)
                except sqlite3.Error as e:
                    self.logger.critical("Failed to commit transaction to '%s': %s", self.database,e)
                    # attempt safety rollback if commit fails
                    try: 
                        self.connection.rollback()
                        self.logger.info("Rollback executed following commit failure")
                    except sqlite3.Error as e:
                        self.logger.critical("Rollback also FAILED! %s", e)
                        raise e

                    raise e
                
            self.logger.debug("Closing connection to '%s'...", self.database)            
            try:
                self.connection.close()
                self.logger.info("Connection to %s closed succesfully", self.database)
            except sqlite3.Error as e:
                self.logger.critical("Failed to close connection to database '%s': %s", self.database, e)
                raise e
            
        return False


def query_db(source_db: str, query: str, *args):
    logger.debug("executing query: \n %s", query)
    with SQLite3DatabaseConnection(source_db) as conn:
        if query.strip().upper().startswith(('CREATE', 'INSERT', 'DELETE', 'DROP')):
            cursor = conn.cursor()
            cursor.execute(query,args)
            return None
        
        return read_sql_query(query, conn, params=args if args else None)


def get_table_names(source_db: str):
    "Extracts tables names from database"
    logger.debug("Extracting table names from database '%s' ...", source_db)
    try:
        table_names = query_db(source_db, """SELECT tbl_name FROM sqlite_master WHERE type = 'table';""")['tbl_name'].tolist()
        logger.debug("Successfully extracted following %d tables from database '%s':\n%s", len(table_names), source_db, table_names)
        return table_names
    except Exception as e:
        logger.critical("Failed to extract table names from database '%s':\n    %s", source_db, e)
        raise 
        

if __name__ == "__main__":
    logger = logging.getLogger(__name__)
    logging.basicConfig(level=logging.DEBUG)
    temp_source_db = NamedTemporaryFile(suffix=".db", delete=False)
    temp_source_db.close()
    try:
        logger.debug("Quick Smoke Test...")
        with SQLite3DatabaseConnection(temp_source_db.name) as connection:
            cursor = connection.cursor()
            cursor.execute("""CREATE TABLE toys (
                                id INTEGER,
                                name TEXT,
                                price REAL,
                                type TEXT)""")
            
        toy = query_db(temp_source_db.name, "INSERT INTO toys VALUES('1', 'teddy bear', 6.89, 'infants')")
        table = get_table_names(temp_source_db.name)

    except Exception as e:
        logger.critical("FAILED Smoke Test %s", e)

    finally:
        path = Path(temp_source_db.name)
        if path.exists():
            path.unlink()


