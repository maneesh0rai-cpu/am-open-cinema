"""Run the portfolio integration test on a local copy of the original showreel."""
import hashlib
import json
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

import studio
import workflow


def frame(path, index):
    return studio.run("ffmpeg", "-v", "error", "-ss", index / 25, "-i", path,
                      "-frames:v", 1, "-vf", "scale=160:90", "-pix_fmt", "rgb24",
                      "-f", "rawvideo", "-")


def check(source, folder):
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if digest != "ac30e2a456c9e72520e33e00c3ae2dc37ba181f395a5d8b9763fc357d64c2314":
        raise ValueError("Expected the original 60-second A&M portfolio reel.")
    local = folder / "reel.mp4"
    shutil.copyfile(source, local)
    clip = dict(studio.probe(local), name="A&M showreel")
    edit = dict(name="Portfolio test", format="1280x720", clips=[clip],
                fixes=[dict(a=175, b=225, trim=275, clip=clip, approved=True)])
    with patch.object(studio, "ROOT", folder):
        base = studio.export(edit)
        reference = studio.normalize(clip, 1280, 720)
    output = folder / (base + ".mp4")
    timeline = ET.parse(folder / (base + ".fcpxml"))
    edits = [(x.get("offset"), x.get("start"), x.get("duration"))
             for x in timeline.findall(".//asset-clip")]
    assert edits == [("0/25s", "0/25s", "175/25s"),
                     ("175/25s", "275/25s", "50/25s"),
                     ("225/25s", "225/25s", "1275/25s")]
    streams = json.loads(studio.run("ffprobe", "-v", "error", "-count_frames",
                                    "-show_streams", "-of", "json", output))["streams"]
    video, audio = streams
    assert int(video["nb_read_frames"]) == 1500
    assert audio["channels"] == 2 and audio["sample_rate"] == "48000"
    assert abs(float(audio["duration"]) - 60) <= .04
    errors = {}
    for at, expected in [(174,174), (175,275), (200,300), (224,324), (225,225)]:
        actual = frame(output, at)
        target = frame(reference, expected)
        assert len(actual) == len(target) == 43200
        error = sum(abs(a-b) for a,b in zip(actual,target)) / len(actual)
        assert error < 4, (at, error)
        errors[at] = round(error, 3)
    print(json.dumps(dict(source_sha256=digest, frames=1500, fps=25,
                          stereo_seconds=audio["duration"], edits=edits,
                          mean_abs_rgb_errors=errors, scan=workflow.inspect_clip(output)),
                     indent=2))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(sys.argv[1]), Path(tmp))
