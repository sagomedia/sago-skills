#!/usr/bin/env python3
"""Evidence-driven gate checker (v4 — Assistant-First Hybrid Studio) for sago-video.

Enforces:
- Verified current brand identity (never stale old-video palette)
- Borrowed-Spine lateral reference (blocks same-category text-article mode collapse)
- Hash-locked approved screenplay + Blind Cold-Viewer Script Test (<=15s clarity lock)
- Explicit soundtrack & tension/silence curve (bans flat wall-to-wall score)
- Hard anti-synth audio ban on BOTH music (Lyria-only) AND foley/SFX (no NumPy beeps)
- Mode A default (`nle-handoff`: multimodal ShotLog + FCPXML + sub-clips + Cut Sheet)
- Restricted Mode B (`autonomous-draft`: bans blind text-only editors, bans PIL/OpenCV
  fake proof UI, requires separate unbriefed multimodal MP4 cold-viewer pass)
- Per-variant (--variant) and partial-return (assemble-partial) readiness
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi"}
AUDIO_EXTS = {".wav", ".mp3", ".m4a", ".flac", ".aac", ".ogg", ".opus"}
MEDIA_EXTS = VIDEO_EXTS | AUDIO_EXTS

GATES = [
    ("01-discover", "Clarify human tension, verify current brand assets, log a watched/creator lateral reference spine, and freeze brief."),
    ("02-pitch", "Spawn visible cross-provider idea threads using the Borrowed Spine + One-Problem rule, check diversity, and wait for creator choice."),
    ("03-screenplay", "Write screenplay with <=15s clarity lock, causal bridge, silence curve, soundtrack policy, and pass the Blind Cold-Viewer Script Test."),
    ("04-visual-lock", "Run fast Antigravity visual passes (4A Look -> 4B Blocking -> 4C Anchors) and confirm engine & Gate 06 mode (nle-handoff default)."),
    ("05-production", "Ship one canonical bundle (packets.py bundle --replace), watch returns with a multimodal eyes-and-ears model, and write ShotLog.json."),
    ("06-handoff-qa", "Mode A (default): run nle_handoff.py -> deliver FCPXML + padded sub-clips + stems + Cut Sheet. Mode B (opt-in): multimodal cut + blind MP4 watch."),
]


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def starter(title: str, mode: str, review_lang: str, edit_mode: str = "nle-handoff") -> dict:
    return {
        "schema_version": 4,
        "title": title,
        "mode": mode,  # "full" | "edit-only" | "solo-locked"
        "review_language": review_lang,
        "director_thread": "",
        "brand": {
            "source": "verified-site" if mode == "edit-only" else "pending",  # "creator-upload" | "verified-site" | "pending"
            "asset": "",
            "conflicts_resolved": mode == "edit-only",
        },
        "brief": {"version": 1, "resolved": mode == "edit-only", "target_seconds": 40, "summary": ""},
        "research": [],  # [{"source": "...", "kind": "watched-lateral|creator-ref|watched|read", "note": "..."}]
        "ideas": [],     # [{"id": "neon", "provider": "...", "model": "...", "thread": "thr_...", "version": 1}]
        "selected_idea": None,  # "<thread>@<version>"
        "screenplay": {
            "version": 0,
            "file": "",
            "sha256": "",
            "dialogue_led": True,
            "table_read_reviewers": [],
            "cold_viewer_test": {
                "passed": False,
                "evaluator_thread": "",
                "seconds_to_comprehension": None,
                "inferred_product": "",
            },
            "approval": None,  # {"version": 1, "sha256": "...", "note": "..."}
        },
        "audio": {
            "voice": {"provider": "google-ai-studio-tts", "required": True, "brand_phonetic_checked": False},
            "music": {
                "provider": "google-lyria",  # "google-lyria" | "none"
                "required": True,
                "local_synthesis": False,
            },
            "sfx": {
                "required": False,
                "local_synthesis": False,
            },
            "silence_beats": [],  # e.g. ["00:00-00:08 cold open zero music", "00:07.5 0.25s silence before pen click"]
        },
        "visuals": {
            "version": 0,
            "generator": "acp-antigravity",
            "files": [],
            "approval": None,  # {"version": 1, "note": "..."}
        },
        "execution": {
            "mode": "delegated-queue",  # "delegated-queue" | "manual-pilot"
            "engine": None,             # "muse" | "flow" | "hybrid" | "supplied"
            "pilot_id": "",
        },
        "edit": {
            "mode": edit_mode,          # "nle-handoff" (default) | "autonomous-draft"
            "multimodal_logged": False,
            "shot_log_file": "",
            "editor_multimodal": False, # required True for autonomous-draft
            "code_drawn_ui": False,     # MUST remain False (bans PIL/OpenCV fake proof graphics)
        },
        "nle_handoff": {
            "fcpxml_file": "",
            "cut_sheet_file": "",
            "subclips": [],
        },
        "variants": {},         # {"whatsapp_ta": {"aspect": "9:16", "required_shots": [...], "master": {...}, "sections": {}, "nle_handoff": {...}}}
        "required_shots": [],   # flat fallback if variants{} is empty
        "accepted_returns": {}, # {"B01": {"file": "...", "kind": "video|voice|music|sfx|audio", "status": "accepted|accepted-deviation|...", "source": "..."}}
        "sections": {},         # flat fallback if variants{} is empty
        "master": {"version": 0, "file": ""},
        "director_reviews": {}, # {"master": {"version": 1, "verdict": "pass", "html_freeze_pass": true, "watched_and_listened": true}}
        "cold_viewer_review": { # Required for Mode B autonomous-draft delivery
            "passed": False,
            "evaluator_thread": "",
            "master_sha256": "",
            "seconds_to_comprehension": None,
            "brand_heard": "",
        },
    }


def resolve_file(base: Path, raw: str) -> Path | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    p = Path(raw)
    return p if p.is_absolute() else (base / p)


def is_real_media(path: Path | None, expect_video: bool = False) -> bool:
    if path is None or not path.is_file() or path.stat().st_size == 0:
        return False
    ext = path.suffix.lower()
    return ext in (VIDEO_EXTS if expect_video else MEDIA_EXTS)


def version_approved(block: dict) -> bool:
    if not isinstance(block, dict):
        return False
    ver = block.get("version")
    app = block.get("approval")
    if not isinstance(ver, int) or ver < 1 or not isinstance(app, dict):
        return False
    return app.get("version") == ver and bool(str(app.get("note", "")).strip())


def active_engine(data: dict) -> str | None:
    ex = data.get("execution") or {}
    return ex.get("engine") or data.get("engine")


def max_comprehension_seconds(data: dict) -> float:
    brief = data.get("brief") or {}
    target = brief.get("target_seconds")
    if isinstance(target, (int, float)) and target > 0:
        return max(8.0, min(15.0, round(float(target) * 0.35, 2)))
    return 15.0


def check_audio_policy(data: dict) -> list[str]:
    errs = []
    audio = data.get("audio")
    if not isinstance(audio, dict):
        return errs
    music = audio.get("music") or {}
    if music.get("local_synthesis") is True:
        errs.append("FORBIDDEN: audio.music.local_synthesis is true. Background music must come from Google Lyria ONLY.")
    prov = music.get("provider")
    if prov is not None and prov not in ("google-lyria", "none"):
        errs.append(f"Invalid audio.music.provider {prov!r}. Must be 'google-lyria' or 'none'.")
    if music.get("required") and prov == "none":
        errs.append("Contradiction: audio.music.required is true while provider is 'none'.")
    sfx = audio.get("sfx") or {}
    if sfx.get("local_synthesis") is True:
        errs.append("FORBIDDEN: audio.sfx.local_synthesis is true. Never synthesize foley with NumPy/FFmpeg noise or sine waves; keep native clip audio or real recordings.")
    return errs


def variant_scope(data: dict, variant_id: str | None) -> tuple[list[str], dict, dict, str, dict]:
    variants = data.get("variants") or {}
    if variant_id:
        if variant_id not in variants:
            raise ValueError(f"Unknown variant {variant_id!r}. Available: {sorted(variants)}")
        v = variants[variant_id]
        return (
            v.get("required_shots") or [],
            v.get("sections") or {},
            v.get("master") or {"version": 0, "file": ""},
            f"master:{variant_id}",
            v.get("nle_handoff") or data.get("nle_handoff") or {},
        )
    if variants:
        all_req, all_sec = [], {}
        for vid, v in variants.items():
            for s in (v.get("required_shots") or []):
                if s not in all_req:
                    all_req.append(s)
            for k, sec in (v.get("sections") or {}).items():
                all_sec[f"{vid}:{k}"] = sec
        return (
            all_req,
            all_sec,
            data.get("master") or {"version": 0, "file": ""},
            "master",
            data.get("nle_handoff") or {},
        )
    return (
        data.get("required_shots") or [],
        data.get("sections") or {},
        data.get("master") or {"version": 0, "file": ""},
        "master",
        data.get("nle_handoff") or {},
    )


def evaluate(data: dict, base: Path, variant_id: str | None = None) -> dict:
    mode = data.get("mode", "full")
    if mode not in ("full", "edit-only", "solo-locked"):
        raise ValueError(f"Unsupported mode {mode!r}. Use full, edit-only, or solo-locked.")

    edit_cfg = data.get("edit") or {}
    edit_mode = edit_cfg.get("mode") or ("autonomous-draft" if data.get("schema_version", 4) < 4 else "nle-handoff")
    if edit_mode not in ("nle-handoff", "autonomous-draft"):
        raise ValueError(f"Unsupported edit.mode {edit_mode!r}. Use 'nle-handoff' or 'autonomous-draft'.")

    reasons: dict[str, list[str]] = {
        "pitch": [],
        "screenplay": [],
        "visual-lock": [],
        "generate-video": [],
        "assemble-partial": [],
        "edit": [],
        "deliver": [],
    }

    audio_errs = check_audio_policy(data)
    director_thread = str(data.get("director_thread") or "").strip()
    max_comp_s = max_comprehension_seconds(data)

    # Gate 01 -> pitch
    brief = data.get("brief") or {}
    if not brief.get("resolved"):
        reasons["pitch"].append("Brief is not resolved (set brief.resolved = true after creator answers).")
    brand = data.get("brand")
    if isinstance(brand, dict) and mode != "edit-only":
        if brand.get("source") not in ("creator-upload", "verified-site"):
            reasons["pitch"].append("Brand source unverified (set brand.source to 'creator-upload' or 'verified-site', never an old video).")
        if not brand.get("conflicts_resolved", True):
            reasons["pitch"].append("Unresolved brand identity conflict in brand.conflicts_resolved.")
    if mode == "full":
        research = data.get("research") or []
        if not research:
            reasons["pitch"].append("No research/reference entries logged in research[].")
        elif data.get("schema_version", 4) >= 4:
            has_lateral = any(
                isinstance(r, dict)
                and (r.get("kind") in ("watched-lateral", "creator-ref") or r.get("lateral") is True)
                for r in research
            )
            if not has_lateral:
                reasons["pitch"].append(
                    "Missing Borrowed-Spine lateral reference: log at least one watched non-category or creator-supplied reference "
                    "(kind='watched-lateral' or 'creator-ref') in research[]. Text-read competitor articles alone cause mode collapse."
                )

    # Gate 02 -> screenplay
    if mode == "full":
        reasons["screenplay"].extend(reasons["pitch"])
        ideas = data.get("ideas") or []
        valid_refs = {f"{x.get('thread')}@{x.get('version')}" for x in ideas if x.get("thread") and x.get("version")}
        sel = data.get("selected_idea")
        if not ideas:
            reasons["screenplay"].append("No visible idea threads recorded in ideas[].")
        if not sel or sel not in valid_refs:
            reasons["screenplay"].append("selected_idea must match a recorded '<thread>@<version>' after creator chooses.")
    elif mode == "solo-locked":
        reasons["screenplay"].extend(reasons["pitch"])

    # Gate 03 -> visual-lock
    if mode != "edit-only":
        reasons["visual-lock"].extend(reasons["screenplay"])
        reasons["visual-lock"].extend(audio_errs)
        sp = data.get("screenplay") or {}
        if not version_approved(sp):
            reasons["visual-lock"].append("Screenplay lacks explicit approval matching screenplay.version.")
        if mode == "full" and sp.get("dialogue_led", True) and not (sp.get("table_read_reviewers") or []):
            reasons["visual-lock"].append("Dialogue-led screenplay requires dialect table-read reviewers in screenplay.table_read_reviewers[].")
        if data.get("schema_version", 4) >= 4 and mode != "edit-only":
            cvt = sp.get("cold_viewer_test") or {}
            ev_thr = str(cvt.get("evaluator_thread") or "").strip()
            comp_s = cvt.get("seconds_to_comprehension")
            if not cvt.get("passed"):
                reasons["visual-lock"].append("Gate 03 Blind Cold-Viewer Script Test has not passed (screenplay.cold_viewer_test.passed).")
            if not ev_thr:
                reasons["visual-lock"].append("Record the fresh unbriefed thread ID in screenplay.cold_viewer_test.evaluator_thread.")
            elif director_thread and ev_thr == director_thread:
                reasons["visual-lock"].append("Blind Cold-Viewer Script Test must run in a separate unbriefed thread (evaluator_thread != director_thread).")
            if not isinstance(comp_s, (int, float)) or comp_s <= 0 or comp_s > max_comp_s:
                reasons["visual-lock"].append(f"Screenplay comprehension time ({comp_s!r}s) must be >0 and <= {max_comp_s}s.")
            music_req = bool(((data.get("audio") or {}).get("music") or {}).get("required", False))
            silence_beats = (data.get("audio") or {}).get("silence_beats") or []
            if music_req and not silence_beats:
                reasons["visual-lock"].append("Tension & Silence Curve missing: record explicit silence/drop beats in audio.silence_beats[] when music is planned.")
        sp_file = resolve_file(base, sp.get("file", ""))
        if sp.get("file"):
            if sp_file is None or not sp_file.is_file():
                reasons["visual-lock"].append(f"Screenplay file missing on disk: {sp.get('file')}")
            else:
                live_hash = file_sha256(sp_file)
                locked_hash = (sp.get("approval") or {}).get("sha256") or sp.get("sha256")
                if locked_hash and live_hash != locked_hash:
                    reasons["visual-lock"].append("APPROVAL DRIFT: screenplay file content changed after approval (SHA-256 mismatch). Bump version and re-approve.")

    # Gate 04 -> generate-video
    if mode == "edit-only":
        reasons["generate-video"].append("Mode is edit-only: external video generation is not authorized.")
    else:
        reasons["generate-video"].extend(reasons["visual-lock"])
        vis = data.get("visuals") or {}
        if not version_approved(vis):
            reasons["generate-video"].append("Visual lock lacks explicit approval matching visuals.version.")
        vfiles = vis.get("files") or []
        if not vfiles:
            reasons["generate-video"].append("No approved in-house visual files listed in visuals.files[].")
        for vf in vfiles:
            p = resolve_file(base, vf)
            if p is None or not p.is_file():
                reasons["generate-video"].append(f"Approved visual file missing on disk: {vf}")
        if active_engine(data) not in ("muse", "flow", "hybrid"):
            reasons["generate-video"].append("Set execution.engine to 'muse', 'flow', or 'hybrid' before generating video.")

    # Gate 05 -> assemble-partial & edit
    if mode != "edit-only":
        reasons["assemble-partial"].extend(reasons["generate-video"])
        reasons["edit"].extend(reasons["generate-video"])
    else:
        reasons["assemble-partial"].extend(audio_errs)
        reasons["edit"].extend(audio_errs)

    if edit_cfg.get("code_drawn_ui") is True:
        msg = "FORBIDDEN: edit.code_drawn_ui is true. Never draw fake phone UIs, bills, or ink animations with PIL/OpenCV."
        reasons["edit"].append(msg)
        reasons["assemble-partial"].append(msg)

    if data.get("schema_version", 4) >= 4:
        sl_path = resolve_file(base, edit_cfg.get("shot_log_file", ""))
        if not edit_cfg.get("multimodal_logged") or sl_path is None or not sl_path.is_file() or sl_path.stat().st_size == 0:
            msg = "Multimodal ShotLog missing: watch raw clips with a video+audio model and save edit.shot_log_file (edit.multimodal_logged=true) before cutting/exporting."
            reasons["edit"].append(msg)
            reasons["assemble-partial"].append(msg)
        if edit_mode == "autonomous-draft" and not edit_cfg.get("editor_multimodal"):
            msg = "FORBIDDEN: edit.mode='autonomous-draft' requires a video+audio multimodal editor (edit.editor_multimodal=true). Blind text-only models (Codex) cannot cut video."
            reasons["edit"].append(msg)
            reasons["assemble-partial"].append(msg)

    req_shots, sections, master, master_rev_key, handoff = variant_scope(data, variant_id)
    acc = data.get("accepted_returns") or {}
    if not req_shots:
        msg = f"No required_shots[] listed for {'variant ' + variant_id if variant_id else 'production'}."
        reasons["assemble-partial"].append(msg)
        reasons["edit"].append(msg)

    accepted_count = 0
    music_required = bool(((data.get("audio") or {}).get("music") or {}).get("required", False))
    for shot_id in req_shots:
        entry = acc.get(shot_id)
        if not isinstance(entry, dict) or entry.get("status") not in ("accepted", "accepted-deviation"):
            status = entry.get("status") if isinstance(entry, dict) else "missing"
            reasons["edit"].append(f"Required asset {shot_id} is {status} (must be accepted or accepted-deviation).")
            continue
        p = resolve_file(base, entry.get("file", ""))
        if not is_real_media(p):
            err = f"Asset {shot_id} file is missing, empty, or not a valid audio/video file: {entry.get('file')}"
            reasons["edit"].append(err)
            reasons["assemble-partial"].append(err)
            continue
        is_music = entry.get("kind") == "music" or shot_id.lower().startswith(("bgm", "theme", "music", "lyria"))
        src = entry.get("source", "")
        if src == "local-synth" or (is_music and music_required and src not in ("google-lyria", "creator-supplied-lyria")):
            err = f"FORBIDDEN AUDIO PROVENANCE on {shot_id}: source={src!r}. Music must be Google Lyria; foley must be native/recorded (never local-synth)."
            reasons["edit"].append(err)
            reasons["assemble-partial"].append(err)
            continue
        accepted_count += 1

    if req_shots and accepted_count == 0:
        reasons["assemble-partial"].append("Zero accepted media returns available yet for partial assembly.")

    # Gate 06 -> deliver
    reasons["deliver"].extend(reasons["edit"])
    if edit_mode == "nle-handoff":
        fcpxml_p = resolve_file(base, handoff.get("fcpxml_file", ""))
        if fcpxml_p is None or not fcpxml_p.is_file() or fcpxml_p.suffix.lower() != ".fcpxml":
            reasons["deliver"].append(f"NLE handoff missing valid .fcpxml timeline: {handoff.get('fcpxml_file')!r}")
        else:
            try:
                root = ET.parse(fcpxml_p).getroot()
                if root.tag != "fcpxml":
                    reasons["deliver"].append(f"Invalid FCPXML root tag <{root.tag}> in {fcpxml_p.name}.")
            except ET.ParseError as exc:
                reasons["deliver"].append(f"Malformed FCPXML in {fcpxml_p.name}: {exc}")
        cs_p = resolve_file(base, handoff.get("cut_sheet_file", ""))
        if cs_p is None or not cs_p.is_file() or cs_p.stat().st_size == 0:
            reasons["deliver"].append(f"NLE handoff missing 1-page CUT-SHEET.md: {handoff.get('cut_sheet_file')!r}")
        subclips = handoff.get("subclips") or []
        if not subclips:
            reasons["deliver"].append("NLE handoff lists zero exported subclips in nle_handoff.subclips[].")
        for sc in subclips:
            scp = resolve_file(base, sc)
            if not is_real_media(scp, expect_video=True):
                reasons["deliver"].append(f"NLE handoff sub-clip missing or not a video file: {sc}")
    else:
        # Mode B: restricted autonomous-draft
        reviews = data.get("director_reviews") or {}
        for sec_name, sec in sections.items():
            rev = reviews.get(sec_name)
            if not isinstance(rev, dict) or rev.get("verdict") != "pass" or rev.get("version") != sec.get("version"):
                reasons["deliver"].append(f"Section '{sec_name}' (v{sec.get('version')}) lacks matching passing Director QA review.")
            elif not (rev.get("html_freeze_pass") and rev.get("watched_and_listened")):
                reasons["deliver"].append(f"Section '{sec_name}' QA must confirm html_freeze_pass and watched_and_listened.")
        mfile = resolve_file(base, master.get("file", ""))
        if not is_real_media(mfile, expect_video=True):
            reasons["deliver"].append(f"Draft master video missing, empty, or not a video file: {master.get('file')}")
        mrev = reviews.get(master_rev_key) or reviews.get("master")
        if not isinstance(mrev, dict) or mrev.get("verdict") != "pass" or mrev.get("version") != master.get("version"):
            reasons["deliver"].append(f"Master (v{master.get('version')}) lacks matching passing Director QA review.")
        elif not (mrev.get("html_freeze_pass") and mrev.get("watched_and_listened")):
            reasons["deliver"].append("Master QA must confirm html_freeze_pass and watched_and_listened.")
        if data.get("schema_version", 4) >= 4:
            cvr = data.get("cold_viewer_review") or {}
            ev_thr = str(cvr.get("evaluator_thread") or "").strip()
            comp_s = cvr.get("seconds_to_comprehension")
            if not cvr.get("passed"):
                reasons["deliver"].append("Mode B delivery requires a passing unbriefed multimodal Cold-Viewer MP4 watch (cold_viewer_review.passed).")
            if not ev_thr:
                reasons["deliver"].append("Record fresh unbriefed evaluator thread ID in cold_viewer_review.evaluator_thread.")
            elif director_thread and ev_thr == director_thread:
                reasons["deliver"].append("Cold-Viewer MP4 review must come from a separate unbriefed thread (evaluator_thread != director_thread).")
            if not isinstance(comp_s, (int, float)) or comp_s <= 0 or comp_s > max_comp_s:
                reasons["deliver"].append(f"Cold-Viewer MP4 comprehension time ({comp_s!r}s) must be >0 and <= {max_comp_s}s.")
            if mfile is not None and mfile.is_file():
                live_mhash = file_sha256(mfile)
                if cvr.get("master_sha256") != live_mhash:
                    reasons["deliver"].append("cold_viewer_review.master_sha256 does not match the current master file hash (re-run blind MP4 watch on latest export).")

    gate_checks = [
        ("01-discover", reasons["pitch"]),
        ("02-pitch", reasons["screenplay"] if mode == "full" else []),
        ("03-screenplay", reasons["visual-lock"] if mode != "edit-only" else []),
        ("04-visual-lock", reasons["generate-video"] if mode != "edit-only" else []),
        ("05-production", reasons["edit"]),
        ("06-handoff-qa", reasons["deliver"]),
    ]
    current_gate = "complete"
    guidance = (
        "All gates satisfied. Ready to hand off editable NLE package (Timeline.fcpxml + sub-clips + Cut Sheet) to the creator."
        if edit_mode == "nle-handoff"
        else "All gates satisfied. Ready to deliver verified multimodal draft."
    )
    blockers: list[str] = []
    for gid, errs in gate_checks:
        if errs:
            current_gate = gid
            guidance = dict(GATES)[gid]
            blockers = errs
            break
    return {
        "mode": mode,
        "edit_mode": edit_mode,
        "variant": variant_id,
        "current_gate": current_gate,
        "guidance": guidance,
        "blockers": blockers,
        "actions": {k: {"allowed": not v, "blockers": v} for k, v in reasons.items()},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Create a new v4 production.json record.")
    p_init.add_argument("record", type=Path)
    p_init.add_argument("--title", default="Untitled film")
    p_init.add_argument("--mode", choices=("full", "edit-only", "solo-locked"), default="full")
    p_init.add_argument("--review-lang", default="en", help="Creator's preferred review language (e.g., ta, en).")
    p_init.add_argument("--edit-mode", choices=("nle-handoff", "autonomous-draft"), default="nle-handoff")

    p_hash = sub.add_parser("hash", help="Print SHA-256 content hash of a file for approval locking.")
    p_hash.add_argument("file", type=Path)

    p_next = sub.add_parser("next", help="Report earliest incomplete gate and next permitted work.")
    p_next.add_argument("record", type=Path)
    p_next.add_argument("--variant", help="Check a specific deliverable variant ID.")
    p_next.add_argument("--json", action="store_true")

    p_check = sub.add_parser("check", help="Check whether an action is permitted by current evidence.")
    p_check.add_argument("record", type=Path)
    p_check.add_argument("action", choices=("pitch", "screenplay", "visual-lock", "generate-video", "assemble-partial", "edit", "deliver"))
    p_check.add_argument("--variant", help="Check readiness for a specific deliverable variant ID.")
    p_check.add_argument("--json", action="store_true")

    args = ap.parse_args()
    try:
        if args.cmd == "hash":
            if not args.file.is_file():
                raise ValueError(f"File not found: {args.file}")
            print(file_sha256(args.file))
            return 0
        if args.cmd == "init":
            if args.record.exists():
                ap.error(f"{args.record} already exists. Inspect it instead of overwriting.")
            args.record.parent.mkdir(parents=True, exist_ok=True)
            args.record.write_text(
                json.dumps(starter(args.title, args.mode, args.review_lang, args.edit_mode), indent=2, ensure_ascii=False) + "\n",
                encoding="utf8",
            )
            print(f"Created {args.record} (schema=4, mode={args.mode}, edit_mode={args.edit_mode}, review_language={args.review_lang})")
            return 0

        data = json.loads(args.record.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("production.json must contain a JSON object.")
        report = evaluate(data, args.record.resolve().parent, variant_id=args.variant)

        if args.cmd == "next":
            if args.json:
                print(json.dumps(report, indent=2, ensure_ascii=False))
            else:
                vtag = f" [variant={args.variant}]" if args.variant else ""
                print(f"CURRENT GATE{vtag} (edit_mode={report['edit_mode']}): {report['current_gate']}")
                print(f"NEXT ACTION: {report['guidance']}")
                for b in report["blockers"]:
                    print(f"  - {b}")
            return 0

        act = report["actions"][args.action]
        if args.json:
            print(json.dumps({"action": args.action, "variant": args.variant, **act}, indent=2, ensure_ascii=False))
        elif act["allowed"]:
            print(f"ALLOWED: {args.action}" + (f" ({args.variant})" if args.variant else ""))
        else:
            print(f"BLOCKED: {args.action}" + (f" ({args.variant})" if args.variant else ""))
            for b in act["blockers"]:
                print(f"  - {b}")
            print(f"Current gate: {report['current_gate']} — {report['guidance']}")
        return 0 if act["allowed"] else 2
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
