#!/usr/bin/env python3
"""Evidence-driven gate checker (v3) for sago-video production.json records.

Enforces:
- Verified brand identity (never stale old-video palette)
- Hash-locked approved screenplay + mandatory dialogue table-read
- Hard Lyria-only music policy (blocks local BGM synthesis)
- Validated visual lock, execution mode, and real media files (never .md as footage)
- Per-variant (--variant) and partial-return (assemble-partial) readiness
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi"}
AUDIO_EXTS = {".wav", ".mp3", ".m4a", ".flac", ".aac", ".ogg", ".opus"}
MEDIA_EXTS = VIDEO_EXTS | AUDIO_EXTS

GATES = [
    ("01-discover", "Discuss brief, verify current brand assets, research niche ads, and freeze brief."),
    ("02-pitch", "Spawn visible cross-provider idea threads, check diversity, and wait for creator selection."),
    ("03-screenplay", "Write screenplay + soundtrack decision, run 2-model dialogue table-read, hash-lock, and stop for approval."),
    ("04-visual-lock", "Run fast Antigravity visual passes (4A Look -> 4B Blocking -> 4C Anchors) and confirm execution mode & engine."),
    ("05-production", "Ship one canonical bundle (packets.py bundle --replace), inspect returns, record deviations, and accept required variant media."),
    ("06-edit-qa", "Slice multi-shot blocks, cut sound-first, pass 7-point Director QA + 5-frame HTML Freeze Test, and deliver."),
]


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def starter(title: str, mode: str, review_lang: str) -> dict:
    return {
        "schema_version": 3,
        "title": title,
        "mode": mode,  # "full" | "edit-only" | "solo-locked"
        "review_language": review_lang,
        "brand": {
            "source": "verified-site" if mode == "edit-only" else "pending",  # "creator-upload" | "verified-site" | "pending"
            "asset": "",
            "conflicts_resolved": mode == "edit-only",
        },
        "brief": {"version": 1, "resolved": mode == "edit-only", "summary": ""},
        "research": [],  # [{"source": "...", "kind": "watched|read", "note": "..."}]
        "ideas": [],     # [{"id": "neon", "provider": "...", "model": "...", "thread": "thr_...", "version": 1}]
        "selected_idea": None,  # "<thread>@<version>"
        "screenplay": {
            "version": 0,
            "file": "",
            "sha256": "",
            "dialogue_led": True,
            "table_read_reviewers": [],  # ["thr_...", "thr_..."]
            "approval": None,            # {"version": 1, "sha256": "...", "note": "..."}
        },
        "audio": {
            "voice": {"provider": "google-ai-studio-tts", "required": True},
            "music": {
                "provider": "google-lyria",   # "google-lyria" | "none"
                "required": True,
                "local_synthesis": False,
            },
            "sfx": {"required": False},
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
        "variants": {},         # {"whatsapp_ta": {"aspect": "9:16", "required_shots": [...], "master": {"version": 0, "file": ""}, "sections": {}}}
        "required_shots": [],   # optional flat fallback if variants{} is empty
        "accepted_returns": {}, # {"B01": {"file": "...", "kind": "video|voice|music|audio", "status": "accepted|accepted-deviation|retake|quota-blocked|pending", "source": "google-lyria", "deviation_note": ""}}
        "sections": {},         # flat fallback if variants{} is empty
        "master": {"version": 0, "file": ""},
        "director_reviews": {}, # {"master": {"version": 1, "verdict": "pass", "html_freeze_pass": true, "watched_and_listened": true}}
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
    return errs


def variant_scope(data: dict, variant_id: str | None) -> tuple[list[str], dict, dict, str]:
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
        )
    if variants:
        all_req, all_sec = [], {}
        for vid, v in variants.items():
            for s in (v.get("required_shots") or []):
                if s not in all_req:
                    all_req.append(s)
            for k, sec in (v.get("sections") or {}).items():
                all_sec[f"{vid}:{k}"] = sec
        return all_req, all_sec, data.get("master") or {"version": 0, "file": ""}, "master"
    return (
        data.get("required_shots") or [],
        data.get("sections") or {},
        data.get("master") or {"version": 0, "file": ""},
        "master",
    )


def evaluate(data: dict, base: Path, variant_id: str | None = None) -> dict:
    mode = data.get("mode", "full")
    if mode not in ("full", "edit-only", "solo-locked"):
        raise ValueError(f"Unsupported mode {mode!r}. Use full, edit-only, or solo-locked.")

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
    brief = data.get("brief") or {}
    if not brief.get("resolved"):
        reasons["pitch"].append("Brief is not resolved (set brief.resolved = true after creator answers).")
    brand = data.get("brand")
    if isinstance(brand, dict) and mode != "edit-only":
        if brand.get("source") not in ("creator-upload", "verified-site"):
            reasons["pitch"].append("Brand source unverified (set brand.source to 'creator-upload' or 'verified-site', never an old video).")
        if not brand.get("conflicts_resolved", True):
            reasons["pitch"].append("Unresolved brand identity conflict in brand.conflicts_resolved.")
    if mode == "full" and not (data.get("research") or []):
        reasons["pitch"].append("No niche research entries logged in research[].")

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
            reasons["visual-lock"].append("Dialogue-led screenplay requires Gate 03 table-read reviewers in screenplay.table_read_reviewers[].")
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

    # Gate 05 -> assemble-partial & edit (FIXED: inherits generate-video in non-edit-only modes!)
    if mode != "edit-only":
        reasons["assemble-partial"].extend(reasons["generate-video"])
        reasons["edit"].extend(reasons["generate-video"])
    else:
        reasons["assemble-partial"].extend(audio_errs)
        reasons["edit"].extend(audio_errs)

    req_shots, sections, master, master_rev_key = variant_scope(data, variant_id)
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
            err = f"FORBIDDEN MUSIC PROVENANCE on {shot_id}: source={src!r}. Must be 'google-lyria' or 'creator-supplied-lyria'."
            reasons["edit"].append(err)
            reasons["assemble-partial"].append(err)
            continue
        accepted_count += 1

    if req_shots and accepted_count == 0:
        reasons["assemble-partial"].append("Zero accepted media returns available yet for partial assembly.")

    # Gate 06 -> deliver
    reasons["deliver"].extend(reasons["edit"])
    reviews = data.get("director_reviews") or {}
    for sec_name, sec in sections.items():
        rev = reviews.get(sec_name)
        if not isinstance(rev, dict) or rev.get("verdict") != "pass" or rev.get("version") != sec.get("version"):
            reasons["deliver"].append(f"Section '{sec_name}' (v{sec.get('version')}) lacks matching passing Director QA review.")
        elif not (rev.get("html_freeze_pass") and rev.get("watched_and_listened")):
            reasons["deliver"].append(f"Section '{sec_name}' QA must confirm html_freeze_pass and watched_and_listened.")
    mfile = resolve_file(base, master.get("file", ""))
    if not is_real_media(mfile, expect_video=True):
        reasons["deliver"].append(f"Final master video missing, empty, or not a video file: {master.get('file')}")
    mrev = reviews.get(master_rev_key) or reviews.get("master")
    if not isinstance(mrev, dict) or mrev.get("verdict") != "pass" or mrev.get("version") != master.get("version"):
        reasons["deliver"].append(f"Master (v{master.get('version')}) lacks matching passing Director QA review.")
    elif not (mrev.get("html_freeze_pass") and mrev.get("watched_and_listened")):
        reasons["deliver"].append("Master QA must confirm html_freeze_pass and watched_and_listened.")

    gate_checks = [
        ("01-discover", reasons["pitch"]),
        ("02-pitch", reasons["screenplay"] if mode == "full" else []),
        ("03-screenplay", reasons["visual-lock"] if mode != "edit-only" else []),
        ("04-visual-lock", reasons["generate-video"] if mode != "edit-only" else []),
        ("05-production", reasons["edit"]),
        ("06-edit-qa", reasons["deliver"]),
    ]
    current_gate = "complete"
    guidance = "All gates satisfied. Ready to deliver verified master."
    blockers: list[str] = []
    for gid, errs in gate_checks:
        if errs:
            current_gate = gid
            guidance = dict(GATES)[gid]
            blockers = errs
            break
    return {
        "mode": mode,
        "variant": variant_id,
        "current_gate": current_gate,
        "guidance": guidance,
        "blockers": blockers,
        "actions": {k: {"allowed": not v, "blockers": v} for k, v in reasons.items()},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Create a new v3 production.json record.")
    p_init.add_argument("record", type=Path)
    p_init.add_argument("--title", default="Untitled film")
    p_init.add_argument("--mode", choices=("full", "edit-only", "solo-locked"), default="full")
    p_init.add_argument("--review-lang", default="en", help="Creator's preferred review language (e.g., ta, en).")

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
            args.record.write_text(json.dumps(starter(args.title, args.mode, args.review_lang), indent=2, ensure_ascii=False) + "\n", encoding="utf8")
            print(f"Created {args.record} (schema=3, mode={args.mode}, review_language={args.review_lang})")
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
                print(f"CURRENT GATE{vtag}: {report['current_gate']}")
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
