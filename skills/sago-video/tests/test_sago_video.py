#!/usr/bin/env python3
"""Comprehensive v3 regression test suite for sago-video (structure, gates, drift, Lyria provenance, 15s multi-shot bundles, media QA)."""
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


class TestGateV3Regressions(unittest.TestCase):
    def test_edit_only_blocks_video_gen_and_md_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            rec = root / "production.json"
            self.assertEqual(run_py(GATE, "init", str(rec), "--mode", "edit-only").returncode, 0)
            # edit-only MUST block generate-video
            self.assertEqual(run_py(GATE, "check", str(rec), "generate-video").returncode, 2)

            # Non-media .md file MUST NOT pass as footage or master
            (root / "fake.md").write_text("not a video", encoding="utf8")
            d = json.loads(rec.read_text())
            d["required_shots"] = ["S01"]
            d["accepted_returns"] = {"S01": {"file": "fake.md", "kind": "video", "status": "accepted"}}
            d["master"] = {"version": 1, "file": "fake.md"}
            d["director_reviews"] = {"master": {"version": 1, "verdict": "pass", "html_freeze_pass": True, "watched_and_listened": True}}
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "edit").returncode, 2)
            self.assertEqual(run_py(GATE, "check", str(rec), "deliver").returncode, 2)

    def test_full_lifecycle_drift_lyria_and_partial_variants(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            rec = root / "production.json"
            self.assertEqual(run_py(GATE, "init", str(rec), "--title", "SAGO Spot", "--review-lang", "ta").returncode, 0)

            # Brand unverified blocks pitch
            d = json.loads(rec.read_text())
            d["brief"]["resolved"] = True
            d["research"] = [{"source": "https://example.com", "kind": "watched", "note": "Strong hook"}]
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "pitch").returncode, 2)

            d["brand"] = {"source": "creator-upload", "asset": "logo.png", "conflicts_resolved": True}
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "pitch").returncode, 0)

            # Pitch -> Screenplay
            d["ideas"] = [{"id": "astra", "provider": "codex", "model": "gpt-6.3-astra", "thread": "thr_a1", "version": 1}]
            d["selected_idea"] = "thr_a1@1"
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "screenplay").returncode, 0)

            # Screenplay requires table-read reviewers + matching SHA-256 hash
            sp_path = root / "screenplay.md"
            sp_path.write_text("# Script v1\nMusic: Google Lyria\n", encoding="utf8")
            h1 = run_py(GATE, "hash", str(sp_path)).stdout.strip()
            d["screenplay"] = {
                "version": 1, "file": "screenplay.md", "sha256": h1, "dialogue_led": True,
                "table_read_reviewers": [], "approval": {"version": 1, "sha256": h1, "note": "OK"},
            }
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "visual-lock").returncode, 2)  # missing table-read!

            d["screenplay"]["table_read_reviewers"] = ["thr_a1", "thr_n1"]
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "visual-lock").returncode, 0)

            # APPROVAL DRIFT: editing screenplay.md invalidates approval immediately!
            sp_path.write_text("# Script v1\nMusic: Local synth!\n", encoding="utf8")
            dr = run_py(GATE, "check", str(rec), "visual-lock")
            self.assertEqual(dr.returncode, 2)
            self.assertIn("APPROVAL DRIFT", dr.stdout)

            # Restore approved hash
            sp_path.write_text("# Script v1\nMusic: Google Lyria\n", encoding="utf8")
            self.assertEqual(run_py(GATE, "check", str(rec), "visual-lock").returncode, 0)

            # Bug fix verification: missing visual lock MUST block edit AND deliver even if returns exist!
            for fn in ("B01.mp4", "B02.mp4", "V01.wav", "M01.mp3", "master-ta.mp4"):
                (root / fn).write_bytes(b"real-stub-media")
            d["variants"] = {
                "whatsapp_ta": {
                    "aspect": "9:16",
                    "required_shots": ["B01", "B02", "V01", "M01"],
                    "master": {"version": 1, "file": "master-ta.mp4"},
                    "sections": {},
                },
                "linkedin_en": {
                    "aspect": "16:9",
                    "required_shots": ["E01", "E02"],
                    "master": {"version": 0, "file": ""},
                    "sections": {},
                },
            }
            d["accepted_returns"] = {
                "B01": {"file": "B01.mp4", "kind": "video", "status": "accepted"},
                "B02": {"file": "B02.mp4", "kind": "video", "status": "quota-blocked"},
                "V01": {"file": "V01.wav", "kind": "voice", "status": "accepted"},
                "M01": {"file": "M01.mp3", "kind": "music", "status": "accepted", "source": "local-synth"},
            }
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "edit", "--variant", "whatsapp_ta").returncode, 2)
            self.assertEqual(run_py(GATE, "check", str(rec), "deliver", "--variant", "whatsapp_ta").returncode, 2)

            # Satisfy Gate 04 visuals + engine
            (root / "hero.png").write_bytes(b"img")
            d["visuals"] = {"version": 1, "generator": "acp-antigravity", "files": ["hero.png"], "approval": {"version": 1, "note": "Approved"}}
            d["execution"] = {"mode": "delegated-queue", "engine": "hybrid", "pilot_id": "B01"}
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "generate-video").returncode, 0)

            # Forbidden local-synth music MUST block assemble-partial & edit!
            bad_m = run_py(GATE, "check", str(rec), "assemble-partial", "--variant", "whatsapp_ta")
            self.assertEqual(bad_m.returncode, 2)
            self.assertIn("FORBIDDEN MUSIC PROVENANCE", bad_m.stdout)

            # Fix music provenance to google-lyria -> assemble-partial ALLOWED even while B02 is quota-blocked!
            d["accepted_returns"]["M01"]["source"] = "google-lyria"
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "assemble-partial", "--variant", "whatsapp_ta").returncode, 0)
            self.assertEqual(run_py(GATE, "check", str(rec), "edit", "--variant", "whatsapp_ta").returncode, 2)  # B02 quota-blocked

            # Accept B02 as accepted-deviation -> Tamil edit ALLOWED while English stays BLOCKED!
            d["accepted_returns"]["B02"] = {"file": "B02.mp4", "kind": "video", "status": "accepted-deviation", "deviation_note": "Index tap approved"}
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "edit", "--variant", "whatsapp_ta").returncode, 0)
            self.assertEqual(run_py(GATE, "check", str(rec), "edit", "--variant", "linkedin_en").returncode, 2)

            # Passing Director QA unlocks Tamil delivery!
            d["director_reviews"] = {
                "master:whatsapp_ta": {"version": 1, "verdict": "pass", "html_freeze_pass": True, "watched_and_listened": True}
            }
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "deliver", "--variant", "whatsapp_ta").returncode, 0)
            self.assertEqual(run_py(GATE, "check", str(rec), "deliver", "--variant", "linkedin_en").returncode, 2)


