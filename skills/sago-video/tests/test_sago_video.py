#!/usr/bin/env python3
"""Automated verification suite for sago-video v2 skill, scripts, and media tools."""
from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from zipfile import ZipFile

SKILL = Path(__file__).resolve().parents[1]
GATE = SKILL / "scripts/gate.py"
PACKETS = SKILL / "scripts/packets.py"
INSPECT = SKILL / "scripts/inspect_media.py"


def run_py(script: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["python3", str(script), *args],
        capture_output=True,
        text=True,
        timeout=60,
    )


class TestSkillStructure(unittest.TestCase):
    def test_frontmatter_and_links(self):
        md = (SKILL / "SKILL.md").read_text(encoding="utf8")
        m = re.match(r"^---\n(.*?)\n---\n", md, re.S)
        self.assertIsNotNone(m, "Missing YAML frontmatter")
        fm = m.group(1)
        self.assertIn("name: sago-video", fm)
        desc = re.search(r"^description:\s*(.+)$", fm, re.M)
        self.assertIsNotNone(desc)
        self.assertLessEqual(len(desc.group(1)), 1024)

        # Verify every relative markdown link across SKILL.md and references/*.md
        for doc in [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md")]:
            text = doc.read_text(encoding="utf8")
            for link in re.findall(r"\]\(([^)]+)\)", text):
                if link.startswith(("http://", "https://", "#")):
                    continue
                rel_path = link.split("#", 1)[0]
                target = (doc.parent / rel_path).resolve()
                self.assertTrue(target.is_file(), f"Broken link {link!r} in {doc.name}")


class TestGateScript(unittest.TestCase):
    def test_full_lifecycle_gates(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            rec = root / "production.json"

            # Init + refuse overwrite
            self.assertEqual(run_py(GATE, "init", str(rec), "--title", "Bakery Spot").returncode, 0)
            self.assertNotEqual(run_py(GATE, "init", str(rec)).returncode, 0)

            # Initially blocked at 01-discover
            r = run_py(GATE, "next", str(rec), "--json")
            self.assertEqual(r.returncode, 0)
            self.assertEqual(json.loads(r.stdout)["current_gate"], "01-discover")
            self.assertEqual(run_py(GATE, "check", str(rec), "generate-video").returncode, 2)
            self.assertEqual(run_py(GATE, "check", str(rec), "edit").returncode, 2)
            self.assertEqual(run_py(GATE, "check", str(rec), "deliver").returncode, 2)

            # Satisfy 01-discover
            d = json.loads(rec.read_text())
            d["brief"]["resolved"] = True
            d["research"] = [{"source": "https://example.com/ad1", "kind": "watched", "note": "Strong 2s hook"}]
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "pitch").returncode, 0)
            self.assertEqual(run_py(GATE, "check", str(rec), "screenplay").returncode, 2)

            # Satisfy 02-pitch
            d["ideas"] = [{"id": "neon", "provider": "acp-antigravity", "model": "gemini-4-neon", "thread": "thr_n1", "version": 1}]
            d["selected_idea"] = "thr_n1@1"
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "screenplay").returncode, 0)
            self.assertEqual(run_py(GATE, "check", str(rec), "visual-lock").returncode, 2)

            # Satisfy 03-screenplay (stale approval version must fail!)
            d["screenplay"] = {"version": 2, "file": "", "approval": {"version": 1, "note": "old"}}
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "visual-lock").returncode, 2)
            d["screenplay"]["approval"] = {"version": 2, "note": "Approved in chat"}
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "visual-lock").returncode, 0)

            # Satisfy 04-visual-lock (missing file or engine must fail!)
            kf = root / "S01_start.png"
            kf.write_bytes(b"png-stub")
            d["visuals"] = {"version": 1, "files": ["S01_start.png"], "approval": {"version": 1, "note": "Looks great"}}
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "generate-video").returncode, 2)  # engine missing
            d["engine"] = "flow"
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "generate-video").returncode, 0)
            self.assertEqual(run_py(GATE, "check", str(rec), "edit").returncode, 2)  # returns missing

            # Satisfy 05-production
            clip = root / "S01.mp4"
            clip.write_bytes(b"mp4-stub")
            d["required_shots"] = ["S01"]
            d["accepted_returns"] = {"S01": {"file": "S01.mp4", "status": "accepted"}}
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "edit").returncode, 0)
            self.assertEqual(run_py(GATE, "check", str(rec), "deliver").returncode, 2)

            # Satisfy 06-edit-qa (must require html_freeze_pass + watched_and_listened + matching versions)
            master = root / "master.mp4"
            master.write_bytes(b"master-stub")
            d["sections"] = {"opening": {"editor_thread": "thr_e1", "version": 1, "file": "S01.mp4"}}
            d["master"] = {"version": 1, "file": "master.mp4"}
            d["director_reviews"] = {
                "opening": {"version": 1, "verdict": "pass", "html_freeze_pass": False, "watched_and_listened": True},
                "master": {"version": 1, "verdict": "pass", "html_freeze_pass": True, "watched_and_listened": True},
            }
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "deliver").returncode, 2)

            d["director_reviews"]["opening"]["html_freeze_pass"] = True
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "deliver").returncode, 0)
            self.assertEqual(json.loads(run_py(GATE, "next", str(rec), "--json").stdout)["current_gate"], "complete")


