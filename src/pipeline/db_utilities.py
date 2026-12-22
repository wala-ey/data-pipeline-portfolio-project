from tempfile import NamedTemporaryFile
import sqlite3 
import logging
from pandas import read_sql_query, errors, DataFrame
from pathlib import Path

logger = logging.getLogger(__name__)


class SQLite3DatabaseConnection():
    """Manage a SQLite3 database connection, transaction lifecycle, and cleanup.

    Opens a connection on entry, commits when exiting without errors, rolls back
    when an exception occurs or commit fails, and closes the connection on exit
    without suppressing exceptions.

    Attributes:
        database (Path): Resolved filesystem path to the SQLite database.
        connection (sqlite3.Connection | None): Active SQLite connection, or
            ``None`` before entry or after failure.
    """

    def __init__(self, database):
        """Initialize the context manager with a target database path.

        Args:
            database (str | Path): Path to the SQLite database file.
        """
        self.database = Path(database).resolve()
        self.connection: sqlite3.Connection | None = None

    def __enter__(self):
        """Open and return a SQLite database connection.

        Returns:
            sqlite3.Connection: Active connection to ``self.database``.

        Raises:
            sqlite3.Error: If connecting to the database fails.
        """
        logger.debug("Connecting to database '%s'...", self.database)
        try:
            self.connection = sqlite3.connect(self.database)
            if self.database.exists():
                logger.debug("Successfully connected to existing database '%s'", self.database)
            else:
                logger.debug("Successfully connected to new database '%s'", self.database)
        except sqlite3.Error as e:
            logger.critical("Failed to connect to database '%s' : %s", self.database,e)
            raise 
        
        return self.connection


    def __exit__(self, exc_type, exc_val, traceback):
        """Commit or roll back the transaction and close the database connection.

        Args:
            exc_type (type[BaseException] | None): Exception class raised in the
                ``with`` block, or ``None`` if no exception occurred.
            exc_val (BaseException | None): Exception instance raised in the
                ``with`` block, or ``None``.
            traceback (TracebackType | None): Traceback object associated with
                ``exc_val``, or ``None``.

        Returns:
            bool: ``False`` so any active exception propagates out of the block.

        Raises:
            sqlite3.Error: If rolling back, committing, or closing the
                connection fails.
        """
        logger.debug("Exiting context manager for '%s'. Finalising transaction...", self.database)
        if self.connection:
            if exc_type is not None:   
                logger.error("Transaction aborted due to error: %s - %s", exc_type, exc_val)

                logger.debug("Initialising rollback for '%s'", self.database)
                try:
                    self.connection.rollback()
                    logger.debug("Rollback successful for '%s'", self.database)
                except sqlite3.Error as e:
                    logger.critical("Failed to rollback transaction on '%s': - %s", self.database, e)
                    raise 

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
                        raise 

                    raise 
                
            logger.debug("Closing connection to '%s'...", self.database)            
            try:
                self.connection.close()
                logger.debug("Connection to %s closed succesfully", self.database)
            except sqlite3.Error as e:
                logger.critical("Failed to close connection to database '%s': %s", self.database, e)
                raise 
            
        return False


def query_db(database: str, query: str, *args) -> DataFrame | None:
    """Execute a SQL statement or query against a SQLite database.

    Executes ``CREATE``, ``INSERT``, ``DELETE``, and ``DROP`` statements via a
    cursor and returns ``None``. All other queries are executed with
    ``pandas.read_sql_query`` and returned as a ``DataFrame``.

    Args:
        database (str): Path to the target SQLite database.
        query (str): SQL query or statement to execute.
        *args: Positional parameters for SQL ``?`` placeholders, passed to
            ``cursor.execute`` or ``pandas.read_sql_query``.

    Returns:
        DataFrame | None: Query results as a ``DataFrame`` for read queries, or
            ``None`` for ``CREATE``, ``INSERT``, ``DELETE``, or ``DROP`` statements.

    Raises:
        pandas.errors.DatabaseError: If reading query results fails.
        sqlite3.Error: If executing the statement or managing the connection fails.
        OSError: If accessing the database file fails.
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
    """Extract table names from a SQLite database.

    Args:
        database (str): Path to the database of interest.

    Returns:
        list: Names of tables found in the database.

    Raises:
        TypeError: If the query result cannot be indexed or converted to a list.
        KeyError: If the ``"tbl_name"`` column is missing from the result.
        AttributeError: If the query result does not support ``.tolist()``.
        pandas.errors.DatabaseError: Propagated from ``query_db`` if reading
            query results fails.
        sqlite3.Error: Propagated from ``query_db`` if executing the query or
            managing the connection fails.
        OSError: Propagated from ``query_db`` if accessing the database file fails.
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