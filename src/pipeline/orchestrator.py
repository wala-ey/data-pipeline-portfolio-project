import logging
import logger_config 
from extractor import Extract
from transformer import Transform
from loader import Load
from database_checker import IncomingDatabaseCheck

class ETLPipeline:
    def __init__(self, source_db:str, target_db:str, csv_file_path:str):
        self.source_db = source_db
        self.target_db = target_db
        self.csv_file_path = csv_file_path
        self.logger = logging.getLogger(__name__)
    
    def orchestrate(self):
        self.logger.info("Starting ETL Pipeline Execution...")
        try:
            if IncomingDatabaseCheck(self.source_db):
                raw_tables = Extract(self.source_db).run_extraction()
                staged_tables = Transform(raw_tables).run_transformation()
                Load(staged_tables, self.target_db, self.csv_file_path).run_load()
                self.logger.info("Successfully executed ETL Pipeline")
                
        except Exception as e:
            self.logger.critical("Failed to run ETL Pipeline:\n    %s", e)
        
if __name__ == "__main__":
    logger_config.setup_pipeline_log()
    pipeline =  ETLPipeline(
        source_db="data/raw/cademycode.db",
        target_db="data/processed/analysis_cademycode.db",
        csv_file_path="data/processed/csv_for_analysis_cademycode.csv",
        updated_db=None
        )
    pipeline.orchestrate()