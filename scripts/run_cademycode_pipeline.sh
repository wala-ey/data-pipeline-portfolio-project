#!/bin/bash
echo "Setting up tests..."

if python -m unittest tests/
    then 
        echo "Running ETL pipeline"
        python src/pipeline/orchestrator
        echo "Analytics Database updated, CSV file updated"
else:
    echo "Something went wrong"
        



