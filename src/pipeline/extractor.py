from pipeline.db_utilities import query_db, get_table_names
import logging
import pandas as pd



class Extract:
    """Takes the argument of a source database path and extracts the data from the
        tables in the source database into DataFrames
    """

    def __init__(self, source_db:str):
        self.source_db = source_db
        self.table_names = get_table_names(source_db)
        self.raw_tables: dict[str, pd.DataFrame] = {}
        self.logger = logging.getLogger(__name__)

        
    def return_raw_tables(self) -> dict[str, pd.DataFrame]:
        """Extract data from databse tables"""

        self.raw_tables = {}
        self.logger.debug("Extracting data from tables in source database '%s' to dataframes...", self.source_db)
        try:
            for table_name in self.table_names:
                self.raw_tables[table_name] = query_db(self.source_db, f'SELECT * FROM "{table_name}";')
            self.logger.debug("Successfully extracted data from tables in source database '%s'", self.source_db)
            return self
        except Exception as e:
            self.logger.critical("Failed to extract data from tables in source database '%s':\n    %s", self.source_db, e)
            raise
        
    
    def run_extraction(self) -> dict[str, pd.DataFrame]:
        """Orchestration of Extract methods"""
        self.logger.info("Extracting data from source database '%s'...", self.source_db)
        self.return_raw_tables()
        self.logger.info("Extraction Complete")

        return self.raw_tables

if __name__ == "__main__":
    logger = logging.getLogger(__name__)
    logging.basicConfig(level=logging.DEBUG)
    #quick test_run
    raw_tables = Extract("data/raw/cademycode.db").run_extraction()
    print(raw_tables)
    