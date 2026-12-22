# Cademycode ETL Pipeline

**Project Status: Active Developement (Work in Progress)**

## Description
Python-based Extract, Transform, Load (ETL) pipeline designed to ingest, clean, normalize, and validate raw educational data. 

**Why build this:** 
The raw educational data is messy. Contains string-formatted dates, mixed numeric text, nested JSON contact info, and broken foreign key relationships. This pipeline automates the data wrangling process to transform raw data tables into clean, structured, and analysis-ready formats while implementing structured error logging and exception testing.

## Features
- **Automated Type Coercion:** Safely converts string dates into datetimes and parses numeric fields into nullable integers (`Int64`) to prevent silent data corruption.
- **JSON String Unpacking:** Dynamically flattens nested JSON `contact_info` strings into distinct, queryable DataFrame columns.
- **Foreign Key Integrity Validation:** Cross-references student records against course and job reference tables, safely isolating and neutralizing orphaned IDs with `NA`.
- **Structured Error Handling & Logging:** Implements comprehensive `try/except` blocks with custom error escalation and detailed debugging logs.


## Technologies Used
- **Python:** Core programming language.
- **Pandas:** For vectorized data manipulation, cleaning, and nullable extension dtypes (`Int64`).
- **Shell script:** Runs the pipeline linking the source database, target database, database version logs and analytics CSV file.
- **Logging Module:** For tracking pipeline execution states and critical errors.
- **Git & GitHub:** For version control and project tracking.


## How to Use
1. Clone the repository:
   ```bash
   git clone [https://github.com/wala-ey/data-pipeline-portfolio-project.git](https://github.com/wala-ey/data-pipeline-portfolio-project.git)
   cd data-pipeline-portfolio-project
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/Scripts/activate
   ```
   *(On macOS/Linux, use `source .venv/bin/activate`.)*

3. Install the project and its dependencies (such as `pandas`) from `pyproject.toml`:
   ```bash
   pip install -e .
   ```

4. Run the test-gated pipeline script:
   ```bash
   bash scripts/run_cademycode_pipeline.sh
   ```

## Project Layout
```text
data-pipeline-portfolio-project
├── data/
│   ├── processed/          # SQLite DB and CSV outputs ready for 
│   └── raw/                # Source SQLite databases
├── logs/ 
│    ├──                  # Runtime logs and version history
├── notebooks/              # Exploratory analysis notebooks
├── scripts/
│   └── run_cademycode_pipeline.sh  # Shell wrapper to invoke the 
├── src/
│   └── pipeline/
│       ├── database_checker.py     # Checks DB schema/version 
│       ├── db_utilities.py         # Shared SQLite connection/query
│       ├── extractor.py            # Reads raw tables into memory
│       ├── loader.py               # Writes processed outputs to DB/CSV
│       ├── logger_config.py        # Configures handlers, formatters, and levels
│       ├── orchestrator.py         # Coordinates the ETL stages in order
│       └── transformer.py          # Cleans, validates, and derives features
└── tests/
      ├── test_database_checker.py 
      ├── test_db_utilities.py     
      ├── test_extractor.py        
      ├── test_loader.py           
      ├── test_orchestrator.py     
      └── test_transformer.py      


```
```mermaid
flowchart TD
   run_script["Bash gate: scripts/run_cademycode_pipeline.sh<br/>(runs unittest before src/run_pipeline.py)"] --> tests["Run health and unit checks<br/>(unittest suite)"]
   tests -- Fail --> tests_fail["Log error and exit<br/>(logs/pipeline.log)"]
   tests -- Success --> database_checker["Check database compatibility<br/>(Run 1: bootstrap baseline; Run 2+: vs. baseline & logs/db_version_log.json)"]
   database_checker -- Compatible --> updates{"Has there been an update?<br/>(new/changed source_db)"}
   database_checker -- Incompatible --> database_checker_f("Log error and abort<br/>(logs/pipeline.log)")
   updates -- Yes --> run_extract["Run extraction<br/>(db_utilities.py -> DataFrames)"]
   updates -- No --> updates_f("No update; log info and skip<br/>(logs/pipeline.log)")
   run_extract -- Fail --> run_extract_fail["Log error and exit<br/>(logs/pipeline.log)"]
   run_extract -- Success --> run_trans["Transform data<br/>(normalise, types, FK checks)"]
   run_trans -- Fail --> run_trans_fail["Log error and exit<br/>(logs/pipeline.log)"]
   run_trans -- Success --> run_load["Load into clean DB and analytics CSV<br/>(db_utilities.py context manager)"]
   run_load -- Fail --> run_load_f("Log error, roll back, and abort<br/>(logs/pipeline.log)")
   run_load -- Success --> end_process(["End"])

```
---

*Note: Parts of this README were drafted or edited with AI assistance and reviewed against the codebase.*