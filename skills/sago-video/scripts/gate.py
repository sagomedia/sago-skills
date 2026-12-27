#!/usr/bin/env python3
"""Evidence-driven gate checker for sago-video production.json records."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

GATES = [
    ("01-discover", "Discuss brief, inspect sources, research real niche ads, and freeze brief."),
    ("02-pitch", "Spawn visible cross-provider idea threads, compare originals, and wait for selection."),
    ("03-screenplay", "Write full script, timed screenplay, visual bible, and speech modes; stop for approval."),
    ("04-visual-lock", "Generate character sheets, prop/set plates, storyboard grid, and full-res keyframes in-house; stop for visual approval and engine choice (muse/flow)."),
    ("05-production", "Ship approved generation packets (Wave 1 hardest-shot pilot first), inspect returns, and accept every required shot."),
    ("06-edit-qa", "Edit commercial cut (or dispatch visible section editors), run 7-point Director QA on every section and master, and deliver."),
]


def starter(title: str, mode: str) -> dict:
    return {
        "schema_version": 2,
        "title": title,
        "mode": mode,  # "full" | "edit-only" | "solo-locked"
        "brief": {"version": 1, "resolved": mode == "edit-only", "summary": ""},
        "research": [],  # [{"source": "...", "kind": "watched|read", "note": "..."}]
        "ideas": [],     # [{"id": "neon", "provider": "...", "model": "...", "thread": "thr_...", "version": 1}]
        "selected_idea": None,  # e.g. "thr_...@1"
        "screenplay": {"version": 0, "file": "", "approval": None},  # approval: {"version": 1, "note": "..."}
        "visuals": {"version": 0, "files": [], "approval": None},
        "engine": None,  # "muse" | "flow" | "hybrid" | "supplied"
        "required_shots": [],  # ["S01", "S02"]
        "accepted_returns": {},  # {"S01": {"file": "path/to/S01.mp4", "status": "accepted", "notes": "..."}}
        "sections": {},  # {"opening": {"editor_thread": "thr_...", "version": 1, "file": "..."}}
        "master": {"version": 0, "file": ""},
        "director_reviews": {},  # {"opening": {"version": 1, "verdict": "pass", "html_freeze_pass": true, "watched_and_listened": true}, "master": {...}}
    }


def resolve_file(base: Path, raw: str) -> Path | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    p = Path(raw)
    return p if p.is_absolute() else (base / p)


def version_approved(block: dict) -> bool:
    if not isinstance(block, dict):
        return False
    ver = block.get("version")
    app = block.get("approval")
    if not isinstance(ver, int) or ver < 1 or not isinstance(app, dict):
        return False
    return app.get("version") == ver and bool(str(app.get("note", "")).strip())


def evaluate(data: dict, base: Path) -> dict:
    mode = data.get("mode", "full")
    if mode not in ("full", "edit-only", "solo-locked"):
        raise ValueError(f"Unsupported mode {mode!r}. Use full, edit-only, or solo-locked.")

    reasons = {
        "pitch": [],
        "screenplay": [],
        "visual-lock": [],
        "generate-video": [],
        "edit": [],
        "deliver": [],
    }

    # Gate 01 -> pitch
    brief = data.get("brief") or {}
    if not brief.get("resolved"):
        reasons["pitch"].append("Brief is not resolved (set brief.resolved = true after creator answers).")
    research = data.get("research") or []
    if mode == "full" and not research:
        reasons["pitch"].append("No niche research entries logged in research[] (log watched/read sources or explicit offline note).")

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
        sp = data.get("screenplay") or {}
        if not version_approved(sp):
            reasons["visual-lock"].append("Screenplay lacks explicit approval matching screenplay.version.")
        sp_file = resolve_file(base, sp.get("file", ""))
        if sp_file is not None and not sp_file.is_file():
            reasons["visual-lock"].append(f"Screenplay file missing: {sp.get('file')}")

    # Gate 04 -> generate-video
    if mode != "edit-only":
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
        if data.get("engine") not in ("muse", "flow", "hybrid"):
            reasons["generate-video"].append("Set engine to 'muse', 'flow', or 'hybrid' before generating video packets.")

    # Gate 05 -> edit
    if mode != "edit-only":
        reasons["edit"].extend(reasons["visual-lock"])
    req = data.get("required_shots") or []
    acc = data.get("accepted_returns") or {}
    if not req:
        reasons["edit"].append("required_shots[] is empty; list every required shot/audio ID before editing.")
    for shot_id in req:
        entry = acc.get(shot_id)
        if not isinstance(entry, dict) or entry.get("status") != "accepted":
            reasons["edit"].append(f"Required asset {shot_id} is not accepted in accepted_returns.")
            continue
        p = resolve_file(base, entry.get("file", ""))
        if p is None or not p.is_file() or p.stat().st_size == 0:
            reasons["edit"].append(f"Accepted asset file for {shot_id} is missing or empty: {entry.get('file')}")

    # Gate 06 -> deliver
    reasons["deliver"].extend(reasons["edit"])
    reviews = data.get("director_reviews") or {}
    sections = data.get("sections") or {}
    for sec_name, sec in sections.items():
        rev = reviews.get(sec_name)
        if not isinstance(rev, dict) or rev.get("verdict") != "pass" or rev.get("version") != sec.get("version"):
            reasons["deliver"].append(f"Section '{sec_name}' (v{sec.get('version')}) has no matching passing Director QA review.")
        elif not (rev.get("html_freeze_pass") and rev.get("watched_and_listened")):
            reasons["deliver"].append(f"Section '{sec_name}' QA review must confirm html_freeze_pass and watched_and_listened.")
    master = data.get("master") or {}
    mfile = resolve_file(base, master.get("file", ""))
    if mfile is None or not mfile.is_file() or mfile.stat().st_size == 0:
        reasons["deliver"].append("Final master file missing or empty in master.file.")
    mrev = reviews.get("master")
    if not isinstance(mrev, dict) or mrev.get("verdict") != "pass" or mrev.get("version") != master.get("version"):
        reasons["deliver"].append(f"Master (v{master.get('version')}) has no matching passing Director QA review.")
    elif not (mrev.get("html_freeze_pass") and mrev.get("watched_and_listened")):
        reasons["deliver"].append("Master QA review must confirm html_freeze_pass and watched_and_listened.")

    # Earliest incomplete gate
    gate_checks = [
        ("01-discover", reasons["pitch"]),
        ("02-pitch", reasons["screenplay"] if mode == "full" else []),
        ("03-screenplay", reasons["visual-lock"] if mode != "edit-only" else []),
        ("04-visual-lock", reasons["generate-video"] if mode != "edit-only" else []),
        ("05-production", reasons["edit"]),
        ("06-edit-qa", reasons["deliver"]),
    ]
    current_gate = "complete"
    guidance = "All gates satisfied. Ready to present verified delivery."
    blockers = []
    for gid, errs in gate_checks:
        if errs:
            current_gate = gid
            guidance = dict(GATES)[gid]
            blockers = errs
            break
    return {
        "mode": mode,
        "current_gate": current_gate,
        "guidance": guidance,
        "blockers": blockers,
        "actions": {k: {"allowed": not v, "blockers": v} for k, v in reasons.items()},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Create a new production.json record.")
    p_init.add_argument("record", type=Path)
    p_init.add_argument("--title", default="Untitled film")
    p_init.add_argument("--mode", choices=("full", "edit-only", "solo-locked"), default="full")

    p_next = sub.add_parser("next", help="Report earliest incomplete gate and next permitted work.")
    p_next.add_argument("record", type=Path)
    p_next.add_argument("--json", action="store_true")

    p_check = sub.add_parser("check", help="Check whether an action is permitted by current evidence.")
    p_check.add_argument("record", type=Path)
    p_check.add_argument("action", choices=("pitch", "screenplay", "visual-lock", "generate-video", "edit", "deliver"))
    p_check.add_argument("--json", action="store_true")

    args = ap.parse_args()
    try:
        if args.cmd == "init":
            if args.record.exists():
                ap.error(f"{args.record} already exists. Inspect it instead of overwriting.")
            args.record.parent.mkdir(parents=True, exist_ok=True)
            args.record.write_text(json.dumps(starter(args.title, args.mode), indent=2, ensure_ascii=False) + "\n", encoding="utf8")
            print(f"Created {args.record} (mode={args.mode})")
            return 0

        data = json.loads(args.record.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("production.json must contain a JSON object.")
        report = evaluate(data, args.record.resolve().parent)

        if args.cmd == "next":
            if args.json:
                print(json.dumps(report, indent=2, ensure_ascii=False))
            else:
                print(f"CURRENT GATE: {report['current_gate']}")
                print(f"NEXT ACTION: {report['guidance']}")
                for b in report["blockers"]:
                    print(f"  - {b}")
            return 0

        act = report["actions"][args.action]
        if args.json:
            print(json.dumps({"action": args.action, **act}, indent=2, ensure_ascii=False))
        elif act["allowed"]:
            print(f"ALLOWED: {args.action}")
        else:
            print(f"BLOCKED: {args.action}")
            for b in act["blockers"]:
                print(f"  - {b}")
            print(f"Current gate: {report['current_gate']} — {report['guidance']}")
        return 0 if act["allowed"] else 2
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
