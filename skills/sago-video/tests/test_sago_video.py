#!/usr/bin/env python3
"""Comprehensive v4 regression test suite for sago-video (structure, gates v4, NLE handoff, packets bundle, inspect_media)."""
from __future__ import annotations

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


def make_clip(path: Path, seconds: float = 4.0, width: int = 360, height: int = 640) -> None:
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-y",
        "-f", "lavfi", "-i", f"color=c=0x2a1f16:s={width}x{height}:r=24:d={seconds}",
        "-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=48000:duration={seconds}",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "48000", "-ac", "2", str(path),
    ], check=True)


def make_audio(path: Path, seconds: float = 3.0) -> None:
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


class TestGateAndNleV4(unittest.TestCase):
    def test_lateral_spine_cold_viewer_audio_bans_and_mode_a_nle_handoff(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            rec = root / "production.json"
            sp = root / "screenplay.md"
            sp.write_text("# Script v1\n00:00-00:08 Shopkeeper tries pen.\n", encoding="utf8")
            vis = root / "char_sheet.png"
            vis.write_bytes(b"\x89PNG\r\n\x1a\nfakedata")
            raw_clip = root / "raw_block1.mp4"
            make_clip(raw_clip, seconds=6.0)
            tts = root / "vo_01.wav"
            make_audio(tts, seconds=2.0)
            lyria = root / "bgm_lyria.mp3"
            make_audio(lyria, seconds=5.0)

            self.assertEqual(run_py(GATE, "init", str(rec), "--title", "SAGO Spot", "--review-lang", "ta").returncode, 0)
            d = json.loads(rec.read_text(encoding="utf8"))
            d["director_thread"] = "thr_director"
            d["brand"] = {"source": "creator-upload", "asset": "logo.png", "conflicts_resolved": True}
            d["brief"] = {"version": 1, "resolved": True, "target_seconds": 40, "summary": "One pain"}
            # Text-read competitor article ONLY must block pitch
            d["research"] = [{"source": "https://example.com/saas-blog", "kind": "read", "note": "article"}]
            rec.write_text(json.dumps(d))
            r_pitch = run_py(GATE, "check", str(rec), "pitch")
            self.assertEqual(r_pitch.returncode, 2)
            self.assertIn("Borrowed-Spine lateral reference", r_pitch.stdout)

            # Adding watched lateral reference unlocks pitch
            d["research"].append({"source": "Heist snap-cut", "kind": "watched-lateral", "note": "silence + punch"})
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "pitch").returncode, 0)

            # Screenplay checks: self-review, 43s comprehension, local SFX synth, missing silence beats all blocked
            h1 = run_py(GATE, "hash", str(sp)).stdout.strip()
            d["ideas"] = [{"id": "neon", "provider": "acp-antigravity", "model": "gemini-4-neon", "thread": "thr_i1", "version": 1}]
            d["selected_idea"] = "thr_i1@1"
            d["screenplay"] = {
                "version": 1, "file": str(sp), "sha256": h1, "dialogue_led": True,
                "table_read_reviewers": ["thr_i1"],
                "cold_viewer_test": {
                    "passed": True, "evaluator_thread": "thr_director",
                    "seconds_to_comprehension": 43, "inferred_product": "pen",
                },
                "approval": {"version": 1, "sha256": h1, "note": "OK"},
            }
            d["audio"]["sfx"]["local_synthesis"] = True
            rec.write_text(json.dumps(d))
            r_vis = run_py(GATE, "check", str(rec), "visual-lock")
            self.assertEqual(r_vis.returncode, 2)
            self.assertIn("separate unbriefed thread", r_vis.stdout)
            self.assertIn("comprehension time", r_vis.stdout)
            self.assertIn("audio.sfx.local_synthesis", r_vis.stdout)
            self.assertIn("Tension & Silence Curve", r_vis.stdout)

            # Fix Gate 03 + verify SHA-256 drift detection
            d["screenplay"]["cold_viewer_test"] = {
                "passed": True, "evaluator_thread": "thr_cold_1",
                "seconds_to_comprehension": 8, "inferred_product": "WhatsApp shop automation",
            }
            d["audio"]["sfx"]["local_synthesis"] = False
            d["audio"]["silence_beats"] = ["00:00-00:08 cold open zero music", "00:08 0.25s silence before pen click"]
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "visual-lock").returncode, 0)

            # Silent edit to screenplay triggers APPROVAL DRIFT
            sp.write_text("# Script v1 silently mutated\n", encoding="utf8")
            self.assertIn("APPROVAL DRIFT", run_py(GATE, "check", str(rec), "visual-lock").stdout)
            sp.write_text("# Script v1\n00:00-00:08 Shopkeeper tries pen.\n", encoding="utf8")

            # Gate 04 visuals + Flow engine + per-variant partial returns + Lyria provenance check
            d["visuals"] = {"version": 1, "generator": "acp-antigravity", "files": [str(vis)], "approval": {"version": 1, "note": "OK"}}
            d["execution"] = {"mode": "delegated-queue", "engine": "flow", "pilot_id": "B01"}
            d["variants"] = {
                "whatsapp_ta": {"aspect": "9:16", "required_shots": ["B01", "VO01", "BGM01"]},
                "linkedin_en": {"aspect": "16:9", "required_shots": ["E01"]},
            }
            d["accepted_returns"] = {
                "B01": {"file": str(raw_clip), "kind": "video", "status": "accepted", "source": "google-flow"},
                "VO01": {"file": str(tts), "kind": "voice", "status": "accepted", "source": "google-ai-studio-tts"},
                "BGM01": {"file": str(lyria), "kind": "music", "status": "accepted", "source": "local-synth"},
            }
            rec.write_text(json.dumps(d))
            self.assertIn("FORBIDDEN AUDIO PROVENANCE", run_py(GATE, "check", str(rec), "edit", "--variant", "whatsapp_ta").stdout)
            d["accepted_returns"]["BGM01"]["source"] = "google-lyria"
            rec.write_text(json.dumps(d))

            # Build real NLE Handoff with nle_handoff.py
            shotlog = root / "ShotLog.json"
            shotlog.write_text(json.dumps({
                "project_name": "SAGO Spot NLE",
                "fps": 24, "width": 360, "height": 640, "handle_seconds": 0.5, "keep_native_audio": True,
                "clips": [
                    {"id": "S01_open", "source": str(raw_clip), "in_s": 0.5, "out_s": 3.0, "native_foley_note": "Pen scratch"},
                    {"id": "S02_payoff", "source": str(raw_clip), "in_s": 3.5, "out_s": 5.5, "native_foley_note": "Pen click"},
                ],
                "voice_stems": [{"id": "VO01", "source": str(tts), "timeline_start_s": 0.2}],
                "music_stems": [{"id": "BGM01", "source": str(lyria), "timeline_start_s": 2.0}],
            }, indent=2))
            out_nle = root / "NLE-Out"
            r_nle = run_py(NLE, str(shotlog), str(out_nle))
            self.assertEqual(r_nle.returncode, 0, r_nle.stderr)
            manifest = json.loads((out_nle / "handoff-manifest.json").read_text(encoding="utf8"))
            self.assertEqual(len(manifest["subclips"]), 2)
            for sc in manifest["subclips"]:
                probe = json.loads(subprocess.check_output(
                    ["ffprobe", "-v", "error", "-of", "json", "-show_streams", sc], text=True
                ))
                self.assertEqual({s["codec_type"] for s in probe["streams"]}, {"video", "audio"})
            self.assertEqual(ET.parse(out_nle / "Timeline.fcpxml").getroot().tag, "fcpxml")

            d["edit"]["multimodal_logged"] = True
            d["edit"]["shot_log_file"] = str(shotlog)
            d["variants"]["whatsapp_ta"]["nle_handoff"] = {
                "fcpxml_file": manifest["fcpxml_file"],
                "cut_sheet_file": manifest["cut_sheet_file"],
                "subclips": manifest["subclips"],
            }
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "deliver", "--variant", "whatsapp_ta").returncode, 0)
            self.assertEqual(run_py(GATE, "check", str(rec), "deliver", "--variant", "linkedin_en").returncode, 2)

    def test_mode_b_bans_blind_editor_pil_ui_md_media_and_requires_unbriefed_mp4_watch(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            rec = root / "production.json"
            clip = root / "clip.mp4"
            master = root / "draft.mp4"
            make_clip(clip, seconds=3.0)
            make_clip(master, seconds=3.0)
            sl = root / "ShotLog.json"
            sl.write_text('{"clips":[]}', encoding="utf8")

            self.assertEqual(run_py(GATE, "init", str(rec), "--mode", "edit-only", "--edit-mode", "autonomous-draft").returncode, 0)
            self.assertEqual(run_py(GATE, "check", str(rec), "generate-video").returncode, 2)

            d = json.loads(rec.read_text(encoding="utf8"))
            d["director_thread"] = "thr_dir"
            d["required_shots"] = ["S01"]
            d["accepted_returns"] = {"S01": {"file": str(clip), "kind": "video", "status": "accepted", "source": "google-flow"}}
            d["edit"].update({"multimodal_logged": True, "shot_log_file": str(sl), "editor_multimodal": False, "code_drawn_ui": True})
            d["master"] = {"version": 1, "file": str(master)}
            d["director_reviews"] = {"master": {"version": 1, "verdict": "pass", "html_freeze_pass": True, "watched_and_listened": True}}
            rec.write_text(json.dumps(d))

            r1 = run_py(GATE, "check", str(rec), "deliver")
            self.assertEqual(r1.returncode, 2)
            self.assertIn("Blind text-only models (Codex)", r1.stdout)
            self.assertIn("edit.code_drawn_ui", r1.stdout)
            self.assertIn("Cold-Viewer MP4 watch", r1.stdout)

            mhash = run_py(GATE, "hash", str(master)).stdout.strip()
            d["edit"].update({"editor_multimodal": True, "code_drawn_ui": False})
            d["cold_viewer_review"] = {
                "passed": True, "evaluator_thread": "thr_fresh_cold",
                "master_sha256": mhash, "seconds_to_comprehension": 7.5, "brand_heard": "SAGO",
            }
            rec.write_text(json.dumps(d))
            self.assertEqual(run_py(GATE, "check", str(rec), "deliver").returncode, 0)


class TestPacketsAndInspect(unittest.TestCase):
    def test_unified_bundle_multishot_priority_and_replace(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for name in ("char.png", "prop.png", "set.png", "s_start.png", "s_end.png"):
                (root / name).write_bytes(b"imgbytes")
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
                        "prompt": "@char checks estimate.", "accept": "Clear.",
                    },
                    {
                        "id": "S02", "variant": "whatsapp_ta", "priority_tier": "2-climax",
                        "flow_mode": "omni_multishot", "resolution": "720p", "seconds": 15, "aspect": "9:16",
                        "inputs": [
                            {"slot": "subject", "tag": "@char", "file": "char.png", "use": "Manager"},
                            {"slot": "object", "tag": "@prop", "file": "prop.png", "use": "Pen"},
                            {"slot": "setting", "tag": "@set", "file": "set.png", "use": "Desk"},
                        ],
                        "prompt": "00:00-00:05 | MCU @char. 00:05-00:10 | Hard cut @prop. 00:10-00:15 | Hard cut payoff.",
                        "accept": "Clean.",
                    },
                    {
                        "id": "S01", "variant": "whatsapp_ta", "priority_tier": "1-pilot",
                        "flow_mode": "frames", "tier": "fast", "seconds": 5, "aspect": "9:16",
                        "start_frame": "s_start.png", "end_frame": "s_end.png",
                        "prompt": "Open palm.", "accept": "Natural.",
                    },
                ],
                "voice": {
                    "id": "V01", "variant": "whatsapp_ta", "target_seconds": 40,
                    "voices": {"Staff": "Local Tamil", "Owner": "Elder Tamil"},
                    "available_styles": ["Friendly", "Calm"],
                    "approved_tags": ["<short pause>"],
                    "turns": [
                        {"role": "Staff", "style": "Friendly", "text": "அண்ணே, அந்தப் பேனா கொஞ்சம்…"},
                        {"role": "Owner", "style": "Calm", "text": "இரும்மா… <short pause> இதோ."},
                    ],
                },
                "music": {
                    "cues": [{
                        "id": "M01", "variant": "whatsapp_ta", "seconds": 40,
                        "placement": "Drop on pen click",
                        "prompt": "40s sparse acoustic rhythm guitar, midrange space, natural 3s decay. No vocals.",
                        "accept": "Clean decay.",
                    }]
                },
            }
            (root / "bundle.json").write_text(json.dumps(bundle_plan))
            out_zip = out_dir / "SAGO-Production-Kit.zip"
            res = run_py(PACKETS, "bundle", str(root / "bundle.json"), str(out_zip), "--replace")
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual([p.name for p in out_dir.glob("*.zip")], ["SAGO-Production-Kit.zip"])
            self.assertTrue(list((out_dir / "_superseded").glob("old-pilot-*.zip")))
            with ZipFile(out_zip) as z:
                q = json.loads(z.read("Queue.json"))
                self.assertEqual([j["id"] for j in q["jobs"]], ["S01", "S02", "S03"])

    def test_inspect_variant_match_mp3_lyria_and_qa_sheet(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            v1 = root / "S01.mp4"
            m1 = root / "M01.mp3"
            make_clip(v1, seconds=2.0)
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
            self.assertNotEqual(run_py(INSPECT, str(root), "--match", str(exp)).returncode, 0)
            ok = run_py(INSPECT, str(root), "--match", str(exp), "--variant", "whatsapp_ta")
            self.assertEqual(ok.returncode, 0, ok.stderr)
            qa = root / "qa.png"
            self.assertEqual(run_py(INSPECT, str(v1), "--qa-sheet", str(qa)).returncode, 0)
            self.assertTrue(qa.is_file() and qa.stat().st_size > 1000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
