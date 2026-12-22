import pandas as pd
import logging
import json 
import datetime

logger = logging.getLogger(__name__)

class Transform:
    """Transform raw source DataFrames into normalised staging DataFrames.

    Attributes:
        raw_tables (dict): Mapping of table names to raw input DataFrames.
        staged_tables (dict[str, pd.DataFrame]): Mapping of table names to
            transformed DataFrames.
        cademycode_students (pd.DataFrame | None): Isolated students DataFrame
            during transformation steps, or ``None`` before isolation.
    """

    def __init__(self, raw_tables: dict):
        """Initialize the transformer with raw table DataFrames.

        Args:
            raw_tables (dict): Mapping of table names to raw DataFrames.
        """
        self.raw_tables = raw_tables
        self.staged_tables: dict[str, pd.DataFrame] = {}
        self.cademycode_students: pd.DataFrame | None = None

    def isolate_tables(self):
        """Attach each raw table DataFrame as an attribute on ``self``.

        Returns:
            Transform: ``self`` for method chaining.
        """
        logger.debug("Isolating table dataframes from dictionary for cleaning, wrangling and normalisation")
        try:
            for table, df in self.raw_tables.items():
                setattr(self, table, df)
            logger.debug("Successfully isolated tabbles and dataframes")
        except (AttributeError, TypeError) as e:
            logger.critical("Failed to isolate tables dataframes from raw_tables '%s':\n    %s", self.raw_tables.keys() if isinstance(self.raw_tables, dict) else type(self.raw_tables).__name__, e)
            raise

        return self

    def drop_null_and_duplicates(self):
        """Remove duplicate rows from each DataFrame in ``raw_tables`` in place."""
        logger.debug("Overwriting dataframes with cleaned data...")

        for table_name in self.raw_tables:
            self.raw_tables[table_name] = self.raw_tables[table_name].dropna(how='all').drop_duplicates(ignore_index=True)
        logger.debug("Dropped all duplicate rows from all dataframes")


    def calculate_time_spent(self):
        """Convert string ``time_spent_hrs`` to nullable integer ``time_spent_mins``.

        Returns:
            Transform: ``self`` for method chaining.
        """
        logger.debug("Transforming string hours to integer minutes")
        try:
            #time_spend_hrs to to minutes and save as integer to improve clarity and reduce RAM usage
            self.cademycode_students["time_spent_mins"] = (pd.to_numeric(self.cademycode_students["time_spent_hrs"], errors='coerce') * 60).round().astype('Int64')
            logger.debug("Successfully converted 'time_spent_hrs' string values to integer minutes in 'time_spent_mins'")
                   
            del self.cademycode_students["time_spent_hrs"]
            logger.debug("Deleted old formated 'time_spend_hrs' column")
        except (TypeError, KeyError) as e:
            logger.warning("Failed to convert 'time_spent_hrs' string values to integer minutes in 'time_spent_mins':\n    %s", e)
            raise            
        except KeyError as e:
            logger.warning("Failed to convert 'time_spent_hrs' string values to integer minutes in 'time_spent_mins':\n    %s", e)
            raise
    
        
        return self

    def parse_dob(self):
        """Parse ``dob`` strings into datetimes, coercing invalid dates to ``NaT``.

        Returns:
            Transform: ``self`` for method chaining.
        """
        try:
            self.cademycode_students['dob'] = pd.to_datetime(self.cademycode_students['dob'], format="%Y-%m-%d", errors='coerce').dt.date
        except TypeError as e:
            logger.critical("Failed to set 'dob' datatype to datetime:\n    %s", e)
            raise 
        except KeyError as e:
            logger.error("Failed to set 'dob' datatype to datetime:\n    %s", e)
            raise 
        return self

    def parse_numeric_feilds(self):
        """Parse numeric string columns into nullable ``Int64`` values.

        Returns:
            Transform: ``self`` for method chaining.
        """
        try:
            self.cademycode_students[ "num_course_taken"] = pd.to_numeric(self.cademycode_students["num_course_taken"], errors='coerce').astype('Int64')
            logger.debug(f"Datatypes of { "num_course_taken"} column set to {self.cademycode_students[ "num_course_taken"].dtype}")
        except KeyError as e:
            logger.critical("Failed to change datatype for the columns :\n%s \n    %s",  "num_course_taken", e)
            raise
        
        return self
    
    def parse_contact_info(self):
        """Expand JSON-formatted ``contact_info`` strings into separate columns.

        Returns:
            Transform: ``self`` for method chaining.
        """
        #split the json contact_info into distinct columns 
        logger.debug("Parsing JSON strings into disitinct columns")
        def safe_json_loading(val):
            """Parse a JSON string into a dict, returning ``{}`` on failure.

            Args:
                val (str): Candidate JSON string.

            Returns:
                dict: Parsed JSON object, or an empty dict if decoding fails.
            """
            try:
                loaded = json.loads(val)
                isinstance(loaded, dict)

                return loaded

            except (json.JSONDecodeError, TypeError) as e:
                
                return {} #return empty dict
        try:
            new_contact_info = self.cademycode_students['contact_info'].apply(safe_json_loading)
            logger.debug("Successfully parsed contact_info JSON strings into dictionary objects")

        except KeyError as e:
            logger.warning("Failed to parse contact_info JSON strings into dictionaries:\n    %s", e)
            raise
        try:
            new_contact_info_df = pd.json_normalize(new_contact_info)
            self.cademycode_students = pd.concat([self.cademycode_students.drop(columns=["contact_info"]), new_contact_info_df], axis=1)
            logger.debug("Successfully unpacked 'contact_info' dictionary keys into distinct columns")
        except KeyError as e:
            logger.warning("Failed to unpack 'contact_info' dictionary keys into distinct columns:\n    %s", e)
            raise


    def validate_fk_values(self):
        """Replace invalid foreign key values in ``cademycode_students`` with ``pd.NA``.

        Returns:
            Transform: ``self`` for method chaining.
        """
        logger.debug("Ensuring all foregin keys are valid")
        try:
            valid_job_ids = set(self.cademycode_student_jobs["job_id"])
            invalid_job_ids_mask = (
                ~self.cademycode_students["job_id"].isin(valid_job_ids)
                & self.cademycode_students["job_id"].notna()
            )
            self.cademycode_students.loc[invalid_job_ids_mask, "job_id"] = pd.NA
            if invalid_job_ids_mask.sum() > 0:
                logger.debug("Relpaced %d invalid job_ids with NA", invalid_job_ids_mask.sum())

        except KeyError as e:
            logger.error("Failed to ensure all entries in foreign key column 'job_id' are valid:\n    %s", e)
        try:
            valid_course_ids = set(self.cademycode_courses["career_path_id"])
            invalid_course_ids_mask = (
                ~self.cademycode_students["current_career_path_id"].isin(valid_course_ids) 
                & self.cademycode_students["current_career_path_id"].notna()
            )

            self.cademycode_students.loc[invalid_course_ids_mask, "current_career_path_id"] = pd.NA
            if invalid_course_ids_mask.sum() > 0:
                logger.debug("Replaced %d invalid current_career_path_id with NA", invalid_course_ids_mask.sum())
        except Exception as e:
            logger.error("Failed to ensure all entries in foreign key column 'current_career_path_id' are valid:\n    %s", e)
            raise
        return self

    def normalise_name_to_first_and_last(self):
        """Split ``name`` in ``cademycode_students`` into ``first_name`` and ``last_name``."""
        logger.debug("Splitting full name...")
        try: 
            split_names = self.cademycode_students["name"].str.strip().str.split(" ", n=1, expand=True)
            del self.cademycode_students["name"]

            self.cademycode_students.insert(1, "first_name", split_names[0])
            self.cademycode_students.insert(2, "last_name", split_names[1])
            logger.debug("'name' column normalise into 'first_name' and 'last_name' columns")
        except (TypeError, ValueError, KeyError) as e:
            logger.critical("Failed to normalise 'name' column into 'first_name' and 'last_name' columns:\n%s", e)
            raise

    def return_staged_tables(self):
        """Populate and return ``staged_tables`` from attributes on ``self``.

        Returns:
            dict[str, pd.DataFrame]: Mapping of table names to staged DataFrames.
        """
        logger.debug("")
        try:
            for table_name in self.raw_tables.keys():
                self.staged_tables[table_name] = getattr(self, table_name)
            logger.debug("Successfully set staged_tables")
        except KeyError as e:
            logger.critical("Failed to set staged_tables:\n    %s", e)
            raise
        return self.staged_tables


    def run_transformation(self):
        """Run all transformation steps and return the staged DataFrames.

        Returns:
            dict[str, pd.DataFrame]: Mapping of table names to transformed DataFrames.
        """
        logger.info("Transforming data...")
        self.isolate_tables()
        self.drop_null_and_duplicates()
        self.calculate_time_spent()
        self.parse_dob()
        self.parse_numeric_feilds()
        self.parse_contact_info()
        self.validate_fk_values()
        self.normalise_name_to_first_and_last()
        self.return_staged_tables()
        logger.info("Transformation complete")

        return self.staged_tables

