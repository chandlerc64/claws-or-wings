#!/bin/sh
# rec.sh "<window title>" <seconds> <out.mp4> [fps]
# Records one window (e.g. "Steal A Halloween Egg - Roblox Studio") losslessly-ish for later editing with clip.js.
# List window titles: powershell "Get-Process | ? MainWindowTitle | select -Expand MainWindowTitle"
FPS=${4:-60}
ffmpeg -y -loglevel error -f gdigrab -framerate "$FPS" -i "title=$1" -t "$2" \
  -vf "crop=trunc(iw/2)*2:trunc(ih/2)*2" -c:v libx264 -preset veryfast -crf 16 -pix_fmt yuv420p "$3"
