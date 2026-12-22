# Cademycode ETL Pipeline

**Status:** Complete

An object-oriented Python ETL pipeline (`Extraction`, `Transformer`, `Loader`, and `Orchestrator`) that pulls raw educational data from SQLite, cleans and normalises it, validates foreign keys, and writes to a central SQLite database plus a joined analytics CSV. For full design notes, see `writeup.md`.

## Why I built it
The raw data is messy—duplicate rows, empty cells, string-typed columns, JSON contact info, and broken foreign key links. Doing it by hand in a notebook wasn't repeatable, so I wanted a test-gated pipeline with schema checks and logs before anything touches the clean store.

## Key features
- **Type coercion & normalisation:** Converts dates of birth to date objects, casts numeric fields (like study time) to integers, and normalises contact info and names.
- **JSON unpacking & FK checks:** Flattens JSON `contact_info` and validates foreign keys so joined views don't fill up with junk null rows.
- **Schema gate & version log:** Run 1 bootstraps the baseline; Run 2+ checks compatibility and records `source_db`, upload dates, and row deltas in `logs/db_version_log.json`.
- **Boundary error handling & logging:** `db_utilities.py` centralises the context manager (commit/rollback/close) and query helpers, with `logging` to `logs/pipeline.log`.

## Tech stack
- Python (`pyproject.toml` editable install), Pandas, SQLite (`db_utilities.py`), Bash (`scripts/run_cademycode_pipeline.sh`), `argparse`, `logging`, `unittest`.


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
## Architecture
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

## Verification (without raw data)
Raw source data is excluded via `.gitignore`. Reviewers can verify the build via the `unittest` suite, the Mermaid flow above, and redacted snippets from `logs/pipeline.log` and `logs/db_version_log.json`. 

*Note: Parts of this README were drafted or edited with AI assistance and reviewed against the codebase.*