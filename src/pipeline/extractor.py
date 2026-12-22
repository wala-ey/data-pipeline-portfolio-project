from .db_utilities import query_db, get_table_names
import logging
import pandas as pd
import sqlite3


logger = logging.getLogger(__name__)


class Extract:
    """Extract the tables from a database with the rows and columns as DataFrames.

    Attributes:
        source_db (str): Path to the database to be extracted       
        raw_tables (dict)[str, pd.DataFrame]: A dictionary containing the tables name and respective
            data in table as a dataframe. 
    """

    def __init__(self, source_db:str):
        """Initialise the extractor with the source database path
        Args:
            source_db (str): Path to the database to be extracted
        """
        self.source_db: str = source_db
        self.raw_tables: dict[str, pd.DataFrame] = {}
        
    def run_extraction(self) -> dict[str, pd.DataFrame]:
        """Extract data from database tables.
        
        Returns:
            dict[str, pd.DataFrame]: Mapping of table names to their extracted DataFrames.
        """
        table_names: list = get_table_names(self.source_db) 

        self.raw_tables = {}
        logger.debug("Extracting data from tables in source database '%s' to dataframes...", self.source_db)
        for table_name in table_names:
            self.raw_tables[table_name] = query_db(self.source_db, f'SELECT * FROM "{table_name}";')
        
        logger.debug("Extraction Complete\nSuccessfully extracted data from tables in source database '%s'", self.source_db)
        return self.raw_tables


# if __name__ == "__main__":
#from tempfile import NamedTemporaryFile
#from pathlib import Path
#from .db_utilities import SQLite3DatabaseConnection
#     logging.basicConfig(level=logging.DEBUG)

#     temp_source_db = NamedTemporaryFile(suffix=".db", delete=False)
#     temp_source_db.close()
    
#     try:
#         temp_source_db_tables = pd.DataFrame({"id": [1, 2, 3], "name":["Jack Smith", "Jill Long", "Bobby Turner"], "age":[34, 56, 17]})
#         with SQLite3DatabaseConnection(temp_source_db.name) as conn:
#             for table_name, df in temp_source_db_tables.items():
#                 df.to_sql(table_name, conn, if_exists='replace', index=False)
#         Extract(temp_source_db.name).run_extraction()
#     finally:
#         path = Path(temp_source_db.name)
#         if path.exists():
#             path.unlink()