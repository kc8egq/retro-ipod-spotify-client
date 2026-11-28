#!/bin/bash
# Redirect all output to a log file
exec > /tmp/start_retro-ipod-spotify-client_debug.log 2>&1
echo "Script started at $(date)"
CLIENT_PATH="/home/kennethsebastian/retro-ipod-spotify-client"
cd $CLIENT_PATH

echo "Activating virtual environment..."
source /home/kennethsebastian/env/bin/activate

echo "Test clickwheel"
$CLIENT_PATH/clickwheel/click &
echo "End test"

echo "Running spotifypod.py for authentication..."

python3 -u $CLIENT_PATH/softbeardIpod_app.py &

echo "Script finished."