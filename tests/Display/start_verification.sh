#!/bin/bash

# Send all output from this script to a debug log
# This will capture any failures during virtual environment activation
exec > /tmp/start_start_verificationdebug.log 2>&1


echo "Script started at $(date)"

# Set the DISPLAY environment variable
#export DISPLAY=:0

# Change to the application's directory
cd /home/kennethsebastian/workspace/python

echo "Activating virtual environment..."
source /home/kennethsebastian/env/bin/activate

echo "Running Test.py..."
python3 -u verification.py

echo "Script finished."
