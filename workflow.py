"""Review tools. Never execute a provider command supplied by the browser."""
import json
import os
import re
import subprocess
from pathlib import Path


def inspect_clip(path):
    command = [
        "ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(path),
        "-an", "-vf", "blackdetect=d=0.2,freezedetect=n=-50dB:d=1",
        "-f", "null", "-"
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=300)
    if result.returncode:
        raise ValueError("Could not decode the video")
    findings = []
    for label, start in re.findall(r"(black_start:|freeze_start: )([\d.]+)", result.stderr):
        issue = "Black frames" if label.startswith("black") else "Possible freeze"
        findings.append(f"{issue} at {start}s")
    return findings


def generate(job, output):
    provider = Path(os.environ.get("OPEN_CINEMA_PROVIDER", ""))
    if not provider.is_absolute() or not provider.is_file():
        raise ValueError("Set OPEN_CINEMA_PROVIDER before launching. See README.md.")
    if not job["prompt"].strip() or not 1 <= job["frames"] <= 7500:
        raise ValueError("Enter a prompt and choose a range up to 300 seconds.")
    payload = dict(prompt=job["prompt"], frames=job["frames"], fps=25)
    subprocess.run([str(provider), str(output)], input=json.dumps(payload),
                   text=True, check=True, timeout=1800)
    if not output.is_file():
        raise ValueError("Provider returned no video")