if __name__ == "__main__":
    logger = logging.getLogger(__name__)
    logging.basicConfig(level=logging.DEBUG, format="[%(levelname)s , %(message)s, %(lineno)d]")
    #quick test run
    raw_tables = {
            'cademycode_students': pd.DataFrame({
                'uuid': [1,2,3],
                'name': ['John Doe', 'Mary-Sue Smith', 'Jake the Snake'],
                'dob': ['1999-01-01', '2000-12-30', 'i_wasn\'t_born_yesterday'],
                'sex': ['Male', 'Female', 'Snake'],
                'contact_info': [
                    '{"mailing_address":"123 Main Street, Anywhere, Somewhere, 4567","email":"john.doe@example.com"}',
                    '{"mailing_address":"456 Elm Street, Springfield, IL, 62701","email":"sue@example.com"}',
                    'The Amazon'
                    ],
                'job_id': ['1','2','hss'],
                'num_course_taken': ['1', '2', 'hss'],
                'current_career_path_id': ['1', '2', 'hss'],
                'time_spent_hrs': ['140.3', '260', 'asleep'],
            }),
            'cademycode_courses': pd.DataFrame({
                'career_path_id': ['1', '2' ,'3'],
                'career_path_name': ['data scientist', 'ux/ui designer', 'iOS developer'],
                'hours_to_complete': ['20', '25', '30']
                }),
            'cademycode_student_jobs': pd.DataFrame({
                'job_id': ['1', '2' ,'3'], 
                'job_category': ['software engineer', 'financial services', 'creative'],
                'avg_salary': ['65000', '70000', '60000']
                })
        }
        
    processed_tables = Transform(raw_tables).run_transformation()
    print(processed_tables)