class TestPacketsScript(unittest.TestCase):
    def test_flow_muse_voice_music_sfx(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for name in ("char.png", "prop.png", "set.png", "extra.png", "start.png", "end.png"):
                (root / name).write_bytes(b"imgdata")
            (root / "v01.wav").write_bytes(b"wavdata")

            # 1. Google Flow packet (ingredients max 3 + frames + scenebuilder)
            flow_plan = {
                "project_style_rules": ["Warm 3400K key light left", "No on-screen text"],
                "shots": [
                    {
                        "id": "F01", "mode": "ingredients", "tier": "fast", "seconds": 6, "aspect": "16:9",
                        "inputs": [
                            {"tag": "@char", "file": "char.png", "use": "Baker identity"},
                            {"tag": "@prop", "file": "prop.png", "use": "Sweet box"},
                            {"tag": "@set", "file": "set.png", "use": "Shop counter"},
                        ],
                        "prompt": "@char places @prop onto @set counter and looks up.",
                        "accept": "Label intact, natural hand grip.",
                    },
                    {
                        "id": "F02", "mode": "frames", "tier": "quality", "seconds": 8, "aspect": "16:9",
                        "start_frame": "start.png", "end_frame": "end.png",
                        "prompt": "Slow push-in as steam rises from the fresh tray.",
                        "accept": "No morphing across transition.",
                    },
                    {
                        "id": "F03", "mode": "scenebuilder", "tier": "fast", "seconds": 8, "aspect": "16:9",
                        "action": "extend", "source_clip": "F02.mp4",
                        "prompt": "Customer reaches in and picks up one piece.",
                        "accept": "Seamless extension from F02.",
                    },
                ],
            }
            (root / "flow.json").write_text(json.dumps(flow_plan))
            out_flow = root / "Flow-v1.zip"
            res = run_py(PACKETS, "flow", str(root / "flow.json"), str(out_flow))
            self.assertEqual(res.returncode, 0, res.stderr)
            with ZipFile(out_flow) as z:
                names = set(z.namelist())
                self.assertIn("00-FLOW-AGENT-BRIEF.md", names)
                self.assertIn("Expected.csv", names)
                self.assertIn("ingredients/F01/1_char.png", names)
                self.assertIn("keyframes/F02_start.png", names)
                self.assertIn("keyframes/F02_end.png", names)
                self.assertIn("prompts/F03-scenebuilder.txt", names)

            # Enforce Flow max-3 ingredients cap!
            bad_flow = json.loads(json.dumps(flow_plan))
            bad_flow["shots"][0]["inputs"].append({"tag": "@extra", "file": "extra.png", "use": "Too many"})
            (root / "bad_flow.json").write_text(json.dumps(bad_flow))
            self.assertNotEqual(run_py(PACKETS, "flow", str(root / "bad_flow.json"), str(root / "bad.zip")).returncode, 0)

            # 2. Muse packet with audio-driven sync
            muse_plan = {
                "voices": {"Baker": "Warm Tamil, medium pitch"},
                "lines": [{"id": "V01", "shot": "M01", "mode": "sync", "role": "Baker", "style": "Friendly",
                           "text": "சூடா ரெடி!", "timing": "0.5s to 2.5s", "delivery": "Warm smile", "audio": "v01.wav"}],
                "shots": [{
                    "id": "M01", "seconds": 5, "aspect": "16:9",
                    "inputs": [{"slot": "subject", "file": "char.png", "use": "Baker"}],
                    "prompt": "Medium close-up. Baker lifts tray and speaks.",
                    "accept": "Clear lips, exact wording.",
                }],
            }
            (root / "muse.json").write_text(json.dumps(muse_plan))
            out_muse = root / "Muse-v1.zip"
            res = run_py(PACKETS, "muse", str(root / "muse.json"), str(out_muse))
            self.assertEqual(res.returncode, 0, res.stderr)
            with ZipFile(out_muse) as z:
                self.assertIn("audio/M01-V01.wav", z.namelist())
                self.assertIn("00-RUN-ORDER.md", z.namelist())

            # 3. Voice packet (merges contiguous turns, rejects speaker label inside text)
            voice_plan = {
                "id": "V01",
                "voices": {"Customer": "Low conversational Tamil", "Baker": "Warm friendly Tamil"},
                "available_styles": ["Calm", "Friendly"],
                "approved_tags": ["<short pause>"],
                "turns": [
                    {"role": "Customer", "style": "Calm", "text": "ரெடியா?"},
                    {"role": "Baker", "style": "Friendly", "text": "ரெடி."},
                    {"role": "Baker", "style": "Friendly", "text": "<short pause> வாங்கிக்கலாம்."},
                ],
            }
            (root / "voice.json").write_text(json.dumps(voice_plan))
            out_voice = root / "Voice-v1.zip"
            res = run_py(PACKETS, "voice", str(root / "voice.json"), str(out_voice))
            self.assertEqual(res.returncode, 0, res.stderr)
            with ZipFile(out_voice) as z:
                self.assertIn("01-speaker-1.txt", z.namelist())
                self.assertIn("02-speaker-2.txt", z.namelist())
                self.assertNotIn("03-speaker-2.txt", z.namelist())
                self.assertIn("Assignment.txt", z.namelist())

            bad_voice = json.loads(json.dumps(voice_plan))
            bad_voice["turns"][0]["text"] = "Speaker 1: ரெடியா?"
            (root / "bad_voice.json").write_text(json.dumps(bad_voice))
            self.assertNotEqual(run_py(PACKETS, "voice", str(root / "bad_voice.json"), str(root / "bv.zip")).returncode, 0)

            # 4. Music & SFX packets
            (root / "music.json").write_text(json.dumps({
                "cues": [{"id": "B01", "seconds": 30, "placement": "Full spot", "prompt": "Warm acoustic guitar.", "accept": "Clean decay."}]
            }))
            self.assertEqual(run_py(PACKETS, "music", str(root / "music.json"), str(root / "Music-v1.zip")).returncode, 0)
            (root / "sfx.json").write_text(json.dumps({
                "cues": [{"id": "FX01", "seconds": 2, "placement": "Door open", "prompt": "Small brass bell.", "accept": "Dry tail."}]
            }))
            self.assertEqual(run_py(PACKETS, "sfx", str(root / "sfx.json"), str(root / "SFX-v1.zip")).returncode, 0)


class TestInspectMedia(unittest.TestCase):
    def test_decode_match_and_qa_sheets(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            c1 = root / "F01.mp4"
            c2 = root / "F02.mp4"
            for clip, freq in ((c1, 440), (c2, 660)):
                subprocess.run([
                    "ffmpeg", "-nostdin", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24:duration=2",
                    "-f", "lavfi", "-i", f"sine=frequency={freq}:sample_rate=48000:duration=2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                    str(clip),
                ], check=True)

            # Inventory + verify + levels + hash
            res = run_py(INSPECT, str(root), "--verify", "--levels", "--hash")
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("F01.mp4", res.stdout)
            self.assertIn(",ok,", res.stdout)

            # Match against Expected.csv
            exp = root / "Expected.csv"
            exp.write_text("id,kind,target_seconds,required,native_audio\nF01,video,2,yes,yes\nF02,video,2,yes,no\n", encoding="utf8")
            m = run_py(INSPECT, str(root), "--match", str(exp))
            self.assertEqual(m.returncode, 0, m.stderr)
            self.assertIn("on length", m.stdout)

            # QA 5-frame sheet & 4-frame join sheet
            qa_png = root / "qa.png"
            q = run_py(INSPECT, str(c1), "--qa-sheet", str(qa_png))
            self.assertEqual(q.returncode, 0, q.stderr)
            self.assertTrue(qa_png.is_file() and qa_png.stat().st_size > 1000)

            join_png = root / "join.png"
            j = run_py(INSPECT, str(c1), "--join-next", str(c2), "--qa-sheet", str(join_png))
            self.assertEqual(j.returncode, 0, j.stderr)
            self.assertTrue(join_png.is_file() and join_png.stat().st_size > 1000)


if __name__ == "__main__":
    unittest.main()
