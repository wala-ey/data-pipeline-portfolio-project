#!/bin/bash
echo "Running ETL pipeline, setting up tests"

if python -m unittest tests/
    then 
        python src/pipeline/orchestrator

        
else
 #do nothing


