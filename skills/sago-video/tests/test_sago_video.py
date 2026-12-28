#!/usr/bin/env python3
"""Comprehensive v5 regression suite for sago-video (structure, gate v5, ONE-file Flow master, NLE files[] adapter, 360p/duplicate detector)."""
from __future__ import annotations

import csv
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile

SKILL = Path(__file__).resolve().parents[1]
GATE = SKILL / "scripts/gate.py"
NLE = SKILL / "scripts/nle_handoff.py"
PACKETS = SKILL / "scripts/packets.py"
INSPECT = SKILL / "scripts/inspect_media.py"


def run_py(script: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["python3", str(script), *args],
        capture_output=True,
        text=True,
        timeout=90,
    )


def make_clip(path: Path, seconds: float = 3.0, width: int = 720, height: int = 1280) -> None:
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-y",
        "-f", "lavfi", "-i", f"color=c=0x2a1f16:s={width}x{height}:r=24:d={seconds}",
        "-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=48000:duration={seconds}",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "48000", "-ac", "2", str(path),
    ], check=True)


def make_audio(path: Path, seconds: float = 2.0) -> None:
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-y",
        "-f", "lavfi", "-i", f"sine=frequency=520:sample_rate=48000:duration={seconds}",
        str(path),
    ], check=True)


