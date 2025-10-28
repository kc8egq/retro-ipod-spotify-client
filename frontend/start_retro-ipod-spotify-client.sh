#!/bin/bash
# Redirect all output to a log file
exec > /tmp/start_retro-ipod-spotify-client_debug.log 2>&1
echo "Script started at $(date)"
# Set environment variables here to ensure they are propagated
export SPOTIPY_CLIENT_ID='584ba04bf2104c1b85727f4a59dadbe3'
export SPOTIPY_CLIENT_SECRET='678656228e7a4efb867d6c9f7581f127'
export SPOTIPY_REDIRECT_URI='http://127.0.0.1:9090/callback'
#CLIENT_PATH="/home/kennethsebastian/retro-ipod-spotify-client"
CLIENT_PATH="/Users/kennethsebastian/Documents/workspace/retro-ipod-spotify-client"
# Change to the frontend directory
#cd $CLIENT_PATH/frontend/
cd /Users/kennethsebastian/Documents/workspace/retro-ipod-spotify-client/frontend/

echo "Activating virtual environment..."
#source /home/kennethsebastian/env/bin/activate
source /Users/kennethsebastian/venv/bin/activate
#echo "Test clickwheel"
#$CLIENT_PATH/clickwheel/click &
#echo "End test"

echo "Running spotifypod.py for authentication..."
# Run the frontend script in the foreground. Wait for it to exit before continuing.
python3 -u /Users/kennethsebastian/Documents/workspace/retro-ipod-spotify-client/frontend/spotifypod.py &
           
#python3 -u /Users/kennethsebastian/Documents/workspace/retro-ipod-spotify-client/frontend/spotify_client.py &

# Check if the frontend script exited successfully
#if [ $? -eq 0 ]; then
  #echo "spotifypod.py finished successfully. Running clickwheel script..."
  # Change to the clickwheel directory
  #$CLIENT_PATH/clickwheel/click
#else
  #echo "spotifypod.py failed to run. Check the log for details."
#fi

echo "Script finished."
