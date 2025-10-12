#!/bin/bash

# Redirect all output to a log file
exec > /tmp/start_retro-ipod-spotify-client_debug.log 2>&1
echo "Script started at $(date)"
# Set environment variables here to ensure they are propagated
export SPOTIPY_CLIENT_ID='someClientId'
export SPOTIPY_CLIENT_SECRET='someSuperSecret'
export SPOTIPY_REDIRECT_URI='http://127.0.0.1:5555/callback'
# Change to the frontend directory
cd /home/kennethsebastian/retro-ipod-spotify-client/frontend/

echo "Activating virtual environment..."
source /home/kennethsebastian/env/bin/activate

echo "Running spotifypod.py for authentication..."
# Run the frontend script in the foreground. Wait for it to exit before continuing.
python3 -u /mnt/sharedRetroIpod/workspace/retro-ipod-spotify-client/frontend/spotifypod.py

# Check if the frontend script exited successfully
if [ $? -eq 0 ]; then
  echo "spotifypod.py finished successfully. Running clickwheel script..."
  # Change to the clickwheel directory
  /mnt/sharedRetroIpod/workspace/retro-ipod-spotify-client/clickwheel/click
else
  echo "spotifypod.py failed to run. Check the log for details."
fi

echo "Script finished."
