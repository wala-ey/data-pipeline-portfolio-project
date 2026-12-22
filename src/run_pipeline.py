import argparse
from pipeline.orchestrator import Orchestrate
from pipeline.logger_config import setup_pipeline_log

def parse_args() -> argparse.Namespace:
    """Parse and return command-line arguments for the ETL pipeline runner.

    Returns:
        argparse.Namespace: Parsed CLI arguments containgn paths for the 
        source databse, target database, databse version log file and analytis CSV file.
    """
    parser = argparse.ArgumentParser(description="Run ETL pipeline.")
    parser.add_argument('--source_db', required=True, type=str, help='Path to the source database containing raw data')
    parser.add_argument('--target_db', required=True, type=str, help='Path to the target database for cleaned data.')
    parser.add_argument('--csv_file_path', required=True, type=str, help='Path the output CSV file for analytics.')
    parser.add_argument('--db_version_logs', type=str, help=' Path to the JSON log file tracking databse versions.')
    return parser.parse_args()
def main() -> None:
    """ Instantiate and execut ethe ETL pipeline using parsed CLI arguments.
    """
    args = parse_args()
    pipeline = Orchestrate(
        source_db=args.source_db,
        target_db=args.target_db,
        csv_file_path=args.csv_file_path,
        db_version_logs=args.db_version_logs,
    )
    pipeline.run_orchestration()

if __name__ == "__main__":
    setup_pipeline_log()
    main()