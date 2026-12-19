import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import xml.etree.ElementTree as ET

import studio
import workflow


class TimelineTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = patch.object(studio, "ROOT", Path(folder.name))
        root.start()
        self.addCleanup(root.stop)
        self.episode = dict(clips=[dict(frames=50), dict(frames=50)],
                            fixes=[dict(a=40, b=60, trim=5, approved=True,
                                        clip=dict(frames=25))])

    def test_spanning_edit(self):
        self.assertEqual([(i,n,t) for i,n,_,t in studio.build(self.episode)],
                         [(0,40,0),(40,20,5),(60,40,10)])

    def test_overlap(self):
        self.episode["fixes"] *= 2
        with self.assertRaises(ValueError):
            studio.build(self.episode)

    def test_short_replacement(self):
        self.episode["fixes"][0]["trim"] = 6
        with self.assertRaises(ValueError):
            studio.build(self.episode)

    def test_provider(self):
        path = studio.media("candidate.mp4")
        provider = Path(__file__).with_name("sample_provider.py").resolve()
        with patch.dict(os.environ, OPEN_CINEMA_PROVIDER=str(provider)):
            workflow.generate(dict(prompt="test", frames=40), path)
        self.assertEqual(studio.probe(path)["frames"], 40)

    def test_scan(self):
        path = studio.media("black.mp4")
        studio.ff("-f","lavfi","-i","color=black:d=2",path)
        flags = workflow.inspect_clip(path)
        self.assertTrue(any("Black" in x for x in flags))
        self.assertTrue(any("freeze" in x for x in flags))

    def test_demo_render(self):
        demo = studio.demo()
        self.assertEqual(len(studio.build(demo)),3)
        demo["fixes"][0]["approved"] = True
        base = studio.export(demo)
        xml = ET.parse(studio.media(base+".fcpxml"))
        clips = xml.findall(".//asset-clip")
        self.assertEqual([c.get("offset") for c in clips],
                         ["0/25s","750/25s","1000/25s","1200/25s","1500/25s"])
        cut = studio.media(base+".mp4")
        self.assertEqual(studio.probe(cut)["frames"],2250)
        self.assertTrue(studio.probe(cut)["audio"])
