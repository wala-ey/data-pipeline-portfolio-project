# Assessing the task
To undeerstand what needed to happen to the data I used Jupyter No0teebook tto get a feel for the data, what was missing how many tabkle there where, what kinds data it was. I found that therre were duplicate rows, empty cells, and datatypes were strings, a column had a JSON format.

I decided to go eith an object orented appract as this allowed me to break down the ETL pipeline intop iuts three main components Extraction Transformation Loading. 
I started off the Extraction class




# Database Uttilities
I decided to create my own contect manager to ensure that all connections were closed adnn actiosn were commited and to make the script more readable. Alsoo to  add a  Safety net if something went wrong while working with the dtabase it cancel transactions and rollnback. 
I noticeed that I needed conect to the ddatabase frequuenly more specifically accesing the table names and qurying so i made helper funcitons for themm respectively. 

# Incoming Database Check
To ensure that the claen databse doesnt get corrupted and the poiepline doesn't break any dtabase that wil pass trhriuggh fuirst goes threough a schekc to see eif it firts the scema of the ifrs tdatabase uploaded , it also logs to a database version log json to see what the source_db path is (the uncleaned data source). the data at which it was uploaded , and ht echange in rows, added or deleted.  So you can track when changes whehre made to the  clean database. 

# Extraction
I started off with multiple methods such as the ``qury_db`` and the  ``get_table_names`` that now sit in ``db_utilities.py`` . It now imports those hhelper functions and the class initialises the source_db to connect oto the database and extract the tables. It checks the database ot ssee what  tables exist then   loops over the list of those tables and extracts them as ``DataFrame``s. The product is a dictionary containing the table names and their respective data in the format of a ``DataFrame``.

# Transofrmation
After exploring with Jupter notebook I mmade the decision to norrmaliser the ocntact info so that the emails can be accesd fpr example for  amilin list likewise the address . the names were also normalised thius can be used for perosonalised messages rather than the full name . the dateof birth was sent to a date object alsong with number sset aass integers so that thehya re realdily able  to have functions pperformed on them eg avg study time. The foregn keys were vslidated so thewy can be joined in a view wihtout creating null rows. The product is a dictionary with the table names and the respected cleaned dataframes. Some of the transformation are overenngineered of the dataset but iI tired to imagine if the same schma came in but with messier data, such has nulll rows and invlalid foreign keys 


# Loading
The c;leaned dataframes are loaded to a database were all future updates are added top so there is a central source of info. same ogoes sofr the csv, on updateds the csv is also updated . the csv contains sa qview tatn joinwed the tables vis foriegn and primary key pairing.

# Testing
Most of my methods that touch the dat ahave a test to ensure that the data is handled correctly before the actaual data goes through the database. The ``db_utilities.py`` fucntions and context manager test for succesful manipulation and error handling, other methods reliant on them dont have exception hanfling as it is already dealth with hfuirther up . But all tests ensure the data is manipouilated a sintended and any errors are raised. 

# Running the ETL pipeline
For the pipeline to actuallly run with files it uses a bahs script that first calls the trests to check they all pass only then i f ev ery test is passed cnan the pipeline run. It calls ``run~_pipeline.py`` to set the arguuments. this allows the only thign to be edited the bash scirpt so using it doesnt breakthe actual logic itr parses the argeuments from ther script into the orchestroor so that the test cna run first then thriought this barier th=it will run the irchestrauion ie the pipeline will run, your not touhcuing the code itself acidentilally touching somehtin . its ensiuure the source ofo the data isnt the same as a source that has e already been run to be efficient.