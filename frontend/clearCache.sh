#!/bin/bash

rm -rf __pycache__ 
rm -rf .cache
rm -rf ~/.cache
rm /tmp/start_retro-ipod-spotify-client_debug.log
rm /tmp/retro_ipod_spotify_client.log
rm token_cache.json
redis-cli flushall
redis-cli flushdb
