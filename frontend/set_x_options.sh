#!/bin/bash
exec > /tmp/set_x_optons.log 2>&1

# Set DISPLAY variable to point to the correct display
export DISPLAY=:0

# Wait for the display server to be fully ready
until xset q &>/dev/null; do
  echo 'waiting'  
  sleep 1
done

# Now apply the xset commands
xset s off -dpms b off