class TestSkillStructure(unittest.TestCase):
    def test_frontmatter_links_and_lean_size(self):
        md = (SKILL / "SKILL.md").read_text(encoding="utf8")
        m = re.match(r"^---\n(.*?)\n---\n", md, re.S)
        self.assertIsNotNone(m)
        fm = m.group(1)
        self.assertIn("name: sago-video", fm)
        desc = re.search(r"^description:\s*(.+)$", fm, re.M)
        self.assertIsNotNone(desc)
        self.assertLessEqual(len(desc.group(1)), 1024)
        self.assertLessEqual(len(md.splitlines()), 85, "Keep SKILL.md lean")

        for doc in [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md")]:
            text = doc.read_text(encoding="utf8")
            for link in re.findall(r"\]\(([^)]+)\)", text):
                if link.startswith(("http://", "https://", "#")):
                    continue
                target = (doc.parent / link.split("#", 1)[0]).resolve()
                self.assertTrue(target.is_file(), f"Broken link {link!r} in {doc.name}")


class TestGateV5TruthClarityAndSpecPitch(unittest.TestCase):
    def test_project_truth_lock_strict_stranger_test_and_spec_pitch_delivery(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            rec = root / "production.json"
            self.assertEqual(
                run_py(GATE, "init", str(rec), "--title", "Nellai Plots", "--type", "spec-pitch",
                       "--creative-mode", "showcase", "--owner", "agent-edits-pitch", "--review-lang", "ta").returncode,
                0,
            )
            # Empty project_truth blocks pitch AND lock
            self.assertEqual(run_py(GATE, "check", str(rec), "pitch").returncode, 2)
            self.assertNotEqual(run_py(GATE, "lock", str(rec)).returncode, 0)

            d = json.loads(rec.read_text(encoding="utf8"))
            d["director_thread"] = "thr_lead"
            d["brand"] = {"source": "verified-site", "asset": "logo.png", "conflicts_resolved": True}
            d["project_truth"].update({
                "brand": "Sample Plots",
                "sells": "Residential plots in Thachanallur, Tirunelveli",
                "audience": "Local Tirunelveli families",
                "buyer_checks": ["DTCP approval", "School distance", "Main road access"],
                "creator_request": "Fast-paced After Effects / Premiere reel TV ad",
                "takeaway_en": "Approved plots near school and Madurai Road",
                "cta": "Visit site today",
                "voiceover": "google-ai-studio-tts",
                "music": "google-lyria",
            })
            rec.write_text(json.dumps(d, indent=2), encoding="utf8")
            self.assertEqual(run_py(GATE, "lock", str(rec), "--brief", str(root / "PROJECT-BRIEF.md")).returncode, 0)
            # No forced lateral reference required — pitch is ALLOWED!
            self.assertEqual(run_py(GATE, "check", str(rec), "pitch").returncode, 0)

            # Mutating PROJECT-BRIEF.md triggers PROJECT-TRUTH DRIFT
            (root / "PROJECT-BRIEF.md").write_text("# tampered\n", encoding="utf8")
            self.assertIn("PROJECT-TRUTH DRIFT", run_py(GATE, "check", str(rec), "pitch").stdout)
            self.assertEqual(run_py(GATE, "lock", str(rec), "--brief", str(root / "PROJECT-BRIEF.md")).returncode, 0)

            # Gate 02 -> 03: test strict stranger checks (brand_identified, cta_recalled, confusion_flags, <=5s showcase, shootability)
            d = json.loads(rec.read_text(encoding="utf8"))
            d["ideas"] = [{"id": "route-a", "version": 1}]
            d["selected_idea"] = "route-a@1"
            sp = root / "Screenplay.md"
            sp.write_text("# Showcase 30s\n0-3s Plots + VO brand.\n", encoding="utf8")
            sh = run_py(GATE, "hash", str(sp)).stdout.strip()
            d["screenplay"] = {
                "version": 1, "file": "Screenplay.md", "sha256": sh, "shootability_checked": False,
                "cold_viewer_test": {
                    "passed": True, "evaluator_thread": "thr_lead", "seconds_to_comprehension": 7.0,
                    "brand_identified": False, "cta_recalled": False, "confusion_flags": ["Thought it was a comedy"],
                },
                "approval": {"version": 1, "sha256": sh, "note": "ok"},
            }
            rec.write_text(json.dumps(d, indent=2), encoding="utf8")
            r_bad = run_py(GATE, "check", str(rec), "visual-lock")
            self.assertEqual(r_bad.returncode, 2)
            self.assertIn("AI-Shootable Physics Filter", r_bad.stdout)
            self.assertIn("separate unbriefed thread", r_bad.stdout)
            self.assertIn("brand_identified", r_bad.stdout)
            self.assertIn("cta_recalled", r_bad.stdout)
            self.assertIn("confusion flags", r_bad.stdout)
            self.assertIn("exceeds showcase cap", r_bad.stdout)

            # Fix Gate 03 cleanly
            d["screenplay"]["shootability_checked"] = True
            d["screenplay"]["cold_viewer_test"] = {
                "passed": True, "evaluator_thread": "thr_cold_buyer", "seconds_to_comprehension": 3.0,
                "brand_identified": True, "cta_recalled": True, "confusion_flags": [],
            }
            rec.write_text(json.dumps(d, indent=2), encoding="utf8")
            self.assertEqual(run_py(GATE, "check", str(rec), "visual-lock").returncode, 0)

            # Gate 04 -> 05: reject junk ShotLog, allow spec-pitch creator_override SFX + pitch-substituted shot
            ref = root / "site.jpg"; ref.write_bytes(b"img")
            clip = root / "F01.mp4"; make_clip(clip, seconds=3.0)
            master = root / "Pitch-Master.mp4"; make_clip(master, seconds=3.0)
            lyria = root / "M01.mp3"; make_audio(lyria, seconds=2.0)
            sfx = root / "X01.wav"; make_audio(sfx, seconds=1.0)
            bad_sl = root / "bad.txt"; bad_sl.write_text("not json", encoding="utf8")
            good_sl = root / "ShotLog.json"
            good_sl.write_text(json.dumps({"files": [{"id": "F01", "file": str(clip), "usable_ranges": [{"in_s": 0.0, "out_s": 2.5}]}]}))

            d["visuals"] = {"version": 1, "files": ["site.jpg"], "approval": {"version": 1, "note": "ok"}}
            d["audio"]["sfx"].update({"local_synthesis": True, "creator_override": True})
            d["required_shots"] = ["F01", "R06", "M01", "X01"]
            d["accepted_returns"] = {
                "F01": {"file": "F01.mp4", "kind": "video", "status": "accepted", "source": "google-flow"},
                "R06": {"kind": "video", "status": "pitch-substituted", "note": "Covered by F01 aerial"},
                "M01": {"file": "M01.mp3", "kind": "music", "status": "accepted", "source": "google-lyria"},
                "X01": {"file": "X01.wav", "kind": "sfx", "status": "accepted", "source": "local-synth"},
            }
            d["edit"].update({
                "multimodal_logged": True, "shot_log_file": "bad.txt",
                "editor_multimodal": True, "tamil_shaping_checked": False,
            })
            d["master"] = {"version": 1, "file": "Pitch-Master.mp4"}
            d["director_reviews"] = {"master": {"version": 1, "verdict": "pass", "html_freeze_pass": True, "watched_and_listened": True}}
            mhash = run_py(GATE, "hash", str(master)).stdout.strip()
            d["cold_viewer_review"] = {
                "passed": True, "evaluator_thread": "thr_cold_watch", "master_sha256": mhash,
                "seconds_to_comprehension": 3.0, "brand_identified": True, "cta_recalled": True,
            }
            rec.write_text(json.dumps(d, indent=2), encoding="utf8")
            r_junk = run_py(GATE, "check", str(rec), "deliver")
            self.assertEqual(r_junk.returncode, 2)
            self.assertIn("not valid JSON", r_junk.stdout)
            self.assertIn("Tamil HarfBuzz/libass", r_junk.stdout)

            # Fix ShotLog + Tamil check -> spec-pitch agent-edited delivery ALLOWED!
            d["edit"]["shot_log_file"] = "ShotLog.json"
            d["edit"]["tamil_shaping_checked"] = True
            rec.write_text(json.dumps(d, indent=2), encoding="utf8")
            self.assertEqual(run_py(GATE, "check", str(rec), "deliver").returncode, 0)


class TestPacketsV5OneFileMasterAndTwoLines(unittest.TestCase):
    def test_single_flow_master_voice_sessions_native_audio_and_last_two_lines(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for name in ("ref1.png", "ref2.png"):
                (root / name).write_bytes(b"imgbytes")
            rec = root / "production.json"
            run_py(GATE, "init", str(rec), "--title", "Jewellery Spot", "--type", "spec-pitch")
            d = json.loads(rec.read_text(encoding="utf8"))
            d["project_truth"].update({
                "brand": "Test Jewellers", "sells": "Custom 916 gold pendants", "audience": "Local families",
                "creator_request": "Warm 30s custom pendant showcase", "takeaway_en": "Bring your design to Test Jewellers",
                "cta": "Visit showroom today", "voiceover": "google-ai-studio-tts", "music": "google-lyria",
            })
            rec.write_text(json.dumps(d))
            run_py(GATE, "lock", str(rec), "--brief", str(root / "PROJECT-BRIEF.md"))

            # 5-clip plan with voice.sessions[].lines[] (Vallimayil regression)
            plan = {
                "title": "Test Jewellers",
                "engines": ["flow"],
                "shots": [
                    {"id": f"S0{i}", "seconds": 6, "aspect": "9:16",
                     "inputs": [{"file": "ref1.png", "use": "Showroom counter"}],
                     "prompt": f"0-6s | Smooth showcase shot {i} at showroom counter.",
                     "accept": "Clean natural motion."}
                    for i in range(1, 6)
                ],
                "voice": {
                    "sessions": [
                        {
                            "id": "V01", "target_seconds": 8,
                            "voices": {"Host": "Warm Tamil female"},
                            "lines": [
                                {"id": "L01", "shot": "S01", "role": "Host", "style": "Friendly", "mode": "offscreen",
                                 "timing": "0-3s", "delivery": "Clear", "text": "வணக்கம்."},
                                {"id": "L02", "shot": "S03", "role": "Host", "style": "Friendly", "mode": "offscreen",
                                 "timing": "10-13s", "delivery": "Warm", "text": "உங்க டிசைன்."},
                            ],
                        },
                        {
                            "id": "V02", "target_seconds": 3,
                            "voices": {"Close": "Grounded Tamil female"},
                            "lines": [
                                {"id": "L03", "shot": "S05", "role": "Close", "style": "Calm", "mode": "narration",
                                 "timing": "26-30s", "delivery": "Warm", "text": "இன்றே வாங்க."},
                            ],
                        },
                    ]
                },
                "music": {
                    "cues": [{
                        "id": "M01", "seconds": 30, "placement": "Full spot ducked under VO",
                        "prompt": "30s warm acoustic rhythm, 88 BPM, clear midrange for Tamil VO, natural decay. No vocals.",
                        "accept": "Clean instrumental.",
                    }]
                },
            }
            (root / "Plan.json").write_text(json.dumps(plan))
            out_dir = root / "Production"
            zip_out = root / "Kit.zip"
            res = run_py(PACKETS, "bundle", str(root / "Plan.json"), str(out_dir),
                         "--record", str(rec), "--zip", str(zip_out), "--replace")
            self.assertEqual(res.returncode, 0, res.stderr)

            # MUST emit ONE single master prompt file (NOT prompts/*.txt!)
            master_txt = out_dir / "00-FLOW-AGENT-MASTER-PROMPT.txt"
            self.assertTrue(master_txt.is_file())
            self.assertFalse((out_dir / "prompts").exists())
            content = master_txt.read_text(encoding="utf8")
            self.assertIn("Test Jewellers", content)
            self.assertIn("Custom 916 gold pendants", content)
            self.assertIn("AUDIO NOTE (L01)", content)
            self.assertIn("AUDIO NOTE (L03)", content)

            # Verify EXACT LAST TWO LINES are creator MODEL & SETTINGS slots with nothing after!
            non_empty = [ln for ln in content.splitlines() if ln.strip()]
            self.assertTrue(non_empty[-2].startswith("MODEL = "), f"Unexpected line -2: {non_empty[-2]}")
            self.assertTrue(non_empty[-1].startswith("SETTINGS = "), f"Unexpected line -1: {non_empty[-1]}")

            # Verify ALL 5 video rows in Expected.csv have native_audio=yes
            with (out_dir / "Expected.csv").open(encoding="utf-8-sig") as f:
                vrows = [r for r in csv.DictReader(f) if r["kind"] == "video"]
            self.assertEqual(len(vrows), 5)
            self.assertTrue(all(r["native_audio"] == "yes" for r in vrows))

            # Hardcoding Veo inside clip prompt MUST fail!
            bad_plan = dict(plan)
            bad_plan["shots"] = [{
                "id": "B01", "seconds": 6, "aspect": "9:16",
                "inputs": [{"file": "ref1.png", "use": "Counter"}],
                "prompt": "Use Veo 3.1 Quality to pan across counter.", "accept": "Clean.",
            }]
            (root / "BadPlan.json").write_text(json.dumps(bad_plan))
            self.assertNotEqual(run_py(PACKETS, "flow", str(root / "BadPlan.json"), str(root / "BadOut")).returncode, 0)

            # 7-clip plan auto-splits into Batch-A (5) + Batch-B (2); --only emits single delta file!
            big_plan = {
                "title": "Nellai 7",
                "shots": [{"id": f"F0{i}", "seconds": 5, "aspect": "16:9", "inputs": [{"file": "ref2.png", "use": "Site"}],
                           "prompt": f"Aerial shot {i}.", "accept": "Stable."} for i in range(1, 8)],
            }
            (root / "Big.json").write_text(json.dumps(big_plan))
            self.assertEqual(run_py(PACKETS, "flow", str(root / "Big.json"), str(root / "BigOut")).returncode, 0)
            self.assertTrue((root / "BigOut/00-FLOW-AGENT-MASTER-PROMPT-BATCH-A.txt").is_file())
            self.assertTrue((root / "BigOut/00-FLOW-AGENT-MASTER-PROMPT-BATCH-B.txt").is_file())
            self.assertEqual(run_py(PACKETS, "flow", str(root / "Big.json"), str(root / "DeltaOut"), "--only", "F03,F06").returncode, 0)
            delta = (root / "DeltaOut/00-FLOW-AGENT-MASTER-PROMPT.txt").read_text(encoding="utf8")
            self.assertIn("F03.mp4", delta)
            self.assertIn("F06.mp4", delta)
            self.assertNotIn("F01.mp4", delta)


class TestNleHandoffAndInspectV5(unittest.TestCase):
    def test_nle_files_adapter_order_check_and_inspect_360p_duplicate_gen_id(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            c_hd = root / "Clip_720p_2633301e_720p.mp4"
            c_sd = root / "Clip_360p_2633301e.mp4"
            make_clip(c_hd, seconds=3.0, width=1280, height=720)
            make_clip(c_sd, seconds=3.0, width=640, height=360)

            # inspect_media flags BOTH LOW_RES(640x360<720p) AND DUPLICATE_GEN_ID(2633301e)!
            inv = run_py(INSPECT, str(root), "--verify")
            self.assertEqual(inv.returncode, 0, inv.stderr)
            self.assertIn("LOW_RES(640x360<720p)", inv.stdout)
            self.assertIn("DUPLICATE_GEN_ID(2633301e)", inv.stdout)

            # --qa-sheet + --verify + --levels works together
            qa = root / "qa.png"
            qres = run_py(INSPECT, str(c_hd), "--qa-sheet", str(qa), "--verify", "--levels")
            self.assertEqual(qres.returncode, 0, qres.stderr)
            qjson = json.loads(qres.stdout)
            self.assertEqual(qjson["decode"], "ok")
            self.assertTrue(qa.is_file())

            # nle_handoff accepts files[] schema AND catches wrong story order!
            bad_order = root / "BadOrder.json"
            bad_order.write_text(json.dumps({
                "project_name": "Order Test", "fps": 24, "width": 640, "height": 360,
                "expected_order": ["F03_reveal", "F02_punchline"],
                "files": [
                    {"id": "F02_punchline", "file": str(c_hd), "usable_ranges": [{"in_s": 0.2, "out_s": 1.5}]},
                    {"id": "F03_reveal", "file": str(c_hd), "usable_ranges": [{"in_s": 1.0, "out_s": 2.5}]},
                ],
            }))
            r_order = run_py(NLE, str(bad_order), str(root / "NLEBad"))
            self.assertNotEqual(r_order.returncode, 0)
            self.assertIn("SEQUENCE ORDER ERROR", r_order.stderr)

            good_sl = root / "GoodOrder.json"
            good_sl.write_text(json.dumps({
                "project_name": "Order Test", "fps": 24, "width": 640, "height": 360,
                "expected_order": ["F03_reveal", "F02_punchline"],
                "files": [
                    {"id": "F03_reveal", "file": str(c_hd), "usable_ranges": [{"in_s": 0.2, "out_s": 1.5}]},
                    {"id": "F02_punchline", "file": str(c_hd), "usable_ranges": [{"in_s": 1.0, "out_s": 2.5}]},
                ],
            }))
            r_ok = run_py(NLE, str(good_sl), str(root / "NLEGood"))
            self.assertEqual(r_ok.returncode, 0, r_ok.stderr)
            out_json = json.loads(r_ok.stdout)
            self.assertTrue(out_json["order_verified"])
            self.assertEqual(ET.parse(root / "NLEGood/Timeline.fcpxml").getroot().tag, "fcpxml")


if __name__ == "__main__":
    unittest.main(verbosity=2)
