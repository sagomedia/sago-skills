#!/usr/bin/env python3
"""Package one canonical production bundle (or single-modality Muse/Flow/TTS/Lyria/SFX ZIP) offline.

Supports:
- bundle: One canonical ZIP (Video Muse/Flow + shared References + AI Studio Voice + Google Lyria Music + Hero SFX + critical-path Queue.json + Expected.csv)
- flow: omni_multishot (3-15s, <=10 refs), flow_agent, ingredients (Veo 3.1 <=3 refs), frames (<=10s), scenebuilder, text
- muse: multi-modal @Image/video/audio 4-30s (incl. 10-15s multi-shot timecoded prompts)
- voice / music (Lyria ONLY) / sfx
- --replace: archives superseded *.zip files in target dir into _superseded/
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
    if src.is_absolute() or ".." in src.parts or not src.parts:
        raise ValueError(f"Choose a relative file inside the plan directory for {key}.")
    path = (root / src).resolve()
    if not path.is_file() or not path.is_relative_to(root) or path.stat().st_size == 0:
        raise ValueError(f"Missing, empty, or external file for {key}: {rel_name}")
    if path.suffix.lower() not in suffixes:
        raise ValueError(f"Unexpected file type for {key}: {path.suffix}")
    return path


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


def parse_lines(data: dict) -> list[dict]:
    if "lines" not in data:
        return []
    if "turns" in data:
        raise ValueError("Use lines[] for a linked plan, or turns[] for a standalone voice packet.")
    out, seen = [], set()
    for item in req_list(data, "lines"):
        cid = valid_id(item.get("id"))
        sid = valid_id(item.get("shot"))
        if cid.casefold() in seen:
            raise ValueError(f"Duplicate line ID {cid}.")
        seen.add(cid.casefold())
        mode = item.get("mode")
        if mode not in ("native", "sync", "offscreen", "narration"):
            raise ValueError(f"Invalid speech mode for {cid}.")
        for f in ("role", "text", "timing", "delivery"):
            req_str(item.get(f), f)
        if mode == "native" and item.get("audio"):
            raise ValueError(f"{cid} uses native speech; do not attach a duplicate audio file.")
        out.append({**item, "id": cid, "shot": sid, "words": validate_dialogue(data, item)})
    return out


def cue_summary(cue: dict) -> str:
    labels = {"sync": "On camera, audio-driven lip sync", "native": "On camera, native speech",
              "offscreen": "Off screen", "narration": "Narration"}
    return f"{cue['shot']} / {cue['id']} • {labels[cue['mode']]} • {cue['timing']} • {cue['delivery']}"


def apply_speech(key: str, prompt: str, cues: list[dict], folder: Path, root: Path, allow_audio_sync: bool) -> str:
    if not cues:
        return prompt
    visible = [c for c in cues if c["mode"] in ("sync", "native")]
    if visible and re.search(r"\b(silent|no (?:speech|dialogue|talking|lip movement)|mouth (?:closed|quiet|still))\b",
                             prompt, re.I):
        raise ValueError(f"Conflicting silent direction on speaking shot {key}.")
    if len({c["mode"] for c in visible}) > 1:
        raise ValueError(f"Use one speech source per shot {key}.")
    notes = [prompt]
    for c in cues:
        if c["mode"] in ("offscreen", "narration"):
            notes.append(f"{c['id']} • {c['timing']} • {c['role']} speaks separately. Keep listener silent; no voice.")
            continue
        notes.extend([cue_summary(c), f"Only {c['role']} speaks. Keep mouth visible. Exact words: \"{c['words']}\""])
        if c["mode"] == "sync":
            if not allow_audio_sync:
                raise ValueError(f"{key}: audio-driven WAV lip-sync requires Muse (or switch {c['id']} to native/offscreen for Flow).")
            if not c.get("audio"):
                raise ValueError(f"Wait for approved audio {c['id']} before packing {key}.")
            src = local_file(root, c["audio"], AUDIO_EXTS, c["id"])
            aud_dir = folder / "audio"
            aud_dir.mkdir(exist_ok=True)
            dest = aud_dir / f"{key}-{c['id']}{src.suffix.lower()}"
            shutil.copyfile(src, dest)
            notes.append(f"Lip sync to {dest.relative_to(folder).as_posix()} at recorded pace. No new voice.")
        else:
            notes.append("Perform exact line with synchronized lips. Return original video with clean speech audio.")
    return "\n\n".join(notes)


def build_voice_dir(data: dict, folder: Path, expected_rows: list[list] | None = None) -> int:
    folder.mkdir(parents=True, exist_ok=True)
    styles = data.get("available_styles", ["Friendly", "Professional", "Energetic", "Calm", "Dramatic"])
    if not isinstance(styles, list):
        raise ValueError("available_styles must be a list.")
    linked = parse_lines(data)
    turns = [x for x in linked if x["mode"] != "native"] if linked else req_list(data, "turns")
    if not turns:
        raise ValueError("No TTS turns needed (all lines are native speech).")
    plan, roles = [], {}
    for item in turns:
        role = req_str(item.get("role"), "role").strip()
        num = roles.setdefault(role, len(roles) + 1)
        if num > 2:
            raise ValueError("AI Studio supports max 2 alternating speakers per run. Split into separate sessions.")
        style = req_str(item.get("style"), "style")
        if style not in styles:
            raise ValueError(f"Style {style!r} is not in available_styles.")
        if not linked:
            validate_dialogue(data, item)
        if plan and plan[-1]["role"] == role:
            if plan[-1]["style"] != style:
                raise ValueError("Consecutive lines for one speaker require one matching style preset.")
            plan[-1]["text"] += "\n" + item["text"]
        else:
            plan.append({"speaker": num, "role": role, "style": style, "text": item["text"]})
        if linked:
            plan[-1].setdefault("cues", []).append({k: item[k] for k in ("shot", "id", "mode", "timing", "delivery", "text")})
    profiles = data.get("voices", {})
    if not isinstance(profiles, dict) or set(profiles) != set(roles):
        raise ValueError("Provide a voice requirement in voices{} for every speaking role.")

    outline = [
        "Google AI Studio (Gemini 3.8 Flash TTS) • Recording Assignment",
        "1. Inspect the shared tab read-only first. Keep model and Temperature unchanged. Keep Filler words OFF.",
        "2. Select distinct voices using picker FILTERS (never search by name). Relax optional filters one at a time.",
        "3. Set a displayed Style preset on EVERY block (never custom text). Paste ONLY verbatim dialogue into speech boxes.",
        "4. Verify every block, then click Run ONCE.",
        "",
    ]
    if "available_styles" not in data:
        outline.insert(1, "NOTE: Default style presets are provisional — verify live presets on the page.")
    for idx, blk in enumerate(plan, 1):
        (folder / f"{idx:02d}-speaker-{blk['speaker']}.txt").write_text(blk["text"], encoding="utf8")
        prof = req_str(profiles[blk["role"]], "voice profile")
        outline.append(f"=== Block {idx:02d} • Speaker {blk['speaker']} • {blk['role']} • Preset: {blk['style']} ===")
        outline.append(f"Voice filter target: {prof}")
        if linked:
            outline.append("Direction (DO NOT paste into speech box):")
            for c in blk["cues"]:
                outline.append("  - " + cue_summary(c))
        outline.extend(["Exact text for speech box:", blk["text"], ""])
    (folder / "Assignment.txt").write_text("\n".join(outline), encoding="utf8")
    (folder / "Blocks.json").write_text(json.dumps({"voices": profiles, "blocks": plan}, ensure_ascii=False, indent=2), encoding="utf8")

    dur = float(data.get("target_seconds", 30))
    vid = valid_id(data.get("id", "V01"))
    variant = str(data.get("variant", "primary"))
    row = [vid, "voice", dur, "yes", f"{vid}.wav", 1, "", "Exact dialogue & natural pacing", "no", variant]
    if expected_rows is not None:
        expected_rows.append(row)
    else:
        write_expected(folder / "Expected.csv", [row])
    return len(plan)


def write_expected(path: Path, rows: list[list]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "kind", "target_seconds", "required", "return_file", "priority", "aspect", "acceptance", "native_audio", "variant"])
        for r in rows:
            w.writerow(r)


def build_audio_cues(data: dict, folder: Path, kind: str, expected_rows: list[list] | None = None) -> int:
    folder.mkdir(parents=True, exist_ok=True)
    if kind == "music":
        # Guard: never allow embedded local audio files in a Lyria prompt packet!
        for item in req_list(data, "cues"):
            if item.get("file") or item.get("local_wav") or item.get("local_mp3"):
                raise ValueError("FORBIDDEN: Lyria music packets carry prompts ONLY — never local synthesized WAV/MP3 files.")
        (folder / "00-LYRIA-ONLY.txt").write_text(
            "GOOGLE LYRIA ONLY: Generate background music exclusively in Google Lyria.\n"
            "Leave lyrics blank. Preserve the native .mp3 or .wav download untouched.\n"
            "NEVER synthesize or compose local substitute tracks.\n",
            encoding="utf8",
        )
    cues = req_list(data, "cues")
    seen = set()
    rows = []
    for idx, item in enumerate(cues, 1):
        key = valid_id(item.get("id"))
        if key.casefold() in seen:
            raise ValueError(f"Duplicate cue ID {key}.")
        seen.add(key.casefold())
        sec = float(item["seconds"])
        if not math.isfinite(sec) or sec <= 0:
            raise ValueError(f"Invalid seconds for {key}.")
        required = item.get("required", True)
        if not isinstance(required, bool):
            raise ValueError("required must be true or false.")
        prompt = req_str(item.get("prompt"), "prompt")
        placement = req_str(item.get("placement"), "placement")
        accept = req_str(item.get("accept"), "accept")
        variant = str(item.get("variant", "primary"))
        extra = ("Generate in Google Lyria ONLY. Leave lyrics blank. Keep native .mp3/.wav download."
                 if kind == "music" else "Dry isolated single event with clean lead and full decay. No voices or music.")
        (folder / f"{key}-prompt.txt").write_text(
            f"ID: {key} | TARGET: {sec:g}s | VARIANT: {variant}\nPLACEMENT: {placement}\nNOTE: {extra}\n\nPROMPT:\n---\n{prompt}\n---\n\nPASS TEST: {accept}\n",
            encoding="utf8",
        )
        ext = ".mp3" if kind == "music" else ".wav"
        rows.append([key, "music" if kind == "music" else "audio", sec, "yes" if required else "no", f"{key}{ext}", idx, "", accept, "no", variant])
    if expected_rows is not None:
        expected_rows.extend(rows)
    else:
        write_expected(folder / "Expected.csv", rows)
    return len(cues)


def pack_muse(data: dict, folder: Path, root: Path, ref_cache: dict[Path, str] | None = None,
              shared_refs_dir: Path | None = None, expected_rows: list[list] | None = None) -> int:
    shots = req_list(data, "shots")
    speech = parse_lines(data)
    known = {valid_id(s.get("id")) for s in shots}
    orphan = {c["shot"] for c in speech} - known
    if orphan:
        raise ValueError(f"Speech lines reference shots outside this batch: {sorted(orphan)}")

    (folder / "prompts").mkdir(parents=True, exist_ok=True)
    order_lines = ["# Muse Video 2 — Run Order", "Verify priority #1 first; pack 10-15s multi-shot beats where scripted.", ""]
    seen = set()
    rows = []
    for idx, item in enumerate(shots, 1):
        key = valid_id(item.get("id"))
        if key.casefold() in seen:
            raise ValueError(f"Duplicate shot ID {key}.")
        seen.add(key.casefold())
        sec = float(item["seconds"])
        if not math.isfinite(sec) or sec <= 0 or sec > 30:
            raise ValueError(f"Muse shot {key} seconds must be >0 and <=30 (got {sec}).")
        aspect = req_str(item.get("aspect"), "aspect")
        if not re.fullmatch(r"[1-9][0-9]*:[1-9][0-9]*", aspect):
            raise ValueError(f"Invalid aspect {aspect!r} for {key}.")
        required = item.get("required", True)
        if not isinstance(required, bool):
            raise ValueError("required must be true or false.")
        prompt = req_str(item.get("prompt"), "prompt")
        accept = req_str(item.get("accept"), "accept")
        variant = str(item.get("variant", "primary"))
        cues = [c for c in speech if c["shot"] == key]
        native = any(c["mode"] == "native" for c in cues)
        body = apply_speech(key, prompt, cues, folder, root, allow_audio_sync=True)

        if sum(k in item for k in ("source", "text_only", "inputs")) != 1:
            raise ValueError(f"{key}: specify exactly one of source, inputs, or text_only: true.")
        attach_notes = [f"ID: {key} | TARGET: {sec:g}s | ASPECT: {aspect} | AUDIO: {'Native' if native else 'Silent/Audio-Driven'}"]

        def stage_ref(src_path: Path, local_sub: Path) -> str:
            if ref_cache is not None and shared_refs_dir is not None:
                if src_path not in ref_cache:
                    shared_refs_dir.mkdir(parents=True, exist_ok=True)
                    dest = shared_refs_dir / src_path.name
                    if dest.exists() and dest.read_bytes() != src_path.read_bytes():
                        dest = shared_refs_dir / f"{len(ref_cache)+1:02d}_{src_path.name}"
                    shutil.copyfile(src_path, dest)
                    ref_cache[src_path] = f"Video/References/{dest.name}"
                return ref_cache[src_path]
            local_sub.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src_path, local_sub)
            return local_sub.relative_to(folder).as_posix()

        if "source" in item:
            src = local_file(root, item["source"], IMAGE_EXTS + VIDEO_EXTS, key)
            rel = stage_ref(src, folder / "ingredients" / f"{key}{src.suffix.lower()}")
            attach_notes.append(f"- @Image1 = {rel}")
        elif "inputs" in item:
            slots = set()
            for n, spec in enumerate(req_list(item, "inputs"), 1):
                slot = spec.get("slot")
                if slot not in ("subject", "object", "setting", "first", "last", "clip"):
                    raise ValueError(f"Unknown slot {slot!r} for {key}.")
                if slot in ("first", "last", "clip") and slot in slots:
                    raise ValueError(f"Duplicate {slot} slot for {key}.")
                slots.add(slot)
                use = req_str(spec.get("use"), "use")
                src = local_file(root, spec.get("file"), VIDEO_EXTS if slot == "clip" else IMAGE_EXTS, key)
                rel = stage_ref(src, folder / "ingredients" / key / f"{n:02d}-{slot}{src.suffix.lower()}")
                tag = spec.get("tag") or f"@Image{n}"
                attach_notes.append(f"- {tag} ({slot}) = {rel} — {use}")
        elif item["text_only"] is not True:
            raise ValueError("text_only must be boolean true.")

        txt = "\n".join(attach_notes) + "\n\nPROMPT:\n---\n" + body + "\n---\n\nPASS TEST: " + accept + "\n"
        (folder / "prompts" / f"{key}-prompt.txt").write_text(txt, encoding="utf8")
        order_lines.append(f"{idx}. {key} ({sec:g}s, {aspect}) -> return `{key}.mp4`")
        rows.append([key, "video", sec, "yes" if required else "no", f"{key}.mp4", idx, aspect, accept, "yes" if native else "no", variant])
    (folder / "00-RUN-ORDER.md").write_text("\n".join(order_lines) + "\n", encoding="utf8")
    if expected_rows is not None:
        expected_rows.extend(rows)
    else:
        write_expected(folder / "Expected.csv", rows)
    return len(shots)


def pack_flow(data: dict, folder: Path, root: Path, ref_cache: dict[Path, str] | None = None,
              shared_refs_dir: Path | None = None, expected_rows: list[list] | None = None) -> int:
    shots = req_list(data, "shots")
    speech = parse_lines(data)
    known = {valid_id(s.get("id")) for s in shots}
    orphan = {c["shot"] for c in speech} - known
    if orphan:
        raise ValueError(f"Speech lines reference shots outside this batch: {sorted(orphan)}")

    (folder / "prompts").mkdir(parents=True, exist_ok=True)
    rules = data.get("project_style_rules", "")
    if isinstance(rules, list):
        rules = "\n".join(f"- {r}" for r in rules)
    brief_lines = [
        "# Google Flow (Omni 1.2 Flash / Veo 3.1 / Flow Agent) — Execution Brief",
        "",
        "## Pinned Agent Instructions (paste into Flow Agent setup)",
        rules.strip() or "- Lock aspect ratio, motivated light direction, cast wardrobe, and zero on-screen text across all shots.",
        "",
        "## Model & Credit Discipline",
        "- **10–15s multi-shot blocks:** Use **Gemini Omni 1.2 Flash** (check live credit counter past 10s; draft 360p/720p first; max 1 speaker/clip).",
        "- **4–8s locked hero / Start→End transitions:** Use **Veo 3.1** (Lite for drafts, Standard/Quality for finals; max 3 `@` ingredients).",
        "- **Flow Agent Mode:** Upload clean reference plates first, pin Agent Instructions above, then run shots in priority order.",
        "",
        "## Shots in This Packet",
    ]

    def stage_ref(src_path: Path, local_sub: Path) -> str:
        if ref_cache is not None and shared_refs_dir is not None:
            if src_path not in ref_cache:
                shared_refs_dir.mkdir(parents=True, exist_ok=True)
                dest = shared_refs_dir / src_path.name
                if dest.exists() and dest.read_bytes() != src_path.read_bytes():
                    dest = shared_refs_dir / f"{len(ref_cache)+1:02d}_{src_path.name}"
                shutil.copyfile(src_path, dest)
                ref_cache[src_path] = f"Video/References/{dest.name}"
            return ref_cache[src_path]
        local_sub.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src_path, local_sub)
        return local_sub.relative_to(folder).as_posix()

    seen = set()
    rows = []
    for idx, item in enumerate(shots, 1):
        key = valid_id(item.get("id"))
        if key.casefold() in seen:
            raise ValueError(f"Duplicate shot ID {key}.")
        seen.add(key.casefold())
        mode = item.get("mode")
        if mode not in ("omni_multishot", "flow_agent", "ingredients", "frames", "scenebuilder", "text"):
            raise ValueError(f"{key}: Flow mode must be omni_multishot, flow_agent, ingredients, frames, scenebuilder, or text.")
        tier = item.get("tier", "fast")
        if tier not in ("fast", "quality", "lite"):
            raise ValueError(f"{key}: tier must be lite, fast, or quality.")
        res = item.get("resolution", "720p")
        if res not in ("360p", "720p", "1080p", "4k"):
            raise ValueError(f"{key}: resolution must be 360p, 720p, 1080p, or 4k.")
        sec = float(item["seconds"])
        if not math.isfinite(sec) or sec <= 0:
            raise ValueError(f"Invalid seconds for {key}.")
        if mode == "omni_multishot" and (sec < 3 or sec > 15):
            raise ValueError(f"{key}: Gemini Omni 1.2 Flash supports 3–15s (got {sec}s).")
        if mode == "frames" and sec > 10:
            raise ValueError(f"{key}: Flow Start/End frame interpolation caps at 10s (got {sec}s).")
        aspect = req_str(item.get("aspect"), "aspect")
        if not re.fullmatch(r"[1-9][0-9]*:[1-9][0-9]*", aspect):
            raise ValueError(f"Invalid aspect {aspect!r} for {key}.")
        required = item.get("required", True)
        if not isinstance(required, bool):
            raise ValueError("required must be true or false.")
        prompt = req_str(item.get("prompt"), "prompt")
        accept = req_str(item.get("accept"), "accept")
        variant = str(item.get("variant", "primary"))
        cues = [c for c in speech if c["shot"] == key]
        native = any(c["mode"] == "native" for c in cues)
        body = apply_speech(key, prompt, cues, folder, root, allow_audio_sync=False)

        model_label = ("Gemini Omni 1.2 Flash" if mode in ("omni_multishot", "flow_agent")
                       else f"Veo 3.1 {tier.title()}")
        header = [f"ID: {key} | MODE: {mode} | MODEL: {model_label} ({res}) | TARGET: {sec:g}s | ASPECT: {aspect}"]
        if mode == "omni_multishot" and sec > 10:
            header.append("CREDIT WARNING: >10s on Omni 1.2 Flash can double per-second credits — verify live UI counter first.")

        if mode in ("ingredients", "omni_multishot", "flow_agent"):
            ing_list = req_list(item, "inputs") if mode == "ingredients" else (item.get("inputs") or [])
            cap = 3 if mode == "ingredients" else 10
            if len(ing_list) > cap:
                raise ValueError(f"{key}: Flow {mode} supports at most {cap} reference images (got {len(ing_list)}).")
            for n, spec in enumerate(ing_list, 1):
                tag = req_str(spec.get("tag", f"@ref{n}"), "tag")
                use = req_str(spec.get("use"), "use")
                src = local_file(root, spec.get("file"), IMAGE_EXTS, key)
                clean_tag = re.sub(r"[^A-Za-z0-9_-]", "", tag.lstrip("@")) or f"ref{n}"
                rel = stage_ref(src, folder / "ingredients" / key / f"{n}_{clean_tag}{src.suffix.lower()}")
                header.append(f"- {tag} = {rel} — {use}")
        elif mode == "frames":
            if not item.get("start_frame") and not item.get("end_frame"):
                raise ValueError(f"{key}: frames mode requires start_frame and/or end_frame.")
            if item.get("start_frame"):
                src = local_file(root, item["start_frame"], IMAGE_EXTS, f"{key} start_frame")
                rel = stage_ref(src, folder / "keyframes" / f"{key}_start{src.suffix.lower()}")
                header.append(f"START FRAME: {rel}")
            if item.get("end_frame"):
                src = local_file(root, item["end_frame"], IMAGE_EXTS, f"{key} end_frame")
                rel = stage_ref(src, folder / "keyframes" / f"{key}_end{src.suffix.lower()}")
                header.append(f"END FRAME:   {rel}")
        elif mode == "scenebuilder":
            action = item.get("action")
            if action not in ("extend", "jump_to"):
                raise ValueError(f"{key}: scenebuilder mode requires action 'extend' or 'jump_to'.")
            header.append(f"SCENEBUILDER ACTION: {action}")
            if item.get("source_clip"):
                header.append(f"CONTINUES FROM: {item['source_clip']}")
        elif item.get("text_only") is not True:
            raise ValueError(f"{key}: text mode requires explicit 'text_only': true.")

        txt = "\n".join(header) + "\n\nPROMPT:\n---\n" + body + "\n---\n\nPASS TEST: " + accept + "\n"
        (folder / "prompts" / f"{key}-{mode}.txt").write_text(txt, encoding="utf8")
        brief_lines.append(f"{idx}. `{key}` — {mode} ({model_label}, {res}, {sec:g}s, {aspect}) -> return `{key}.mp4`")
        rows.append([key, "video", sec, "yes" if required else "no", f"{key}.mp4", idx, aspect, accept, "yes" if native else "no", variant])

    (folder / "00-FLOW-AGENT-BRIEF.md").write_text("\n".join(brief_lines) + "\n", encoding="utf8")
    if expected_rows is not None:
        expected_rows.extend(rows)
    else:
        write_expected(folder / "Expected.csv", rows)
    return len(shots)


def pack_bundle(data: dict, folder: Path, root: Path) -> int:
    exec_mode = data.get("execution_mode", "delegated-queue")
    if exec_mode not in ("delegated-queue", "manual-pilot"):
        raise ValueError("execution_mode must be 'delegated-queue' or 'manual-pilot'.")
    engines = data.get("engines") or ["muse", "flow"]
    if not isinstance(engines, list) or not engines or not all(e in ("muse", "flow") for e in engines):
        raise ValueError("engines must be a non-empty subset of ['muse', 'flow'].")

    shots = req_list(data, "shots")
    # Sort shots by critical-path narrative priority (Hook -> Climax -> Proof -> Support -> Secondary)
    ordered = sorted(
        enumerate(shots),
        key=lambda pair: (PRIORITY_ORDER.get(pair[1].get("priority_tier", "3-proof"), 3), pair[0]),
    )
    sorted_shots = [s for _, s in ordered]

    shared_refs = folder / "Video" / "References"
    ref_cache: dict[Path, str] = {}
    expected_video: list[list] = []
    expected_other: list[list] = []

    if "muse" in engines:
        muse_shots = []
        for s in sorted_shots:
            ms = {k: v for k, v in s.items() if k not in ("mode", "tier", "resolution", "action", "source_clip", "priority_tier", "flow_mode", "start_frame", "end_frame")}
            if "inputs" not in ms and "source" not in ms and "text_only" not in ms:
                inps = []
                if s.get("start_frame"):
                    inps.append({"slot": "first", "file": s["start_frame"], "use": "Opening frame"})
                if s.get("end_frame"):
                    inps.append({"slot": "last", "file": s["end_frame"], "use": "Closing frame"})
                if inps:
                    ms["inputs"] = inps
            muse_shots.append(ms)
        muse_plan = {"shots": muse_shots}
        if "lines" in data:
            muse_plan["lines"] = data["lines"]
        if "approved_tags" in data:
            muse_plan["approved_tags"] = data["approved_tags"]
        pack_muse(muse_plan, folder / "Video" / "Muse", root, ref_cache, shared_refs, expected_video)

    if "flow" in engines:
        flow_shots = []
        for s in sorted_shots:
            fs = dict(s)
            if "flow_mode" in fs:
                fs["mode"] = fs.pop("flow_mode")
            fs.setdefault("mode", "omni_multishot" if float(fs["seconds"]) > 8 else ("frames" if (fs.get("start_frame") or fs.get("end_frame")) else "ingredients"))
            flow_shots.append(fs)
        flow_plan = {"project_style_rules": data.get("project_style_rules", ""), "shots": flow_shots}
        if "lines" in data:
            flow_plan["lines"] = [c for c in data["lines"] if c.get("mode") != "sync"]
        if "approved_tags" in data:
            flow_plan["approved_tags"] = data["approved_tags"]
        flow_rows: list[list] = []
        pack_flow(flow_plan, folder / "Video" / "Flow", root, ref_cache, shared_refs, flow_rows)
        if not expected_video:
            expected_video.extend(flow_rows)

    # Voice (single or multi-session)
    voice_data = data.get("voice")
    if isinstance(voice_data, dict):
        if "sessions" in voice_data:
            for sess in req_list(voice_data, "sessions"):
                sid = valid_id(sess.get("id"))
                build_voice_dir(sess, folder / "Voice" / sid, expected_other)
        else:
            build_voice_dir(voice_data, folder / "Voice", expected_other)

    # Music (Google Lyria ONLY)
    music_data = data.get("music")
    if isinstance(music_data, dict):
        build_audio_cues(music_data, folder / "Music" / "Lyria", "music", expected_other)

    # Optional Hero SFX
    sfx_data = data.get("sfx")
    if isinstance(sfx_data, dict):
        build_audio_cues(sfx_data, folder / "SFX", "sfx", expected_other)

    all_expected = expected_video + expected_other
    write_expected(folder / "Expected.csv", all_expected)

    total_raw_s = round(sum(float(s["seconds"]) for s in sorted_shots), 2)
    queue = {
        "execution_mode": exec_mode,
        "engines": engines,
        "quota_preflight": {
            "total_video_clips": len(sorted_shots),
            "total_raw_seconds": total_raw_s,
            "recommended_batch_size": 5,
            "note": "Priority order secures Opening Hook + Closing Climax BEFORE supporting shots.",
        },
        "jobs": [
            {
                "priority": idx,
                "id": s["id"],
                "priority_tier": s.get("priority_tier", "3-proof"),
                "variant": s.get("variant", "primary"),
                "seconds": s["seconds"],
                "aspect": s["aspect"],
                "return_file": f"{s['id']}.mp4",
                "status": "pending",
            }
            for idx, s in enumerate(sorted_shots, 1)
        ],
    }
    (folder / "Queue.json").write_text(json.dumps(queue, indent=2, ensure_ascii=False) + "\n", encoding="utf8")

    assign = [
        f"# SAGO Production Kit — {data.get('title', 'Campaign')} ({exec_mode})",
        "",
        "## Quota Preflight",
        f"- Video generations in queue: {len(sorted_shots)} ({total_raw_s:g}s raw total)",
        f"- Engines packaged: {', '.join(engines)} (shared references in Video/References/)",
        f"- Voice included: {'Yes (Voice/)' if voice_data else 'No (native speech or visual-only)'}",
        f"- Music included: {'Yes — Google Lyria ONLY (Music/Lyria/)' if music_data else 'None planned'}",
        "",
        "## Execution Protocol",
        "1. Follow `Queue.json` strictly in priority order (Priority #1 = Hook/Pilot, Priority #2 = Climax/Payoff).",
        ("2. **Delegated Queue Mode:** Run Priority #1 first, visually inspect the MP4 against its PASS TEST, record lessons in `STATUS.md`, then continue autonomously in quota-safe batches of 4–6 without asking after every clip."
         if exec_mode == "delegated-queue" else
         "2. **Manual Pilot Mode:** Run ONLY Priority #1 first and return the MP4 for Director review before running remaining jobs."),
        "3. Never duplicate an already completed ID. If generator quota hits, stop cleanly, save `STATUS.md` listing completed + remaining IDs, and return all completed original MP4s.",
        "4. **Audio Rules:** Generate TTS exclusively in Google AI Studio (`Voice/`). Generate BGM exclusively in **Google Lyria** (`Music/Lyria/`). NEVER synthesize local music.",
        "5. Return native untouched files matching exact filenames in `Expected.csv`.",
        "",
    ]
    (folder / "00-ASSIGNMENT.txt").write_text("\n".join(assign), encoding="utf8")
    return len(all_expected)


def archive_superseded(target: Path) -> list[str]:
    moved = []
    sup_dir = target.parent / "_superseded"
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for existing in sorted(target.parent.glob("*.zip")):
        if existing.is_file():
            sup_dir.mkdir(exist_ok=True)
            dest = sup_dir / f"{existing.stem}-{stamp}{existing.suffix}"
            shutil.move(str(existing), str(dest))
            moved.append(existing.name)
    return moved


def pack(kind: str, plan_path: Path, target: Path, replace: bool = False) -> None:
    if target.suffix.lower() != ".zip":
        raise ValueError("Output path must end with .zip.")
    if target.exists() and not replace:
        raise ValueError("Output .zip already exists. Pass --replace to archive older ZIPs cleanly into _superseded/.")
    data = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("Plan JSON must be an object.")
    root = plan_path.resolve().parent
    target.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as work:
        folder = Path(work) / "packet"
        folder.mkdir()
        if kind == "bundle":
            count = pack_bundle(data, folder, root)
        elif kind == "voice":
            count = build_voice_dir(data, folder)
        elif kind == "muse":
            count = pack_muse(data, folder, root)
        elif kind == "flow":
            count = pack_flow(data, folder, root)
        else:
            count = build_audio_cues(data, folder, kind)
        staged = Path(work) / "out.zip"
        with ZipFile(staged, "w", compression=ZIP_DEFLATED) as z:
            for p in sorted(folder.rglob("*")):
                if p.is_file():
                    z.write(p, p.relative_to(folder).as_posix())
        with ZipFile(staged) as z:
            if z.testzip() is not None:
                raise ValueError("ZIP readback verification failed.")
        moved = archive_superseded(target) if replace else []
        with staged.open("rb") as src, target.open("xb") as dst:
            shutil.copyfileobj(src, dst)
    extra = f" (archived {len(moved)} old ZIP(s) to _superseded/)" if moved else ""
    print(f"{count} {kind} item(s) -> {target}{extra}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("kind", choices=("bundle", "muse", "flow", "voice", "music", "sfx"))
    ap.add_argument("plan", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--replace", action="store_true", help="Archive older *.zip files in target dir to _superseded/ before writing.")
    args = ap.parse_args()
    try:
        pack(args.kind, args.plan, args.output, replace=args.replace)
    except (OSError, TypeError, ValueError, json.JSONDecodeError) as exc:
        ap.error(str(exc))
