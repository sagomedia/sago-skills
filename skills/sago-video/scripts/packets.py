#!/usr/bin/env python3
"""Package ONE paste-ready Flow Agent Master Prompt (or Muse/Voice/Lyria/Bundle kit) offline.

v5 Improvements:
- Emits ONE single copy-pasteable `00-FLOW-AGENT-MASTER-PROMPT.txt` (never 5-7 separate .txt files!)
  instructing Flow Agent to generate N separate standalone video clips in one batch (auto-batched
  at <=5 clips per file to prevent silent 360p downgrades & dropped final clips).
- NEVER hardcodes Veo vs Omni 1.2 Flash inside clip prompts; ends EVERY Flow master prompt with
  EXACTLY TWO editable creator fill-in lines (`MODEL = ...` / `SETTINGS = ...`) and nothing after.
- Injects locked PROJECT-BRIEF.md verbatim when `--record production.json` is passed.
- Fixes `voice.sessions[].lines[]` dialogue parsing and native-audio expectation tracking.
- Supports `--only ID1,ID2` for fast delta retakes, folder output + optional `--zip`, and `--replace`.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
import re
import shutil
import tempfile
import time
from zipfile import ZIP_DEFLATED, ZipFile

IMAGE_EXTS = (".jpeg", ".jpg", ".png", ".webp")
VIDEO_EXTS = (".mp4", ".mov", ".mkv", ".webm")
AUDIO_EXTS = (".wav", ".mp3", ".m4a", ".flac", ".aac", ".ogg", ".opus")
PRIORITY_ORDER = {"1-pilot": 1, "2-climax": 2, "3-proof": 3, "4-support": 4, "5-secondary": 5}
FORBIDDEN_MODEL_RE = re.compile(r"\b(?:veo\s*3(?:\.\d)?|omni\s*(?:flash)?\s*1\.2|gemini\s+omni|veo\s+fast|veo\s+quality)\b", re.I)
MAX_CLIPS_PER_FLOW_BATCH = 5


def req_str(value, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Expected non-empty {field}.")
    return value


def valid_id(value) -> str:
    name = req_str(value, "ID")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name):
        raise ValueError(f"Invalid ID {name!r}. Use letters, digits, dash, or underscore.")
    return name


def req_list(data: dict, key: str) -> list[dict]:
    items = data.get(key)
    if not isinstance(items, list) or not items or not all(isinstance(x, dict) for x in items):
        raise ValueError(f"Provide a non-empty list of objects named {key}.")
    return items


def local_file(root: Path, rel_name, suffixes: tuple[str, ...], key: str) -> Path:
    src = Path(req_str(rel_name, f"file for {key}"))
    if src.is_absolute():
        path = src.resolve()
        if not path.is_file() or path.stat().st_size == 0:
            raise ValueError(f"Missing or empty file for {key}: {rel_name}")
    else:
        if ".." in src.parts or not src.parts:
            raise ValueError(f"Choose a valid file inside the plan directory for {key}.")
        path = (root / src).resolve()
        if not path.is_file() or not path.is_relative_to(root) or path.stat().st_size == 0:
            raise ValueError(f"Missing, empty, or external file for {key}: {rel_name}")
    if path.suffix.lower() not in suffixes:
        raise ValueError(f"Unexpected file type for {key}: {path.suffix}")
    return path


def load_project_brief(record_path: Path | None, data: dict, root: Path) -> str:
    if isinstance(data.get("project_brief_text"), str) and data["project_brief_text"].strip():
        return data["project_brief_text"].strip()
    if record_path is not None:
        rec = json.loads(record_path.read_text(encoding="utf-8-sig"))
        truth = rec.get("project_truth") or {}
        bf_raw = truth.get("brief_file")
        if bf_raw:
            bp = Path(bf_raw)
            bp = bp if bp.is_absolute() else (record_path.resolve().parent / bp)
            if bp.is_file():
                return bp.read_text(encoding="utf8").strip()
        if truth.get("brand") or truth.get("sells"):
            return (
                f"Brand: {truth.get('brand', '')} | Sells: {truth.get('sells', '')} | "
                f"Audience: {truth.get('audience', '')} | Format: {truth.get('creator_request', '')} | "
                f"Takeaway: {truth.get('takeaway_en', '')} | CTA: {truth.get('cta', '')}"
            )
    if data.get("brief_file"):
        bp = local_file(root, data["brief_file"], (".md", ".txt"), "brief_file")
        return bp.read_text(encoding="utf8").strip()
    return f"Project: {data.get('title', 'Commercial')} — Generate clean, literal, audience-clear coverage."


def validate_dialogue(data: dict, item: dict) -> str:
    tags = data.get("approved_tags", [])
    if not isinstance(tags, list) or not all(
            isinstance(t, str) and re.fullmatch(r"<[a-z]+(?: [a-z]+)*>", t) for t in tags):
        raise ValueError("approved_tags must be literal verified inline tags such as <short pause>.")
    role = req_str(item.get("role"), "role").strip()
    clean = req_str(item.get("text"), "text")
    for tag in tags:
        clean = clean.replace(tag, "")
    if re.search(r"^\s*(?:Speaker\s*\d+|" + re.escape(role) + r")\s*[:–-]", clean, re.I | re.M):
        raise ValueError("Keep speaker/role labels outside dialogue text.")
    if not clean.strip() or re.search(r"[<>\[\]]", clean):
        raise ValueError("Empty dialogue, unapproved tag, or bracketed direction inside speech text.")
    return clean.strip()


def collect_all_lines(data: dict) -> list[dict]:
    """Collect linked speech lines from top-level lines[] AND voice.sessions[].lines[] (fixes v4 lost cues!)."""
    raw_lines: list[tuple[dict, dict]] = []
    if "lines" in data and isinstance(data["lines"], list):
        for x in data["lines"]:
            raw_lines.append((data, x))
    voice = data.get("voice")
    if isinstance(voice, dict):
        if isinstance(voice.get("lines"), list):
            for x in voice["lines"]:
                raw_lines.append((voice, x))
        if isinstance(voice.get("sessions"), list):
            for sess in voice["sessions"]:
                if isinstance(sess, dict) and isinstance(sess.get("lines"), list):
                    for x in sess["lines"]:
                        raw_lines.append((sess, x))
    out, seen = [], set()
    for owner, item in raw_lines:
        if not isinstance(item, dict):
            continue
        cid = valid_id(item.get("id"))
        sid = valid_id(item.get("shot"))
        if cid.casefold() in seen:
            continue
        seen.add(cid.casefold())
        mode = item.get("mode")
        if mode not in ("native", "sync", "offscreen", "narration"):
            raise ValueError(f"Invalid speech mode {mode!r} for {cid}.")
        for f in ("role", "text", "timing", "delivery"):
            req_str(item.get(f), f)
        if mode == "native" and item.get("audio"):
            raise ValueError(f"{cid} uses native speech; do not attach a duplicate audio file.")
        out.append({**item, "id": cid, "shot": sid, "words": validate_dialogue(owner, item)})
    return out


def cue_summary(cue: dict) -> str:
    labels = {
        "sync": "On camera, audio-driven lip sync",
        "native": "On camera, native speech",
        "offscreen": "Off screen (speaker out of frame — NEVER place over speaker's closed mouth)",
        "narration": "Narration (no on-camera lip movement)",
    }
    return f"{cue['shot']} / {cue['id']} • {labels[cue['mode']]} • {cue['timing']} • {cue['delivery']}"


def apply_speech(key: str, prompt: str, cues: list[dict], folder: Path, root: Path, allow_audio_sync: bool) -> str:
    if not cues:
        return prompt
    visible = [c for c in cues if c["mode"] in ("sync", "native")]
    if visible and re.search(r"\b(silent|no (?:speech|dialogue|talking|lip movement)|mouth (?:closed|quiet|still))\b", prompt, re.I):
        raise ValueError(f"Conflicting silent direction on speaking shot {key}.")
    if len({c["mode"] for c in visible}) > 1:
        raise ValueError(f"Use one speech source per shot {key}.")
    notes = [prompt]
    for c in cues:
        if c["mode"] in ("offscreen", "narration"):
            notes.append(f"AUDIO NOTE ({c['id']}): {c['role']} speaks off-camera/VO later ({c['timing']}). Keep visible people listening silently; preserve native room tone.")
            continue
        notes.append(f"SPOKEN LINE ({c['id']}): Only {c['role']} speaks once, mouth clearly visible, synchronized lips. Exact words: \"{c['words']}\"")
        if c["mode"] == "sync":
            if not allow_audio_sync:
                raise ValueError(f"{key}: audio-driven WAV lip-sync ({c['id']}) requires Muse — switch to native or offscreen for Flow.")
            if not c.get("audio"):
                raise ValueError(f"Wait for approved audio {c['id']} before packing {key}.")
            src = local_file(root, c["audio"], AUDIO_EXTS, c["id"])
            aud_dir = folder / "audio"
            aud_dir.mkdir(exist_ok=True)
            dest = aud_dir / f"{key}-{c['id']}{src.suffix.lower()}"
            shutil.copyfile(src, dest)
            notes.append(f"Lip sync strictly to {dest.relative_to(folder).as_posix()} at recorded pace. No new voice.")
        else:
            notes.append("Return original video with clean synchronized speech audio attached.")
    return "\n".join(notes)


def write_expected(path: Path, rows: list[list]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "kind", "target_seconds", "required", "return_file", "priority", "aspect", "acceptance", "native_audio", "variant"])
        for r in rows:
            w.writerow(r)


def build_voice_sheet(voice_data: dict, folder: Path, expected_rows: list[list] | None = None) -> int:
    """Write ONE clean consolidated Voice.md + copy-ready speaker .txt files for Google AI Studio TTS."""
    folder.mkdir(parents=True, exist_ok=True)
    sessions = voice_data["sessions"] if "sessions" in voice_data else [voice_data]
    md = [
        "# Google AI Studio (Gemini 3.8 Flash TTS) — Consolidated Recording Sheet",
        "",
        "1. Open the shared AI Studio tab read-only first; keep model & Temperature (1) unchanged; **Filler words OFF**.",
        "2. Filter voices by requirement (never search by name); drop Language filter if Tamil/Indian-English isn't listed.",
        "3. Set a live **Style preset** on every block; paste **ONLY** verbatim dialogue into speech boxes.",
        "4. Audition brand & town pronunciations by ear before locking final edit timings.",
        "",
    ]
    total_blocks = 0
    for s_idx, sess in enumerate(sessions, 1):
        sid = valid_id(sess.get("id", f"V{s_idx:02d}"))
        styles = sess.get("available_styles", ["Friendly", "Professional", "Energetic", "Calm", "Dramatic"])
        linked = collect_all_lines({"lines": sess.get("lines", []), "approved_tags": sess.get("approved_tags", [])}) if "lines" in sess else []
        turns = [x for x in linked if x["mode"] != "native"] if linked else req_list(sess, "turns")
        if not turns:
            continue
        plan, roles = [], {}
        for item in turns:
            role = req_str(item.get("role"), "role").strip()
            num = roles.setdefault(role, len(roles) + 1)
            if num > 2:
                raise ValueError(f"Voice session {sid}: AI Studio supports max 2 alternating speakers per session.")
            style = req_str(item.get("style"), "style")
            if style not in styles:
                raise ValueError(f"Voice session {sid}: style {style!r} not in available_styles.")
            if not linked:
                validate_dialogue(sess, item)
            if plan and plan[-1]["role"] == role:
                if plan[-1]["style"] != style:
                    raise ValueError(f"Voice session {sid}: consecutive lines for {role} require matching style preset.")
                plan[-1]["text"] += "\n" + item["text"]
            else:
                plan.append({"speaker": num, "role": role, "style": style, "text": item["text"]})
            if linked:
                plan[-1].setdefault("cues", []).append(item)
        profiles = sess.get("voices", {})
        if not isinstance(profiles, dict) or set(profiles) != set(roles):
            raise ValueError(f"Voice session {sid}: provide voices{{}} entries for every role {sorted(roles)}.")
        md.append(f"## Session {sid} -> Save uncut WAV as `{sid}.wav`")
        for b_idx, blk in enumerate(plan, 1):
            total_blocks += 1
            txt_name = f"{sid}-{b_idx:02d}-speaker-{blk['speaker']}.txt"
            (folder / txt_name).write_text(blk["text"], encoding="utf8")
            md.append(f"### Block {b_idx:02d} | Speaker {blk['speaker']} ({blk['role']}) | Preset: `{blk['style']}`")
            md.append(f"- **Voice filter target:** {req_str(profiles[blk['role']], 'voice profile')}")
            md.append(f"- **Copy-ready file:** `{txt_name}`")
            if linked:
                for c in blk["cues"]:
                    md.append(f"- **Direction (do NOT paste):** {cue_summary(c)}")
            md.extend(["```text", blk["text"], "```", ""])
        dur = float(sess.get("target_seconds", 30))
        variant = str(sess.get("variant", "primary"))
        row = [sid, "voice", dur, "yes", f"{sid}.wav", s_idx, "", "Exact dialogue & verified pronunciation", "no", variant]
        if expected_rows is not None:
            expected_rows.append(row)
        else:
            write_expected(folder / "Expected.csv", [row])
    (folder / "Voice.md").write_text("\n".join(md), encoding="utf8")
    return total_blocks


def build_audio_cues(data: dict, folder: Path, kind: str, expected_rows: list[list] | None = None) -> int:
    folder.mkdir(parents=True, exist_ok=True)
    cues = req_list(data, "cues")
    if kind == "music":
        for item in cues:
            if item.get("file") or item.get("local_wav") or item.get("local_mp3"):
                raise ValueError("FORBIDDEN: Lyria music packets carry prompts ONLY — never local synthesized WAV/MP3 files.")
    md = [
        "# Google Lyria — Instrumental Music Prompts (LYRIA ONLY)" if kind == "music" else "# Hero SFX Prompts (Real / Dry Recordings Only)",
        "",
        ("Generate exclusively in **Google Lyria**. Leave lyrics blank. Keep native `.mp3`/`.wav` untouched. NEVER synthesize local music."
         if kind == "music" else "Dry isolated single contact events with clean decay. No voices or music."),
        "",
    ]
    seen, rows = set(), []
    for idx, item in enumerate(cues, 1):
        key = valid_id(item.get("id"))
        if key.casefold() in seen:
            raise ValueError(f"Duplicate cue ID {key}.")
        seen.add(key.casefold())
        sec = float(item["seconds"])
        if not math.isfinite(sec) or sec <= 0:
            raise ValueError(f"Invalid seconds for {key}.")
        required = bool(item.get("required", True))
        prompt = req_str(item.get("prompt"), "prompt")
        placement = req_str(item.get("placement"), "placement")
        accept = req_str(item.get("accept"), "accept")
        variant = str(item.get("variant", "primary"))
        md.extend([
            f"## {key} ({sec:g}s | {variant}) -> Save as `{key}{'.mp3' if kind == 'music' else '.wav'}`",
            f"- **Placement:** {placement}",
            f"- **Pass test:** {accept}",
            "```text",
            prompt,
            "```",
            "",
        ])
        ext = ".mp3" if kind == "music" else ".wav"
        rows.append([key, "music" if kind == "music" else "audio", sec, "yes" if required else "no", f"{key}{ext}", idx, "", accept, "no", variant])
    (folder / ("Music.md" if kind == "music" else "SFX.md")).write_text("\n".join(md), encoding="utf8")
    if expected_rows is not None:
        expected_rows.extend(rows)
    else:
        write_expected(folder / "Expected.csv", rows)
    return len(cues)


def normalize_shots(data: dict, only_ids: set[str] | None = None) -> list[dict]:
    shots = data.get("jobs") if isinstance(data.get("jobs"), list) else data.get("shots")
    if not isinstance(shots, list) or not shots or not all(isinstance(x, dict) for x in shots):
        raise ValueError("Provide a non-empty list of clip objects in shots[] or jobs[].")
    ordered = sorted(
        enumerate(shots),
        key=lambda pair: (PRIORITY_ORDER.get(pair[1].get("priority_tier", "3-proof"), 3), pair[0]),
    )
    out = [s for _, s in ordered]
    if only_ids:
        wanted = {x.casefold() for x in only_ids}
        out = [s for s in out if valid_id(s.get("id")).casefold() in wanted]
        if not out:
            raise ValueError(f"--only matched zero clip IDs from {sorted(only_ids)}.")
    return out


def stage_ref_file(src_path: Path, refs_dir: Path, ref_cache: dict[Path, str], rel_prefix: str) -> str:
    if src_path not in ref_cache:
        refs_dir.mkdir(parents=True, exist_ok=True)
        dest = refs_dir / src_path.name
        if dest.exists() and dest.read_bytes() != src_path.read_bytes():
            dest = refs_dir / f"{len(ref_cache)+1:02d}_{src_path.name}"
        shutil.copyfile(src_path, dest)
        ref_cache[src_path] = f"{rel_prefix}/{dest.name}" if rel_prefix else dest.name
    return ref_cache[src_path]


def render_flow_master(
    data: dict,
    shots: list[dict],
    speech: list[dict],
    folder: Path,
    root: Path,
    project_brief: str,
    ref_cache: dict[Path, str],
    refs_dir: Path,
    ref_prefix: str,
    expected_rows: list[list] | None = None,
    allow_model_names: bool = False,
) -> int:
    """Emit ONE copy-pasteable 00-FLOW-AGENT-MASTER-PROMPT.txt (or Batch-A/B if >5 clips) with last-2-lines model slots."""
    seen: set[str] = set()
    rows: list[list] = []
    clip_records: list[dict] = []
    ref_map_lines: dict[str, str] = {}

    for idx, item in enumerate(shots, 1):
        key = valid_id(item.get("id"))
        if key.casefold() in seen:
            raise ValueError(f"Duplicate shot ID {key}.")
        seen.add(key.casefold())
        sec = float(item["seconds"])
        if not math.isfinite(sec) or sec <= 0 or sec > 15:
            raise ValueError(f"Flow clip {key} seconds must be >0 and <=15 (got {sec}).")
        aspect = req_str(item.get("aspect", "9:16"), "aspect")
        if not re.fullmatch(r"[1-9][0-9]*:[1-9][0-9]*", aspect):
            raise ValueError(f"Invalid aspect {aspect!r} for {key}.")
        required = bool(item.get("required", True))
        accept = req_str(item.get("accept"), "accept")
        variant = str(item.get("variant", "primary"))
        keep_native = bool(item.get("keep_native_audio", True))

        # Support either raw prompt string OR structured beats[]
        if item.get("beats") and isinstance(item["beats"], list):
            beat_lines = []
            for b in item["beats"]:
                beat_lines.append(f"{b['start']}–{b['end']}s | {b['action']}")
            raw_prompt = "\n".join(beat_lines)
        else:
            raw_prompt = req_str(item.get("prompt"), "prompt")

        if not allow_model_names and FORBIDDEN_MODEL_RE.search(raw_prompt):
            raise ValueError(
                f"Clip {key} prompt hardcodes a video model name (Veo/Omni/Flash). "
                "Keep clip prompts model-agnostic; creator sets the model on the last 2 lines."
            )

        cues = [c for c in speech if c["shot"] == key]
        body = apply_speech(key, raw_prompt, cues, folder, root, allow_audio_sync=False)

        # Collect attached references (pre-cropped files)
        ref_names: list[str] = []
        ref_specs = list(item.get("inputs") or [])
        if item.get("start_frame"):
            ref_specs.append({"file": item["start_frame"], "tag": "opening_anchor", "use": "Opening framing anchor"})
        if item.get("end_frame"):
            ref_specs.append({"file": item["end_frame"], "tag": "closing_anchor", "use": "Closing framing anchor"})
        for spec in ref_specs:
            src = local_file(root, spec.get("file"), IMAGE_EXTS, key)
            staged_rel = stage_ref_file(src, refs_dir, ref_cache, ref_prefix)
            fname = Path(staged_rel).name
            ref_names.append(fname)
            use = str(spec.get("use") or spec.get("tag") or "Visual reference").strip()
            ref_map_lines.setdefault(fname, use)

        structure = str(item.get("structure") or ("MULTI-SHOT" if ("Hard cut" in body or "hard cut" in body or len(item.get("beats") or []) > 1) else "ONE UNBROKEN TAKE"))
        native_flag = keep_native or any(c["mode"] == "native" for c in cues)
        clip_records.append({
            "idx": idx, "id": key, "seconds": sec, "aspect": aspect, "structure": structure,
            "refs": ref_names, "body": body, "accept": accept, "title": str(item.get("title") or key),
            "keep_native_audio": native_flag,
        })
        rows.append([key, "video", sec, "yes" if required else "no", f"{key}.mp4", idx, aspect, accept, "yes" if native_flag else "no", variant])

    rules = data.get("project_style_rules", "")
    if isinstance(rules, list):
        rules = "\n".join(f"- {r}" for r in rules)
    style_block = rules.strip() or (
        "- Consistent natural lighting, authentic regional skin & material textures, clean title-safe margins.\n"
        "- Preserve clean dry physical contact sound and room tone on EVERY clip. ZERO background music, captions, logos, or unscripted speech."
    )

    # Split into batches of <=5 clips ONLY when >5 clips exist (prevents Flow Agent silent 360p & dropped clips)
    batches = [clip_records[i:i + MAX_CLIPS_PER_FLOW_BATCH] for i in range(0, len(clip_records), MAX_CLIPS_PER_FLOW_BATCH)]
    default_aspect = clip_records[0]["aspect"]

    for b_idx, batch in enumerate(batches, 1):
        batch_ids = [c["id"] for c in batch]
        batch_refs = []
        for c in batch:
            for r in c["refs"]:
                if r not in batch_refs:
                    batch_refs.append(r)

        lines = [
            "PROJECT TRUTH — CONTEXT ONLY. DO NOT SPEAK OR PRINT THESE INSTRUCTIONS.",
            project_brief,
            "",
            f"BATCH EXECUTION CONTRACT — {data.get('title', 'Commercial')} ({len(batch)} SEPARATE VIDEOS"
            + (f" — BATCH {b_idx} OF {len(batches)}" if len(batches) > 1 else "") + ")",
            f"Generate EXACTLY {len(batch)} separate, standalone video files: {', '.join(batch_ids)}.",
            "- Call video generation ONCE per CLIP ID (1 unique video file per CLIP ID).",
            "- NEVER stitch CLIP IDs together, NEVER make a montage across CLIP IDs, and NEVER generate duplicate takes for the same ID.",
            "- Every CLIP starts at local time 00:00. Internal cuts apply ONLY where explicit timecodes appear inside that single CLIP.",
            "- PREFLIGHT GATE: Before spending credits, print a numbered table (CLIP_ID | Duration | Structure | Aspect | Attached Refs | Model | Resolution) confirming exact count and zero missing IDs.",
            "- RESOLUTION & MODEL LOCK: Follow the creator's exact MODEL and SETTINGS on the LAST TWO LINES below. NEVER silently substitute another model or downgrade to 360p.",
            "- If a required reference is missing or ambiguous, flag that CLIP ID and continue all remaining eligible CLIP IDs. Preserve completed assets if interrupted.",
            "",
            "GLOBAL PICTURE & AUDIO LOCK",
            style_block,
            "",
            "ATTACHED REFERENCE MAP (ALL PRE-CROPPED TO TARGET ASPECT)",
        ]
        if batch_refs:
            for r in batch_refs:
                lines.append(f"- {r} = {ref_map_lines.get(r, 'Visual reference')}")
        else:
            lines.append("- None (text-only visual generation)")
        lines.append("")

        for local_n, c in enumerate(batch, 1):
            ref_str = ", ".join(c["refs"]) if c["refs"] else "None"
            lines.extend([
                f"CLIP {local_n} | {c['id']}.mp4 | {c['seconds']:g}s | {c['aspect']} | {c['structure']} | Refs: {ref_str}",
                c["body"],
                f"PASS: {c['accept']}",
                "",
            ])

        lines.extend([
            "DELIVERY",
            f"Return {len(batch)} separate original videos ({', '.join(f'{i}.mp4' for i in batch_ids)}) with native audio attached.",
            "Report each generated filename mapped 1:1 to its CLIP ID, actual resolution, duration, and any skipped/failed ID. Do not assemble an edit.",
            "",
            "MODEL = [Fill exact model — e.g., Gemini Omni 1.2 Flash for ALL clips | overrides: NONE]",
            f"SETTINGS = [Fill exact resolution, aspect & takes — e.g., 1080p (never 360p), {default_aspect}, 1 take per clip]",
        ])
        out_name = (
            "00-FLOW-AGENT-MASTER-PROMPT.txt"
            if len(batches) == 1
            else f"00-FLOW-AGENT-MASTER-PROMPT-BATCH-{chr(64 + b_idx)}.txt"
        )
        (folder / out_name).write_text("\n".join(lines) + "\n", encoding="utf8")

    if expected_rows is not None:
        expected_rows.extend(rows)
    else:
        write_expected(folder / "Expected.csv", rows)
    return len(clip_records)


def pack_muse(
    data: dict,
    shots: list[dict],
    speech: list[dict],
    folder: Path,
    root: Path,
    project_brief: str,
    ref_cache: dict[Path, str],
    refs_dir: Path,
    ref_prefix: str,
    expected_rows: list[list] | None = None,
) -> int:
    folder.mkdir(parents=True, exist_ok=True)
    lines = [
        "PROJECT TRUTH — CONTEXT ONLY. DO NOT SPEAK OR PRINT.",
        project_brief,
        "",
        f"# Muse Video 2 — Master Prompt Sheet ({len(shots)} Separate Clips)",
        "",
    ]
    seen, rows = set(), []
    for idx, item in enumerate(shots, 1):
        key = valid_id(item.get("id"))
        if key.casefold() in seen:
            raise ValueError(f"Duplicate shot ID {key}.")
        seen.add(key.casefold())
        sec = float(item["seconds"])
        if not math.isfinite(sec) or sec <= 0 or sec > 30:
            raise ValueError(f"Muse shot {key} seconds must be >0 and <=30 (got {sec}).")
        aspect = req_str(item.get("aspect", "9:16"), "aspect")
        accept = req_str(item.get("accept"), "accept")
        variant = str(item.get("variant", "primary"))
        keep_native = bool(item.get("keep_native_audio", True))
        raw_prompt = req_str(item.get("prompt"), "prompt") if "prompt" in item else "\n".join(f"{b['start']}–{b['end']}s | {b['action']}" for b in req_list(item, "beats"))
        cues = [c for c in speech if c["shot"] == key]
        body = apply_speech(key, raw_prompt, cues, folder, root, allow_audio_sync=True)

        attach = []
        ref_specs = list(item.get("inputs") or [])
        if item.get("source"):
            ref_specs.append({"file": item["source"], "slot": "subject", "use": "Primary visual anchor"})
        if item.get("start_frame"):
            ref_specs.append({"file": item["start_frame"], "slot": "first", "use": "Opening frame"})
        if item.get("end_frame"):
            ref_specs.append({"file": item["end_frame"], "slot": "last", "use": "Closing frame"})
        for n, spec in enumerate(ref_specs, 1):
            src = local_file(root, spec.get("file"), VIDEO_EXTS if spec.get("slot") == "clip" else IMAGE_EXTS, key)
            rel = stage_ref_file(src, refs_dir, ref_cache, ref_prefix)
            tag = spec.get("tag") or f"@Image{n}"
            attach.append(f"- {tag} = {rel} ({spec.get('use', 'ref')})")

        native_flag = keep_native or any(c["mode"] == "native" for c in cues)
        lines.extend([
            f"## CLIP {idx} | {key}.mp4 | {sec:g}s | {aspect}",
            *(attach or ["- Text-only"]),
            "```text",
            body,
            "```",
            f"PASS: {accept}",
            "",
        ])
        rows.append([key, "video", sec, "yes" if bool(item.get("required", True)) else "no", f"{key}.mp4", idx, aspect, accept, "yes" if native_flag else "no", variant])
    (folder / "00-MUSE-MASTER-PROMPTS.md").write_text("\n".join(lines), encoding="utf8")
    if expected_rows is not None:
        expected_rows.extend(rows)
    else:
        write_expected(folder / "Expected.csv", rows)
    return len(shots)


def pack_bundle(
    data: dict,
    folder: Path,
    root: Path,
    project_brief: str,
    only_ids: set[str] | None = None,
    allow_model_names: bool = False,
) -> int:
    engines = data.get("engines") or ["flow"]
    if not isinstance(engines, list) or not engines or not all(e in ("muse", "flow") for e in engines):
        raise ValueError("engines must be a non-empty subset of ['flow', 'muse'].")

    shots = normalize_shots(data, only_ids)
    speech = collect_all_lines(data)
    known = {valid_id(s.get("id")) for s in shots}
    if not only_ids:
        orphan = {c["shot"] for c in speech} - known
        if orphan:
            raise ValueError(f"Speech lines reference shots outside this batch: {sorted(orphan)}")

    shared_refs = folder / "References"
    ref_cache: dict[Path, str] = {}
    expected_video: list[list] = []
    expected_other: list[list] = []

    if "flow" in engines:
        render_flow_master(
            data, shots, [c for c in speech if c["mode"] != "sync"], folder, root,
            project_brief, ref_cache, shared_refs, "References", expected_video, allow_model_names,
        )
    if "muse" in engines:
        muse_rows: list[list] = []
        pack_muse(
            data, shots, speech, folder / "Muse", root,
            project_brief, ref_cache, shared_refs, "References", muse_rows,
        )
        if not expected_video:
            expected_video.extend(muse_rows)

    if not only_ids:
        if isinstance(data.get("voice"), dict):
            build_voice_sheet(data["voice"], folder / "Voice", expected_other)
        if isinstance(data.get("music"), dict):
            build_audio_cues(data["music"], folder / "Music", "music", expected_other)
        if isinstance(data.get("sfx"), dict):
            build_audio_cues(data["sfx"], folder / "SFX", "sfx", expected_other)

    all_expected = expected_video + expected_other
    write_expected(folder / "Expected.csv", all_expected)

    total_raw_s = round(sum(float(s["seconds"]) for s in shots), 2)
    queue = {
        "title": data.get("title", "Commercial"),
        "engines": engines,
        "total_video_clips": len(shots),
        "total_raw_seconds": total_raw_s,
        "jobs": [
            {
                "priority": idx,
                "id": valid_id(s.get("id")),
                "priority_tier": s.get("priority_tier", "3-proof"),
                "variant": s.get("variant", "primary"),
                "seconds": s["seconds"],
                "aspect": s.get("aspect", "9:16"),
                "return_file": f"{valid_id(s.get('id'))}.mp4",
                "status": "pending",
            }
            for idx, s in enumerate(shots, 1)
        ],
    }
    (folder / "Queue.json").write_text(json.dumps(queue, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    return len(all_expected)


def archive_superseded(target_zip: Path) -> list[str]:
    moved = []
    if target_zip.is_file():
        sup_dir = target_zip.parent / "_superseded"
        sup_dir.mkdir(exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        dest = sup_dir / f"{target_zip.stem}-{stamp}{target_zip.suffix}"
        shutil.move(str(target_zip), str(dest))
        moved.append(target_zip.name)
    return moved


def zip_dir(src_dir: Path, target_zip: Path, replace: bool) -> list[str]:
    if target_zip.suffix.lower() != ".zip":
        raise ValueError("ZIP path must end with .zip.")
    if target_zip.exists() and not replace:
        raise ValueError(f"{target_zip} already exists. Pass --replace to archive it into _superseded/.")
    target_zip.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        staged = Path(tmp) / "out.zip"
        with ZipFile(staged, "w", compression=ZIP_DEFLATED) as z:
            for p in sorted(src_dir.rglob("*")):
                if p.is_file():
                    z.write(p, p.relative_to(src_dir).as_posix())
        with ZipFile(staged) as z:
            if z.testzip() is not None:
                raise ValueError("ZIP readback verification failed.")
        moved = archive_superseded(target_zip) if replace else []
        with staged.open("rb") as s, target_zip.open("xb") as d:
            shutil.copyfileobj(s, d)
    return moved


def run_pack(
    kind: str,
    plan_path: Path,
    output_path: Path,
    record_path: Path | None = None,
    zip_out: Path | None = None,
    only_raw: str | None = None,
    replace: bool = False,
    allow_model_names: bool = False,
) -> None:
    data = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("Plan JSON must be an object.")
    root = plan_path.resolve().parent
    project_brief = load_project_brief(record_path, data, root)
    only_ids = {x.strip() for x in only_raw.split(",") if x.strip()} if only_raw else None

    is_zip_target = output_path.suffix.lower() == ".zip"
    if not is_zip_target and output_path.exists():
        if not replace:
            raise ValueError(f"{output_path} already exists. Pass --replace to rebuild cleanly.")
        shutil.rmtree(output_path)

    def build_into(folder: Path) -> int:
        folder.mkdir(parents=True, exist_ok=True)
        if kind == "bundle":
            return pack_bundle(data, folder, root, project_brief, only_ids, allow_model_names)
        if kind == "flow":
            shots = normalize_shots(data, only_ids)
            speech = [c for c in collect_all_lines(data) if c["mode"] != "sync"]
            return render_flow_master(
                data, shots, speech, folder, root, project_brief, {}, folder / "References", "References", None, allow_model_names
            )
        if kind == "muse":
            shots = normalize_shots(data, only_ids)
            speech = collect_all_lines(data)
            return pack_muse(data, shots, speech, folder, root, project_brief, {}, folder / "References", "References")
        if kind == "voice":
            return build_voice_sheet(data, folder)
        return build_audio_cues(data, folder, kind)

    if is_zip_target:
        with tempfile.TemporaryDirectory() as tmp:
            stage = Path(tmp) / "packet"
            count = build_into(stage)
            moved = zip_dir(stage, output_path, replace)
        extra = f" (archived {len(moved)} old ZIP to _superseded/)" if moved else ""
        print(f"{count} {kind} item(s) -> {output_path}{extra}")
    else:
        count = build_into(output_path)
        zip_note = ""
        if zip_out:
            moved = zip_dir(output_path, zip_out, replace)
            zip_note = f" + ZIP {zip_out}" + (f" (archived {len(moved)} old ZIP)" if moved else "")
        print(f"{count} {kind} item(s) -> {output_path}{zip_note}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("kind", choices=("bundle", "flow", "muse", "voice", "music", "sfx"))
    ap.add_argument("plan", type=Path)
    ap.add_argument("output", type=Path, help="Output folder OR .zip path.")
    ap.add_argument("--record", type=Path, default=None, help="Optional production.json to inject locked PROJECT-BRIEF.md verbatim.")
    ap.add_argument("--zip", dest="zip_out", type=Path, default=None, help="When output is a folder, also archive it to this .zip path.")
    ap.add_argument("--only", default=None, help="Comma-separated clip IDs for a targeted delta rerun (e.g. F03,F06).")
    ap.add_argument("--replace", action="store_true", help="Replace output folder and/or archive prior ZIP into _superseded/.")
    ap.add_argument("--allow-model-names", action="store_true", help="Allow explicit model names inside shot prompt text.")
    args = ap.parse_args()
    try:
        run_pack(args.kind, args.plan, args.output, args.record, args.zip_out, args.only, args.replace, args.allow_model_names)
    except (OSError, TypeError, ValueError, json.JSONDecodeError) as exc:
        ap.error(str(exc))
