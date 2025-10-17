#!/bin/bash

# Send all output from this script to a debug log
# This will capture any failures during virtual environment activation
exec > /tmp/start_ken_debug.log 2>&1


echo "Script started at $(date)"

# Set the DISPLAY environment variable
export DISPLAY=:0

# Change to the application's directory
cd /home/kennethsebastian/workspace/python

echo "Activating virtual environment..."
source /home/kennethsebastian/env/bin/activate

echo "Running KenIsGreat.py..."
python3 -u KenIsGreat8.py

echo "Script finished."
