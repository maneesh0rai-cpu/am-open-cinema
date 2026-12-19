#!/usr/bin/env python3
"""Offline test adapter. Generates moving test bars, no model or network."""
import json
import subprocess
import sys

job = json.load(sys.stdin)
subprocess.run([
    "ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
    "testsrc2=size=360x640:rate=25", "-frames:v", str(job["frames"]),
    "-c:v", "libx264", "-pix_fmt", "yuv420p", sys.argv[1]
], check=True)
