#!/usr/bin/env python3
"""Evidence-driven gate checker (v5 — Clarity-First Producer & One-Paste Flow) for sago-video.

Enforces:
- Locked PROJECT-TRUTH contract (brand, sells, audience, project_type, creative_mode,
  creator_request, edit_owner, takeaway, cta, explicit voiceover & music choices) via `gate.py lock`
- Real screenplay file on disk + SHA-256 approval drift lock + AI-shootable physics check
- Strict Buyer-Persona Blind Cold-Viewer Script Test (<=5s showcase / <=8s story,
  brand_identified, cta_recalled, zero confusion flags, separate unbriefed thread)
- Spec-Pitch vs Client-Final separation (no nagging spec pitches for 6 street pickups)
- Hard Lyria-only music policy (never local synth BGM); creator_override allowed on spec-pitch SFX
- Real structured ShotLog JSON validation (accepts both clips[] and files[])
- Owner-specific delivery: `agent-edits-pitch` (multimodal editor + Tamil shaping + blind watch)
  vs `human-nle-finish` (valid FCPXML + CUT-SHEET + subclips + sequence order check)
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
    ("01-project-truth", "Complete Buyer Card, brand check, project_type/creative_mode/edit_owner, explicit VO/music choices, and run `gate.py lock` to freeze PROJECT-BRIEF.md."),
    ("02-concepts", "Present 3 grounded routes matching creator_request (A. Direct Showcase, B. 1-Benefit Human Moment, C. Clean Hook) and record creator's choice."),
    ("03-screenplay", "Write literal timed script (brand+offer by <=3s, <=3 proofs/beats), pass AI-Shootable Physics Filter and Buyer-Persona Blind Stranger Test, hash-lock & approve."),
    ("04-visual-lock", "Complete lean visual lock (real client photos pre-cropped first, Antigravity stills) with stable shot IDs and creator approval."),
    ("05-production", "Emit ONE paste-ready 00-FLOW-AGENT-MASTER-PROMPT.txt (last-2-lines model slot) + Voice.md/Music.md, inspect returns (flag 360p/dupes), write ShotLog.json."),
    ("06-edit-deliver", "Deliver per edit_owner: `agent-edits-pitch` (multimodal clean rebuild + HarfBuzz Tamil + 1 blind watch + remote link) OR `human-nle-finish` (FCPXML + Cut Sheet)."),
]


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def render_project_brief(truth: dict) -> str:
    lines = [
        "# PROJECT TRUTH (LOCKED — INJECT VERBATIM INTO EVERY PROMPT)",
        "",
        f"- **Brand:** {truth.get('brand', '').strip()}",
        f"- **Literally Sells:** {truth.get('sells', '').strip()}",
        f"- **Target Buyer & Town:** {truth.get('audience', '').strip()}",
        f"- **Buyer Top Checks:** {', '.join(truth.get('buyer_checks') or []) or 'Verify with client'}",
        f"- **Project Type:** {truth.get('project_type', '')} | **Creative Mode:** {truth.get('creative_mode', '')} | **Edit Owner:** {truth.get('edit_owner', '')}",
        f"- **Format:** {truth.get('target_seconds', 30)}s | {truth.get('aspect', '9:16')} | {truth.get('language', 'Tamil')}",
        f"- **Creator's Exact Request (Verbatim):** {truth.get('creator_request', '').strip()}",
        f"- **Optional Editing Reference (Pace/Type Only):** {truth.get('editing_ref', 'None') or 'None'}",
        f"- **Mandatory Visuals / Real Assets:** {', '.join(truth.get('mandatory_visuals') or []) or 'None specified'}",
        f"- **Stranger Takeaway (EN):** {truth.get('takeaway_en', '').strip()}",
        f"- **Stranger Takeaway (Local):** {truth.get('takeaway_local', '').strip() or 'Same as above'}",
        f"- **Closing Offer & CTA:** {truth.get('cta', '').strip()}",
        f"- **Voiceover Decision:** {truth.get('voiceover', '').strip()} | **Music Decision:** {truth.get('music', '').strip()}",
        f"- **Hard Constraints:** {truth.get('constraints', '').strip() or 'No invented claims, logos, prices, or impossible micro-physics.'}",
        "",
    ]
    return "\n".join(lines)


def starter(
    title: str,
    mode: str,
    review_lang: str,
    project_type: str = "spec-pitch",
    creative_mode: str = "showcase",
    edit_owner: str | None = None,
) -> dict:
    resolved_owner = edit_owner or ("agent-edits-pitch" if project_type == "spec-pitch" else "human-nle-finish")
    return {
        "schema_version": 5,
        "title": title,
        "mode": mode,  # "full" | "edit-only" | "solo-locked"
        "review_language": review_lang,
        "director_thread": "",
        "project_truth": {
            "brand": "" if mode != "edit-only" else title,
            "sells": "" if mode != "edit-only" else "Supplied edit footage",
            "audience": "" if mode != "edit-only" else "Target viewers",
            "buyer_checks": [],
            "project_type": project_type,     # "spec-pitch" | "client-final" | "social-reel"
            "creative_mode": creative_mode,   # "showcase" | "one-twist-story"
            "edit_owner": resolved_owner,     # "agent-edits-pitch" | "human-nle-finish"
            "target_seconds": 30,
            "aspect": "9:16",
            "language": review_lang,
            "creator_request": "" if mode != "edit-only" else "Edit supplied assets",
            "editing_ref": "",
            "mandatory_visuals": [],
            "takeaway_en": "" if mode != "edit-only" else title,
            "takeaway_local": "",
            "cta": "" if mode != "edit-only" else "As supplied",
            "voiceover": "google-ai-studio-tts",  # explicit choice or "none"
            "music": "google-lyria",              # "google-lyria" | "creator-supplied" | "none"
            "constraints": "No invented prices, claims, logos, or AI-impossible micro-physics.",
            "brief_file": "",
            "truth_sha256": "",
        },
        "brand": {
            "source": "verified-site" if mode == "edit-only" else "pending",  # "creator-upload" | "verified-site" | "pending"
            "asset": "",
            "conflicts_resolved": mode == "edit-only",
        },
        "brief": {"version": 1, "resolved": mode == "edit-only", "target_seconds": 30, "summary": ""},
        "research": [],  # optional reference notes [{"source": "...", "kind": "watched|creator-ref|read", "note": "..."}]
        "ideas": [],     # [{"id": "route-a", "provider": "...", "model": "...", "thread": "thr_...", "version": 1}]
        "selected_idea": None,  # "<thread>@<version>" or "route-a@1"
        "screenplay": {
            "version": 0,
            "file": "",
            "sha256": "",
            "dialogue_led": True,
            "shootability_checked": False,
            "table_read_reviewers": [],
            "cold_viewer_test": {
                "passed": False,
                "evaluator_thread": "",
                "seconds_to_comprehension": None,
                "brand_identified": False,
                "cta_recalled": False,
                "inferred_product": "",
                "confusion_flags": [],
            },
            "approval": None,  # {"version": 1, "sha256": "...", "note": "..."}
        },
        "audio": {
            "voice": {"provider": "google-ai-studio-tts", "required": True, "brand_phonetic_checked": False},
            "music": {"provider": "google-lyria", "required": True, "local_synthesis": False},
            "sfx": {"required": False, "local_synthesis": False, "creator_override": False},
        },
        "visuals": {
            "version": 0,
            "generator": "acp-antigravity",
            "files": [],
            "approval": None,  # {"version": 1, "note": "..."}
        },
        "execution": {
            "mode": "one-file-master",  # "one-file-master" | "delegated-queue" | "manual-pilot"
            "engine": "flow",           # "flow" | "muse" | "hybrid" | "supplied"
            "creator_model_slots": True,
        },
        "edit": {
            "owner": resolved_owner,    # "agent-edits-pitch" | "human-nle-finish"
            "multimodal_logged": False,
            "shot_log_file": "",
            "editor_multimodal": False,
            "code_drawn_ui": False,
            "tamil_shaping_checked": False,
            "pitch_substitutions_approved": False,
        },
        "nle_handoff": {
            "fcpxml_file": "",
            "cut_sheet_file": "",
            "subclips": [],
            "order_verified": False,
        },
        "variants": {},
        "required_shots": [],
        "accepted_returns": {},
        "sections": {},
        "master": {"version": 0, "file": ""},
        "director_reviews": {},
        "cold_viewer_review": {
            "passed": False,
            "evaluator_thread": "",
            "master_sha256": "",
            "seconds_to_comprehension": None,
            "brand_identified": False,
            "cta_recalled": False,
            "confusion_flags": [],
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


def validate_shotlog_file(path: Path | None) -> list[str]:
    if path is None or not path.is_file() or path.stat().st_size == 0:
        return ["Multimodal ShotLog file is missing or empty."]
    try:
        sl = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"ShotLog is not valid JSON ({path.name}): {exc}"]
    if not isinstance(sl, dict):
        return [f"ShotLog {path.name} must contain a JSON object."]
    entries = sl.get("clips") if isinstance(sl.get("clips"), list) else sl.get("files")
    if not isinstance(entries, list) or not entries:
        return [f"ShotLog {path.name} must contain a non-empty clips[] or files[] list."]
    for idx, item in enumerate(entries, 1):
        if not isinstance(item, dict) or not (item.get("source") or item.get("file") or item.get("path")):
            return [f"ShotLog {path.name} entry #{idx} is missing a source/file path."]
    return []


def check_project_truth(data: dict, base: Path, mode: str) -> list[str]:
    if mode == "edit-only":
        return []
    errs = []
    truth = data.get("project_truth") or {}
    if not isinstance(truth, dict):
        return ["Missing project_truth object in production.json."]
    required_str = ["brand", "sells", "audience", "creator_request", "takeaway_en", "cta", "voiceover", "music"]
    for field in required_str:
        if not str(truth.get(field) or "").strip():
            errs.append(f"project_truth.{field} is empty — complete Gate 01 understanding before pitching.")
    if truth.get("project_type") not in ("spec-pitch", "client-final", "social-reel"):
        errs.append("project_truth.project_type must be 'spec-pitch', 'client-final', or 'social-reel'.")
    if truth.get("creative_mode") not in ("showcase", "one-twist-story"):
        errs.append("project_truth.creative_mode must be 'showcase' or 'one-twist-story'.")
    if truth.get("edit_owner") not in ("agent-edits-pitch", "human-nle-finish"):
        errs.append("project_truth.edit_owner must be 'agent-edits-pitch' or 'human-nle-finish'.")

    bf = resolve_file(base, truth.get("brief_file", ""))
    locked_hash = str(truth.get("truth_sha256") or "").strip()
    if bf is None or not bf.is_file() or not locked_hash:
        errs.append("Run `gate.py lock production.json --brief PROJECT-BRIEF.md` to lock immutable PROJECT-TRUTH.")
    else:
        expected_text = render_project_brief(truth)
        expected_hash = hashlib.sha256(expected_text.encode("utf8")).hexdigest()
        live_hash = file_sha256(bf)
        if live_hash != locked_hash or expected_hash != locked_hash:
            errs.append("PROJECT-TRUTH DRIFT: project_truth or PROJECT-BRIEF.md changed after lock. Re-run `gate.py lock`.")
    return errs


def check_audio_policy(data: dict) -> list[str]:
    errs = []
    audio = data.get("audio") or {}
    truth = data.get("project_truth") or {}
    project_type = truth.get("project_type", "client-final")

    music = audio.get("music") or {}
    if music.get("local_synthesis") is True:
        errs.append("FORBIDDEN: audio.music.local_synthesis is true. Background music must come from Google Lyria or creator-supplied music ONLY.")
    prov = music.get("provider")
    if prov is not None and prov not in ("google-lyria", "creator-supplied", "none"):
        errs.append(f"Invalid audio.music.provider {prov!r}. Must be 'google-lyria', 'creator-supplied', or 'none'.")
    if music.get("required") and prov == "none":
        errs.append("Contradiction: audio.music.required is true while provider is 'none'.")

    sfx = audio.get("sfx") or {}
    if sfx.get("local_synthesis") is True:
        if not (project_type == "spec-pitch" and sfx.get("creator_override") is True):
            errs.append(
                "FORBIDDEN: audio.sfx.local_synthesis is true. Keep native clip foley/recorded SFX "
                "(only permitted on spec-pitch when creator explicitly authorizes audio.sfx.creator_override=true)."
            )
    return errs


def resolve_edit_owner(data: dict) -> str:
    truth = data.get("project_truth") or {}
    edit_cfg = data.get("edit") or {}
    owner = edit_cfg.get("owner") or truth.get("edit_owner")
    if owner in ("agent-edits-pitch", "human-nle-finish"):
        return owner
    # Backwards-compat with v4 edit.mode
    if edit_cfg.get("mode") == "autonomous-draft":
        return "agent-edits-pitch"
    return "human-nle-finish"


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
        return all_req, all_sec, data.get("master") or {"version": 0, "file": ""}, "master", data.get("nle_handoff") or {}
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
    schema_v = int(data.get("schema_version") or 5)
    truth = data.get("project_truth") or {}
    project_type = truth.get("project_type", "client-final")
    creative_mode = truth.get("creative_mode", "showcase")
    edit_owner = resolve_edit_owner(data)
    edit_cfg = data.get("edit") or {}
    director_thread = str(data.get("director_thread") or "").strip()

    max_comp_s = 5.0 if creative_mode == "showcase" else 8.0
    if schema_v < 5:
        max_comp_s = 15.0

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

    # Gate 01 -> pitch
    if schema_v >= 5:
        reasons["pitch"].extend(check_project_truth(data, base, mode))
    else:
        if not (data.get("brief") or {}).get("resolved"):
            reasons["pitch"].append("Brief is not resolved.")
    brand = data.get("brand")
    if isinstance(brand, dict) and mode != "edit-only":
        if brand.get("source") not in ("creator-upload", "verified-site"):
            reasons["pitch"].append("Brand source unverified (set brand.source to 'creator-upload' or 'verified-site', never an old video).")
        if not brand.get("conflicts_resolved", True):
            reasons["pitch"].append("Unresolved brand identity conflict in brand.conflicts_resolved.")

    # Gate 02 -> screenplay
    if mode == "full":
        reasons["screenplay"].extend(reasons["pitch"])
        ideas = data.get("ideas") or []
        valid_refs = {f"{x.get('thread') or x.get('id')}@{x.get('version')}" for x in ideas if (x.get("thread") or x.get("id")) and x.get("version")}
        sel = data.get("selected_idea")
        if not ideas:
            reasons["screenplay"].append("No concept routes recorded in ideas[].")
        if not sel or sel not in valid_refs:
            reasons["screenplay"].append("selected_idea must match a recorded '<thread-or-id>@<version>' after creator selects a route.")
    elif mode == "solo-locked":
        reasons["screenplay"].extend(reasons["pitch"])

    # Gate 03 -> visual-lock
    if mode != "edit-only":
        reasons["visual-lock"].extend(reasons["screenplay"])
        reasons["visual-lock"].extend(audio_errs)
        sp = data.get("screenplay") or {}
        if not version_approved(sp):
            reasons["visual-lock"].append("Screenplay lacks explicit approval matching screenplay.version.")
        sp_file = resolve_file(base, sp.get("file", ""))
        if sp_file is None or not sp_file.is_file() or sp_file.stat().st_size == 0:
            reasons["visual-lock"].append(f"Screenplay file missing or empty on disk: {sp.get('file')!r}")
        else:
            live_hash = file_sha256(sp_file)
            locked_hash = (sp.get("approval") or {}).get("sha256") or sp.get("sha256")
            if not locked_hash:
                reasons["visual-lock"].append("Screenplay approval lacks SHA-256 content hash (`gate.py hash`).")
            elif live_hash != locked_hash:
                reasons["visual-lock"].append("APPROVAL DRIFT: screenplay file changed after approval (SHA-256 mismatch). Bump version and re-approve.")
        if schema_v >= 5:
            if not sp.get("shootability_checked"):
                reasons["visual-lock"].append("Complete AI-Shootable Physics Filter before visual generation (screenplay.shootability_checked=true).")
            cvt = sp.get("cold_viewer_test") or {}
            ev_thr = str(cvt.get("evaluator_thread") or "").strip()
            comp_s = cvt.get("seconds_to_comprehension")
            conf_flags = cvt.get("confusion_flags") or []
            if not cvt.get("passed"):
                reasons["visual-lock"].append("Gate 03 Buyer-Persona Blind Stranger Test has not passed.")
            if not ev_thr:
                reasons["visual-lock"].append("Record fresh unbriefed evaluator thread ID in screenplay.cold_viewer_test.evaluator_thread.")
            elif director_thread and ev_thr == director_thread:
                reasons["visual-lock"].append("Buyer Stranger Test must run in a separate unbriefed thread (evaluator_thread != director_thread).")
            if not cvt.get("brand_identified"):
                reasons["visual-lock"].append("Stranger Test failed: buyer did not accurately identify brand/product (brand_identified=false).")
            if not cvt.get("cta_recalled"):
                reasons["visual-lock"].append("Stranger Test failed: buyer did not recall the closing offer/CTA (cta_recalled=false).")
            if conf_flags:
                reasons["visual-lock"].append(f"Stranger Test reported unresolved confusion flags: {conf_flags}. Fix script before visuals.")
            if not isinstance(comp_s, (int, float)) or comp_s <= 0 or comp_s > max_comp_s:
                reasons["visual-lock"].append(
                    f"Screenplay comprehension ({comp_s!r}s) exceeds {creative_mode} cap of <= {max_comp_s}s."
                )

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
            reasons["generate-video"].append("No approved reference/visual files listed in visuals.files[].")
        for vf in vfiles:
            p = resolve_file(base, vf)
            if p is None or not p.is_file():
                reasons["generate-video"].append(f"Approved visual file missing on disk: {vf}")

    # Gate 05 -> assemble-partial & edit
    if mode != "edit-only":
        reasons["assemble-partial"].extend(reasons["generate-video"])
        reasons["edit"].extend(reasons["generate-video"])
    else:
        reasons["assemble-partial"].extend(audio_errs)
        reasons["edit"].extend(audio_errs)

    if edit_cfg.get("code_drawn_ui") is True:
        msg = "FORBIDDEN: edit.code_drawn_ui is true. Never draw fake phone UIs, bills, or ink trails with PIL/OpenCV."
        reasons["edit"].append(msg)
        reasons["assemble-partial"].append(msg)

    sl_path = resolve_file(base, edit_cfg.get("shot_log_file", ""))
    if not edit_cfg.get("multimodal_logged"):
        msg = "Multimodal watch required: watch raw clips with a video+audio model and set edit.multimodal_logged=true."
        reasons["edit"].append(msg)
        reasons["assemble-partial"].append(msg)
    for err in validate_shotlog_file(sl_path):
        reasons["edit"].append(err)
        reasons["assemble-partial"].append(err)

    if edit_owner == "agent-edits-pitch" and not edit_cfg.get("editor_multimodal"):
        msg = "FORBIDDEN: agent-edits-pitch requires a video+audio multimodal editor (edit.editor_multimodal=true). Blind text-only Codex cannot cut video."
        reasons["edit"].append(msg)
        reasons["assemble-partial"].append(msg)

    req_shots, sections, master, master_rev_key, handoff = variant_scope(data, variant_id)
    acc = data.get("accepted_returns") or {}
    if not req_shots:
        msg = f"No required_shots[] listed for {'variant ' + variant_id if variant_id else 'production'}."
        reasons["assemble-partial"].append(msg)
        reasons["edit"].append(msg)

    accepted_count = 0
    pitch_subs = bool(project_type == "spec-pitch" and edit_cfg.get("pitch_substitutions_approved"))
    music_required = bool(((data.get("audio") or {}).get("music") or {}).get("required", False))
    for shot_id in req_shots:
        entry = acc.get(shot_id)
        if not isinstance(entry, dict) or entry.get("status") not in ("accepted", "accepted-deviation", "pitch-substituted"):
            status = entry.get("status") if isinstance(entry, dict) else "missing"
            if not (pitch_subs and isinstance(entry, dict) and entry.get("optional_for_pitch")):
                reasons["edit"].append(f"Required asset {shot_id} is {status} (must be accepted, accepted-deviation, or pitch-substituted).")
            continue
        if entry.get("status") == "pitch-substituted":
            if project_type != "spec-pitch":
                reasons["edit"].append(f"Asset {shot_id} uses pitch-substituted status, which is not permitted for {project_type}.")
            else:
                accepted_count += 1
            continue
        p = resolve_file(base, entry.get("file", ""))
        if not is_real_media(p):
            err = f"Asset {shot_id} file is missing, empty, or not a valid audio/video file: {entry.get('file')}"
            reasons["edit"].append(err)
            reasons["assemble-partial"].append(err)
            continue
        is_music = entry.get("kind") == "music" or shot_id.lower().startswith(("bgm", "theme", "music", "lyria"))
        src = entry.get("source", "")
        if is_music and (src == "local-synth" or (music_required and src not in ("google-lyria", "creator-supplied", "creator-supplied-lyria"))):
            err = f"FORBIDDEN MUSIC PROVENANCE on {shot_id}: source={src!r}. Must be 'google-lyria' or 'creator-supplied'."
            reasons["edit"].append(err)
            reasons["assemble-partial"].append(err)
            continue
        if not is_music and src == "local-synth":
            if not (project_type == "spec-pitch" and (data.get("audio") or {}).get("sfx", {}).get("creator_override") is True):
                err = f"FORBIDDEN AUDIO PROVENANCE on {shot_id}: local-synth requires explicit spec-pitch creator_override."
                reasons["edit"].append(err)
                reasons["assemble-partial"].append(err)
                continue
        accepted_count += 1

    if req_shots and accepted_count == 0:
        reasons["assemble-partial"].append("Zero accepted media returns available yet for partial assembly.")

    # Gate 06 -> deliver
    reasons["deliver"].extend(reasons["edit"])
    if edit_owner == "human-nle-finish":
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
        if schema_v >= 5 and not handoff.get("order_verified"):
            reasons["deliver"].append("Verify NLE handoff sequence matches screenplay story order (nle_handoff.order_verified=true).")
    else:
        # agent-edits-pitch
        lang = str(truth.get("language") or data.get("review_language") or "").lower()
        if schema_v >= 5 and lang.startswith("ta") and not edit_cfg.get("tamil_shaping_checked"):
            reasons["deliver"].append("Verify Tamil HarfBuzz/libass Spacing=0 shaping visually on exported frames (edit.tamil_shaping_checked=true).")
        reviews = data.get("director_reviews") or {}
        for sec_name, sec in sections.items():
            rev = reviews.get(sec_name)
            if not isinstance(rev, dict) or rev.get("verdict") != "pass" or rev.get("version") != sec.get("version"):
                reasons["deliver"].append(f"Section '{sec_name}' (v{sec.get('version')}) lacks matching passing QA review.")
            elif not (rev.get("html_freeze_pass") and rev.get("watched_and_listened")):
                reasons["deliver"].append(f"Section '{sec_name}' QA must confirm html_freeze_pass and watched_and_listened.")
        mfile = resolve_file(base, master.get("file", ""))
        if not is_real_media(mfile, expect_video=True):
            reasons["deliver"].append(f"Master video missing, empty, or not a video file: {master.get('file')!r}")
        mrev = reviews.get(master_rev_key) or reviews.get("master")
        if not isinstance(mrev, dict) or mrev.get("verdict") != "pass" or mrev.get("version") != master.get("version"):
            reasons["deliver"].append(f"Master (v{master.get('version')}) lacks matching passing QA review.")
        elif not (mrev.get("html_freeze_pass") and mrev.get("watched_and_listened")):
            reasons["deliver"].append("Master QA must confirm html_freeze_pass and watched_and_listened.")
        cvr = data.get("cold_viewer_review") or {}
        ev_thr = str(cvr.get("evaluator_thread") or "").strip()
        comp_s = cvr.get("seconds_to_comprehension")
        if not cvr.get("passed"):
            reasons["deliver"].append("Agent-edited delivery requires 1 passing unbriefed multimodal Cold-Viewer MP4 watch (cold_viewer_review.passed).")
        if not ev_thr:
            reasons["deliver"].append("Record fresh unbriefed evaluator thread ID in cold_viewer_review.evaluator_thread.")
        elif director_thread and ev_thr == director_thread:
            reasons["deliver"].append("Cold-Viewer MP4 review must come from a separate unbriefed thread (evaluator_thread != director_thread).")
        if not cvr.get("brand_identified"):
            reasons["deliver"].append("Cold-Viewer MP4 review failed: brand/product not accurately identified.")
        if not isinstance(comp_s, (int, float)) or comp_s <= 0 or comp_s > max(max_comp_s, 10.0):
            reasons["deliver"].append(f"Cold-Viewer MP4 comprehension ({comp_s!r}s) exceeded threshold.")
        if mfile is not None and mfile.is_file():
            live_mhash = file_sha256(mfile)
            if cvr.get("master_sha256") != live_mhash:
                reasons["deliver"].append("cold_viewer_review.master_sha256 does not match the current master file hash.")

    gate_checks = [
        ("01-project-truth", reasons["pitch"]),
        ("02-concepts", reasons["screenplay"] if mode == "full" else []),
        ("03-screenplay", reasons["visual-lock"] if mode != "edit-only" else []),
        ("04-visual-lock", reasons["generate-video"] if mode != "edit-only" else []),
        ("05-production", reasons["edit"]),
        ("06-edit-deliver", reasons["deliver"]),
    ]
    current_gate = "complete"
    guidance = (
        "All gates satisfied. Ready to hand off editable NLE package (Timeline.fcpxml + sub-clips + Cut Sheet)."
        if edit_owner == "human-nle-finish"
        else "All gates satisfied. Ready to deliver watchable concept cut with clickable preview link."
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
        "project_type": project_type,
        "creative_mode": creative_mode,
        "edit_owner": edit_owner,
        "variant": variant_id,
        "current_gate": current_gate,
        "guidance": guidance,
        "blockers": blockers,
        "actions": {k: {"allowed": not v, "blockers": v} for k, v in reasons.items()},
    }


def lock_truth(record_path: Path, brief_path: Path) -> None:
    data = json.loads(record_path.read_text(encoding="utf-8-sig"))
    truth = data.get("project_truth")
    if not isinstance(truth, dict):
        raise ValueError("production.json has no project_truth object.")
    missing = [f for f in ("brand", "sells", "audience", "creator_request", "takeaway_en", "cta", "voiceover", "music")
               if not str(truth.get(f) or "").strip()]
    if missing:
        raise ValueError(f"Cannot lock PROJECT-BRIEF.md — empty project_truth fields: {', '.join(missing)}")
    rendered = render_project_brief(truth)
    brief_path.parent.mkdir(parents=True, exist_ok=True)
    brief_path.write_text(rendered, encoding="utf8")
    digest = file_sha256(brief_path)
    try:
        rel_brief = str(brief_path.resolve().relative_to(record_path.resolve().parent))
    except ValueError:
        rel_brief = str(brief_path.resolve())
    truth["brief_file"] = rel_brief
    truth["truth_sha256"] = digest
    data["brief"] = {
        **(data.get("brief") or {}),
        "resolved": True,
        "target_seconds": truth.get("target_seconds", 30),
        "summary": truth.get("takeaway_en", ""),
    }
    data["edit"] = {**(data.get("edit") or {}), "owner": truth.get("edit_owner", "agent-edits-pitch")}
    record_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print(f"LOCKED: {brief_path} (sha256={digest[:12]}...)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Create a new v5 production.json record.")
    p_init.add_argument("record", type=Path)
    p_init.add_argument("--title", default="Untitled ad")
    p_init.add_argument("--mode", choices=("full", "edit-only", "solo-locked"), default="full")
    p_init.add_argument("--type", dest="project_type", choices=("spec-pitch", "client-final", "social-reel"), default="spec-pitch")
    p_init.add_argument("--creative-mode", choices=("showcase", "one-twist-story"), default="showcase")
    p_init.add_argument("--owner", dest="edit_owner", choices=("agent-edits-pitch", "human-nle-finish"), default=None)
    p_init.add_argument("--review-lang", default="ta", help="Creator's preferred review language (e.g., ta, en).")

    p_lock = sub.add_parser("lock", help="Render and SHA-256 lock PROJECT-BRIEF.md from project_truth.")
    p_lock.add_argument("record", type=Path)
    p_lock.add_argument("--brief", type=Path, default=None, help="Output path for PROJECT-BRIEF.md.")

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
            obj = starter(args.title, args.mode, args.review_lang, args.project_type, args.creative_mode, args.edit_owner)
            args.record.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
            print(f"Created {args.record} (schema=5, type={args.project_type}, creative={args.creative_mode}, owner={obj['project_truth']['edit_owner']})")
            return 0
        if args.cmd == "lock":
            bp = args.brief or (args.record.resolve().parent / "PROJECT-BRIEF.md")
            lock_truth(args.record, bp)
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
                print(f"CURRENT GATE{vtag} ({report['project_type']} | {report['creative_mode']} | {report['edit_owner']}): {report['current_gate']}")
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
