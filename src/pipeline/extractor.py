from src.pipeline.db_utilities import query_db, get_table_names, SQLite3DatabaseConnection
import logging
import pandas as pd
from tempfile import NamedTemporaryFile
from pathlib import Path



logger = logging.getLogger(__name__)


class Extract:
    """Takes the argument of a source database path and extracts the data from the
        tables in the source database into DataFrames
    """

    def __init__(self, source_db:str):
        self.source_db = source_db
        self.table_names = get_table_names(source_db)
        self.raw_tables: dict[str, pd.DataFrame] = {}
        
    def run_extraction(self) -> dict[str, pd.DataFrame]:
        """Extract data from databse tables"""

        self.raw_tables = {}
        logger.debug("Extracting data from tables in source database '%s' to dataframes...", self.source_db)
        try:
            for table_name in self.table_names:
                self.raw_tables[table_name] = query_db(self.source_db, f'SELECT * FROM "{table_name}";')
            logger.debug("Extraction Complete\nSuccessfully extracted data from tables in source database '%s'", self.source_db)
            return self.raw_tables
        except Exception as e:
            logger.critical("Failed to extract data from tables in source database '%s':\n    %s", self.source_db, e)
            raise
        


if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)

    temp_source_db = NamedTemporaryFile(suffix=".db", delete=False)
    temp_source_db.close()
    
    try:
        temp_source_db_tables = pd.DataFrame({"id": [1, 2, 3], "name":["Jack Smith", "Jill Long", "Bobby Turner"], "age":[34, 56, 17]})
        with SQLite3DatabaseConnection(temp_source_db.name) as conn:
            for table_name, df in temp_source_db_tables.items():
                df.to_sql(table_name, conn, if_exists='replace', index=False)
        Extract(temp_source_db.name).run_extraction()
    finally:
        path = Path(temp_source_db.name)
        if path.exists():
            path.unlink()