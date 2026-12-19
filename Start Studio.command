#!/bin/bash
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
for tool in python3 ffmpeg ffprobe; do
 if ! command -v "$tool" >/dev/null; then
  echo "Missing $tool. Install Python 3 and FFmpeg first. See README."
  read -p "Press Return to close."
  exit 1
 fi
done
python3 studio.py
