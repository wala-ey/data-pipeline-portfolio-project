# Assessing the task
To understand what needed to happen to the data I used Jupyter Notebook to get a feel for the data, what was missing, how many tables there were, and what kinds of data it was. I found that there were duplicate rows, empty cells, datatypes stored as strings, and a column that had a JSON format.

I decided to go with an object-oriented approach as this allowed me to break down the ETL pipeline into its three main components: Extraction, Transformation, and Loading. I started off with the `Extraction` class and built out the rest around it (`Transformer`, `Loader`, and an `Orchestrator` to tie them together), alongside `pyproject.toml` so the whole thing installs cleanly as a package rather than a pile of loose scripts. Because the dataset is small enough to handle locally, I stuck with Pandas and SQLite instead of overcomplicating it with something like Apache Spark.

# Database Utilities
I decided to create my own context manager to ensure that all connections were closed, actions were committed, and to make the script more readable. Also to add a safety net so if something went wrong while working with the database it would cancel transactions and roll back. I noticed that I needed to connect to the database frequently, more specifically accessing the table names and querying so I made helper functions for them respectively in `db_utilities.py`.

# Incoming Database Check
To ensure that the clean database doesn't get corrupted and the pipeline doesn't break, any database that passes through first goes through a check to see if it fits the schema of the first database uploaded. It also logs to `logs/db_version_log.json` to see what the `source_db` path is (the uncleaned data source), the date at which it was uploaded, and the change in rows (added or deleted), so you can track when changes were made to the clean database.

# Extraction
I started off with multiple methods such as `query_db` and `get_table_names` that now sit in `db_utilities.py`. It now imports those helper functions, and the class initialises `source_db` to connect to the database and extract the tables. It checks the database to see what tables exist, then loops over the list of those tables and extracts them as `DataFrame`s. The output i sa dictionary containing the table names and their respective data in the format of a `DataFrame`.

# Transformation
After exploring with Jupyter Notebook, I made the decision to normalise the contact info so that the emails can be accessed (for example, for a mailing list) and likewise the address. The names were also normalised — this can be used for personalised messages rather than the full name. The date of birth was converted to a date object along with numbers set as integers so that they are readily able to have functions performed on them, e.g. average study time. The foreign keys were validated so they can be joined in a view without creating null rows. The output is a dictionary with the table names and the respective cleaned `DataFrame`s. Some of the transformations are over-engineered for the dataset, but I tried to imagine if the same schema came in with messier data, such as null rows and invalid foreign keys.

# Loading
The cleaned `DataFrame`s are loaded to a SQLite database where all future updates are added so there is a central source of info. Same goes for the CSV, on updates the CSV is also updated. The CSV contains a view that joined the tables via foreign and primary key pairing.

# Testing
Most of my methods that touch the data have a `unittest` test to ensure that the data is handled correctly before the actual data goes through the database. The `db_utilities.py` functions and context manager test for successful manipulation and error handling; other methods reliant on them don't have exception handling as it is already dealt with further up. All tests ensure the data is manipulated as intended and any errors are raised properly.

# Running the ETL pipeline
For the pipeline to actually run with files, it uses a Bash script (`scripts/run_cademycode_pipeline.sh`) that first calls the tests to check they all pass, only then (if every test is passed) can the pipeline run. It calls `src/run_pipeline.py` to set the arguments using `argparse`. This allows the only thing to be edited to be the Bash script, so using it doesn't break the actual logic. It parses the arguments from the script into the orchestrator so that the tests run first, and only through this barrier will the orchestration (i.e. the pipeline) run — you're not touching the code itself and accidentally breaking something. It also uses `logging` (writing to `logs/pipeline.log`) to track runs, and ensures the source of the data isn't the same as a source that has already been run to keep it efficient.