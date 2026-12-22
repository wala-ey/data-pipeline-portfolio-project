#!/usr/bin/env bash
echo "Setting up tests..."

SOURCE_DB="data/raw/cademycode.db"
TARGET_DB="data/processed/clean_cademycode.db"
CSV_FILE_PATH="data/processed/cademycode_analytics.csv"
DB_VERSION_LOGS="logs/db_version_log.json"
# check if log file exists, and if its empty or not



if python -m unittest discover -s tests -v; then 
    python src/run_pipeline.py \
        --source_db "$SOURCE_DB" \
        --target_db "$TARGET_DB" \
        --csv_file_path "$CSV_FILE_PATH" \
        --db_version_logs "$DB_VERSION_LOGS"
#take the valua as arguments for th argparse thin g in the python run#_pipepline scrip 
fi



