# A&M Open Cinema

A local editing desk for repairing short stretches of generated footage. Compare the four frames around a replacement, preview it in context, then approve or undo it. Export a 25 fps MP4 and a Final Cut Pro XML timeline. The originals stay intact.

## See a real two-second edit

[![Perfume shot on the original timeline and a ring shot in the replacement interval](examples/comparison.jpg)](examples/comparison.mp4)

[Watch the muted comparison](https://raw.githubusercontent.com/maneesh0rai-cpu/am-open-cinema/main/examples/comparison.mp4) · [Test results](examples/results.json) · [A&M Studios portfolio](https://www.amstudiosfilms.com/)

We tested the editor on a copy of the finished 60-second showreel. At 7–9 seconds, the edit uses the ring shot from 11–13 seconds. The green border marks the replacement in this six-second excerpt. Both shots came from the source reel. The comparison layout was added separately with FFmpeg.

The original runs at 24 fps. The 720p export contains 1,500 decoded frames at 25 fps and 60 seconds of stereo audio. The test checks five frames against the normalized source and all three FCPXML segments. Three possible freezes fall on the closing title card. Audio follows the replacement, so listen for music cuts before using this technique on a finished mix.

To repeat the check, download the [original reel](https://www.amstudiosfilms.com/assets/am-studios-showreel-60s.mp4) and run the following command from the project directory. The script checks the exact source digest, uses temporary files and requires no API keys.

```sh
python3 verify_showreel.py /path/to/am-studios-showreel-60s.mp4
```

## Start on macOS or Linux

Install Python 3.9+ and FFmpeg 6+ with ffprobe and libx264. On a Mac with Homebrew, run `brew install python ffmpeg`. Extract or clone this directory, open a terminal inside it and run

```sh
python3 studio.py
```

Open the printed loopback address if a browser doesn't launch. Use one tab. Ctrl+C stops the server. Files live in `~/Movies/Open Cinema`. Keep them there so the XML can locate media. Use trusted input files on a private computer. No account, model download or cloud service is required for local editing.

## Try an eight-second repair

1. The first launch builds a silent 90-second test sequence. Under **Review & repair**, choose **Compare** to inspect the outgoing and incoming frames on both sides of the candidate.
2. **Scan** checks the whole candidate for black sections of at least 0.2 seconds, freezes of at least one second and missing audio. Static test cards should trigger a freeze warning. These are review cues. Check identity, speech and acting yourself.
3. **Preview** the alternate. **Approve** replaces seconds 40 through 48, excluding the frame at 48. **Undo** restores the source. A silent replacement mutes that interval.
4. **Export cut** creates a movie and FCPXML 1.10. With the patch approved, expect five segments and 2,250 video frames. Keep the normalized media alongside the XML. Check import and relinking in Final Cut before delivery.

## Plan an episode

Import TXT or DOCX in **Script & references**. Assign identity, location, audio and prop references. **Shot list** splits paragraphs at blank lines and starts each at three seconds. Adjust timings, cast labels and ending states. The log shows episode notes and identity filenames for manual comparison. Select a shot to populate the range and brief. Review the text before sharing it with any external tool.

Import source videos in order before generating a replacement. Use H.264 SDR with AAC when possible. See [the editing guide](GUIDE.txt) for media and audio details.

## Connect a generator

Manually generate a shot with the tool of your choice and import it, or set an optional executable adapter before launching. Try the included offline test pattern generator with

```sh
chmod +x sample_provider.py
OPEN_CINEMA_PROVIDER="$PWD/sample_provider.py" python3 studio.py
```

In **Generation brief**, enter a prompt and choose **Generate candidate**. A trusted adapter receives one output MP4 path as its argument and JSON on standard input, for example `{"prompt":"Train arrives","fps":25,"frames":200}`. It must write the video and exit successfully within 30 minutes. Return at least the requested frames. A candidate always requires approval. The adapter runs with your user permissions. Only use code you trust. External services may charge for requests and receive prompt data.

The sample produces test patterns. No live model provider, semantic face matching or automated Final Cut control is bundled. Browser playback may pause at joins. Check the rendered movie for timing. Mac and Final Cut testing is pending.

## Contributing

Run `python3 -m unittest -v` from this folder. The tests use temporary synthetic media and include a full demo render. For issues, include OS, Python and FFmpeg versions and reproducible steps with synthetic footage. Keep client data, keys and exports out of commits.

Software is licensed under [MIT](LICENSE). The [portfolio media](examples/NOTICE.md) is excluded.
