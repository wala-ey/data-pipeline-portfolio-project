from tempfile import NamedTemporaryFile
import sqlite3 
import logging
from pandas import read_sql_query, errors, DataFrame
from pathlib import Path

logger = logging.getLogger(__name__)


class SQLite3DatabaseConnection():
    """Manage a SQLite3 database connection, transaction lifecycle and cleanup.

    Opens a connection on entry, commits when exiting without errors, rolls back
    when an exception occurs or commit fails and closes the connection on exit 
    without suppressing exceptions.

    Attributes:
        database (Path): Resolved filesystem path to the SQLite database.
        connection (sqlite3.Connection | None): Active SQLite  connection or
            ``None`` before entry or after failure.

    Raises:
        sqlite3.Error: If connecting, rolling back, committing, or closing 
            the databse connection fails.
    """
    def __init__(self, database):
        self.database = Path(database).resolve()
        self.connection: sqlite3.Connection | None = None

    def __enter__(self):
        logger.debug("Connecting to database '%s'...", self.database)
        try:
            self.connection = sqlite3.connect(self.database)
            if self.database.exists():
                logger.debug("Successfully connected to existing database '%s'", self.database)
            else:
                logger.debug("Successfully connected to new database '%s'", self.database)
        except sqlite3.Error as e:
            logger.critical("Failed to connect to database '%s' : %s", self.database,e)
            raise e
        
        return self.connection


    def __exit__(self, exc_type, exc_val, traceback):
        logger.debug("Exiting context manager for '%s'. Finalising transaction...", self.database)
        if self.connection:
            if exc_type is not None:   
                logger.error("Transaction aborted due to error: %s - %s", exc_type, exc_val)

                logger.debug("Initialising rollback for '%s'", self.database)
                try:
                    self.connection.rollback()
                    logger.debug("Rollback successful for '%s'", self.database)
                except sqlite3.Error as e:
                    logger.critical("Failed to rollback transacion on '%s': - %s", self.database, e)
                    raise e

            else:
                logger.debug("No errors detected. Commiting transaction...")
                try:
                    self.connection.commit()
                    logger.debug("Transaction successfully committed to '%s'", self.database)
                except sqlite3.Error as e:
                    logger.critical("Failed to commit transaction to '%s': %s", self.database,e)
                    # attempt safety rollback if commit fails
                    try: 
                        self.connection.rollback()
                        logger.debug("Rollback executed following commit failure")
                    except sqlite3.Error as rollback_err:
                        logger.critical("Rollback also FAILED! %s", rollback_err)
                        raise e

                    raise e
                
            logger.debug("Closing connection to '%s'...", self.database)            
            try:
                self.connection.close()
                logger.debug("Connection to %s closed succesfully", self.database)
            except sqlite3.Error as e:
                logger.critical("Failed to close connection to database '%s': %s", self.database, e)
                raise e
            
        return False


def query_db(database: str, query: str, *args) -> DataFrame | None:
    """Execute a SQL statement or query against a SQLite database.

    Executes ``CREATE``, ``INSERT``, ``DELETE`` and ``DROP`` statements via a
    cursosr and returns ``None``. All other queries are executed with
    ``pandas.read_sql_query`` and returned as a ``DataFrame``. 

    Args:
        database (str): Path to the target SQLite database.
        query (str): SQL query or statement to execute.
        *args: Positional boundary parameters for SQL ``?`` placeholders,
        passed to ``cursor,execute`` or pandas.read_sql_query``.

    Returns: 
        Dataframe | None: Query results as  a ``DataFrame`` for read queries or 
        ``None`` for ``CREATE``, ``INSERT``, ``DELETE`` or ``DROP`` statements.

    Raises:
        pandas.error.DatabaseError: If reading query results fails.
        sqlit3.Error: If execuing the statements or managing the connection fails. 
        OSError: If accessing the datbase file fails.
    """
    logger.debug("executing query: \n %s", query)
    try:
        with SQLite3DatabaseConnection(database) as conn:
            if query.strip().upper().startswith(('CREATE', 'INSERT', 'DELETE', 'DROP')):
                cursor = conn.cursor()
                cursor.execute(query,args)
                return None
            
            return read_sql_query(query, conn, params=args if args else None)
    except errors.DatabaseError as e:
        logger.critical("Query failed on database '%s' for query %r:\n%s",database, query, e)
        raise
    except sqlite3.Error as e:
        logger.critical("Query failed on database '%s' for query %r:\n%s",database, query, e)
        raise
    except OSError as e:
        logger.critical("Query failed on database '%s' for query %r:\n%s",database, query, e)
        raise

def get_table_names(database: str) -> list:
    """Extracts tables names from database
    
    Args:
        database (str): Path to the databse of interest.

    Returns:
        table_names (list): a list of the names of table names found in the database.

    Raises:
        TypeError
        KeyError
        AttributeError
        pandas.error.DatabaseError: Propogated from ``query_db`` if reading query results fails.
        sqlit3.Error:  Propogated from ``query_db`` if execuing the statements or managing the connection fails. 
        OSError:  Propogated from ``query_db`` if accessing the datbase file fails.
    """
    logger.debug("Extracting table names from database '%s' ...", database)
    try:
        table_names = query_db(database, """SELECT tbl_name FROM sqlite_master WHERE type = 'table';""")['tbl_name'].tolist()
        logger.debug("Successfully extracted following %d tables from database '%s':\n%s", len(table_names), database, table_names)
        return table_names
    except TypeError as e:
        logger.critical("Failed to extract table names from database '%s':\n%s", database, e)
        raise 
    except KeyError as e:
        logger.critical("Failed to extract table names from database '%s':\n%s", database, e)
        raise
    except AttributeError as e:
        logger.critical("Failed to extract table names from database '%s':\n%s", database, e)
        raise 
##Smoke Test
# if __name__ == "__main__":
    # logger = logging.getLogger(__name__)
    # logging.basicConfig(level=logging.DEBUG)
    # temp_database = NamedTemporaryFile(suffix=".db", delete=False)
    # temp_database.close()
    # try:
    #     logger.debug("Quick Smoke Test...")
    #     with SQLite3DatabaseConnection(temp_database.name) as connection:
    #         cursor = connection.cursor()
    #         cursor.execute("""CREATE TABLE toys (
    #                             id INTEGER,
    #                             name TEXT,
    #                             price REAL,
    #                             type TEXT)""")
            
    #     toy = query_db(temp_database.name, "INSERT INTO toys VALUES('1', 'teddy bear', 6.89, 'infants')")
    #     table = get_table_names(temp_database.name)

    # except Exception as e:
    #     logger.critical("FAILED Smoke Test %s", e)

    # finally:
    #     path = Path(temp_database.name)
    #     if path.exists():
    #         path.unlink()