class TestPacketsV3(unittest.TestCase):
    def test_unified_bundle_multishot_priority_and_replace(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for name in ("char.png", "prop.png", "set.png", "s_start.png", "s_end.png"):
                (root / name).write_bytes(b"imgbytes")

            # Seed an old zip to verify --replace archives it to _superseded/
            out_dir = root / "releases"
            out_dir.mkdir()
            (out_dir / "old-pilot.zip").write_bytes(b"stale")

            bundle_plan = {
                "title": "SAGO Spot",
                "execution_mode": "delegated-queue",
                "engines": ["muse", "flow"],
                "project_style_rules": ["Warm tungsten key left", "No on-screen text"],
                "shots": [
                    {
                        "id": "S03", "variant": "whatsapp_ta", "priority_tier": "3-proof",
                        "flow_mode": "ingredients", "tier": "quality", "seconds": 6, "aspect": "9:16",
                        "inputs": [{"slot": "subject", "tag": "@char", "file": "char.png", "use": "Owner"}],
                        "prompt": "@char checks the estimate and nods.",
                        "accept": "Clear expression.",
                    },
                    {
                        "id": "S02", "variant": "whatsapp_ta", "priority_tier": "2-climax",
                        "flow_mode": "omni_multishot", "resolution": "720p", "seconds": 15, "aspect": "9:16",
                        "inputs": [
                            {"slot": "subject", "tag": "@char", "file": "char.png", "use": "Manager"},
                            {"slot": "object", "tag": "@prop", "file": "prop.png", "use": "Violet pen"},
                            {"slot": "setting", "tag": "@set", "file": "set.png", "use": "Office desk"},
                        ],
                        "prompt": "00:00-00:05 | MCU @char reaches out. 00:05-00:10 | Hard cut CU @prop click. 00:10-00:15 | Hard cut wide @char circles Team B.",
                        "accept": "Clean 3-beat payoff, consistent @char.",
                    },
                    {
                        "id": "S01", "variant": "whatsapp_ta", "priority_tier": "1-pilot",
                        "flow_mode": "frames", "tier": "fast", "seconds": 5, "aspect": "9:16",
                        "start_frame": "s_start.png", "end_frame": "s_end.png",
                        "prompt": "Assistant extends open palm as owner writes 200.",
                        "accept": "Natural hand motion.",
                    },
                ],
                "voice": {
                    "id": "V01", "variant": "whatsapp_ta", "target_seconds": 45,
                    "voices": {"Staff": "Warm local Tamil", "Owner": "Calm elder Tamil"},
                    "available_styles": ["Friendly", "Calm"],
                    "approved_tags": ["<short pause>"],
                    "turns": [
                        {"role": "Staff", "style": "Friendly", "text": "அண்ணே, அந்தப் பேனா கொஞ்சம்…"},
                        {"role": "Owner", "style": "Calm", "text": "இரும்மா… <short pause> இதோ."},
                    ],
                },
                "music": {
                    "cues": [{
                        "id": "M01", "variant": "whatsapp_ta", "seconds": 47,
                        "placement": "Full spot with dip at pen click",
                        "prompt": "47s subtle warm acoustic guitar & felt piano, midrange space for Tamil voice, natural 3s decay. No vocals.",
                        "accept": "Clean decay, no vocals.",
                    }]
                },
            }
            (root / "bundle.json").write_text(json.dumps(bundle_plan))
            out_zip = out_dir / "SAGO-Production-Kit.zip"
            res = run_py(PACKETS, "bundle", str(root / "bundle.json"), str(out_zip), "--replace")
            self.assertEqual(res.returncode, 0, res.stderr)

            # Verify --replace archived old-pilot.zip cleanly
            self.assertEqual([p.name for p in out_dir.glob("*.zip")], ["SAGO-Production-Kit.zip"])
            self.assertTrue(list((out_dir / "_superseded").glob("old-pilot-*.zip")))

            with ZipFile(out_zip) as z:
                names = set(z.namelist())
                self.assertIn("00-ASSIGNMENT.txt", names)
                self.assertIn("Queue.json", names)
                self.assertIn("Expected.csv", names)
                self.assertIn("Video/References/char.png", names)
                self.assertIn("Video/Muse/prompts/S02-prompt.txt", names)
                self.assertIn("Video/Flow/prompts/S02-omni_multishot.txt", names)
                self.assertIn("Voice/Assignment.txt", names)
                self.assertIn("Music/Lyria/00-LYRIA-ONLY.txt", names)
                self.assertIn("Music/Lyria/M01-prompt.txt", names)
                # Critical-path priority: S01 (pilot) -> S02 (climax) -> S03 (proof)!
                q = json.loads(z.read("Queue.json"))
                self.assertEqual([j["id"] for j in q["jobs"]], ["S01", "S02", "S03"])
                # Credit-cliff warning present on >10s Omni shot!
                self.assertIn("CREDIT WARNING", z.read("Video/Flow/prompts/S02-omni_multishot.txt").decode())

            # Reject local audio file embedded in Lyria music packet!
            bad_music = {"cues": [{"id": "M01", "seconds": 30, "placement": "All", "prompt": "x", "accept": "y", "local_wav": "bad.wav"}]}
            (root / "bad_music.json").write_text(json.dumps(bad_music))
            self.assertNotEqual(run_py(PACKETS, "music", str(root / "bad_music.json"), str(root / "bm.zip")).returncode, 0)

            # Reject >15s on Omni 1.2 Flash!
            bad_omni = {
                "shots": [{
                    "id": "O1", "mode": "omni_multishot", "seconds": 20, "aspect": "9:16",
                    "inputs": [{"tag": "@c", "file": "char.png", "use": "x"}],
                    "prompt": "Too long", "accept": "x",
                }]
            }
            (root / "bad_omni.json").write_text(json.dumps(bad_omni))
            self.assertNotEqual(run_py(PACKETS, "flow", str(root / "bad_omni.json"), str(root / "bo.zip")).returncode, 0)


class TestInspectMediaV3(unittest.TestCase):
    def test_variant_match_mp3_lyria_and_qa_sheet(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            v1 = root / "S01.mp4"
            m1 = root / "M01.mp3"
            subprocess.run([
                "ffmpeg", "-nostdin", "-v", "error", "-y",
                "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24:duration=2",
                "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=2",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", str(v1),
            ], check=True)
            subprocess.run([
                "ffmpeg", "-nostdin", "-v", "error", "-y",
                "-f", "lavfi", "-i", "sine=frequency=330:sample_rate=48000:duration=2",
                "-c:a", "libmp3lame", "-b:a", "192k", str(m1),
            ], check=True)

            exp = root / "Expected.csv"
            exp.write_text(
                "id,kind,target_seconds,required,native_audio,variant\n"
                "S01,video,2,yes,no,whatsapp_ta\n"
                "M01,music,2,yes,no,whatsapp_ta\n"
                "E01,video,2,yes,no,linkedin_en\n",
                encoding="utf8",
            )
            # Global match fails (E01 missing), but --variant whatsapp_ta PASSES cleanly!
            self.assertNotEqual(run_py(INSPECT, str(root), "--match", str(exp)).returncode, 0)
            ok = run_py(INSPECT, str(root), "--match", str(exp), "--variant", "whatsapp_ta")
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertIn("M01,music", ok.stdout)

            qa = root / "qa.png"
            self.assertEqual(run_py(INSPECT, str(v1), "--qa-sheet", str(qa)).returncode, 0)
            self.assertTrue(qa.is_file() and qa.stat().st_size > 1000)


if __name__ == "__main__":
    unittest.main()
