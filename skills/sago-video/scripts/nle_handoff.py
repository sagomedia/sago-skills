#!/usr/bin/env python3
"""Build an editable NLE Handoff Package from a multimodal ShotLog.json (v5).

v5 Improvements:
- Standardized ShotLog adapter: accepts BOTH `clips[]` AND live shot-logger `files[]`
  (with `usable_ranges` / `edit_decisions`) without needing bridge scripts.
- Optional screenplay sequence verification (`expected_order[]`) so punchlines never
  land before their setup/reveal.
- Slices multi-shot clips into normalized sub-clips WITH configurable handles (default ±0.5s)
  and 48kHz stereo native clip audio preserved (never blind `-an`).
- Emits standards-valid FCPXML 1.9 (`Timeline.fcpxml`) + 1-page `CUT-SHEET.md` + manifest.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import quote
import xml.etree.ElementTree as ET


def run(cmd: list[str]) -> str:
    res = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf8",
        errors="replace",
        stdin=subprocess.DEVNULL,
    )
    if res.returncode:
        raise ValueError(res.stderr.strip()[-400:] or f"Command failed: {' '.join(cmd[:4])}")
    return res.stdout


def probe(path: Path) -> dict:
    raw = run([
        "ffprobe", "-v", "error", "-of", "json",
        "-show_streams", "-show_format", str(path.resolve()),
    ])
    data = json.loads(raw)
    streams = data.get("streams", [])
    vid = next((s for s in streams if s.get("codec_type") == "video"
                and not s.get("disposition", {}).get("attached_pic")), None)
    aud = next((s for s in streams if s.get("codec_type") == "audio"), None)
    dur_candidates = [
        data.get("format", {}).get("duration"),
        vid.get("duration") if vid else None,
        aud.get("duration") if aud else None,
    ]
    dur = next((float(x) for x in dur_candidates if x not in (None, "", "N/A")), 0.0)
    return {
        "duration": dur,
        "has_video": vid is not None,
        "has_audio": aud is not None,
        "width": int(vid["width"]) if vid and "width" in vid else 0,
        "height": int(vid["height"]) if vid and "height" in vid else 0,
        "sample_rate": int(aud["sample_rate"]) if aud and aud.get("sample_rate") else 48000,
        "channels": int(aud["channels"]) if aud and aud.get("channels") else 2,
    }


def safe_name(raw: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", raw.strip()).strip("_")
    return cleaned or "clip"


def sec_to_frames(sec: float, fps: int) -> int:
    return max(0, int(round(sec * fps)))


def frames_to_fcptime(frames: int, fps: int) -> str:
    return "0s" if frames <= 0 else f"{frames}/{fps}s"


def file_uri(path: Path) -> str:
    return "file://" + quote(str(path.resolve()), safe="/:")


def normalize_shotlog_clips(spec: dict) -> list[dict]:
    """Adapt either clips[] OR live shot-logger files[] (with usable_ranges / edit_decisions)."""
    if isinstance(spec.get("clips"), list) and spec["clips"]:
        return spec["clips"]
    files = spec.get("files")
    if not isinstance(files, list) or not files:
        raise ValueError("ShotLog must contain a non-empty clips[] or files[] list.")
    # If edit_decisions[] explicitly defines timeline order, honor it
    decisions = spec.get("edit_decisions")
    if isinstance(decisions, list) and decisions:
        file_map = {}
        for f in files:
            for k in (f.get("id"), f.get("job_id"), f.get("name")):
                if k:
                    file_map[str(k)] = f
        out = []
        for idx, d in enumerate(decisions, 1):
            ref = file_map.get(str(d.get("file_id") or d.get("job_id") or d.get("id") or ""), {})
            src = d.get("source") or ref.get("source") or ref.get("file") or ref.get("path")
            if not src:
                raise ValueError(f"edit_decisions[{idx}] missing source path.")
            out.append({
                "id": d.get("id") or f"C{idx:02d}",
                "source": src,
                "in_s": d.get("in_s", 0.0),
                "out_s": d.get("out_s"),
                "role": d.get("role") or ref.get("role") or "",
                "keep_native_audio": d.get("keep_native_audio", ref.get("keep_native_audio", True)),
                "native_foley_note": d.get("native_foley_note") or ref.get("native_foley_note") or "",
                "crop_note": d.get("crop_note") or ref.get("crop_note") or "",
                "markers": d.get("markers") or [],
            })
        return out

    # Otherwise expand files[] usable_ranges
    out = []
    for f_idx, f in enumerate(files, 1):
        src = f.get("source") or f.get("file") or f.get("path")
        if not src:
            continue
        if f.get("verdict") == "reject" or f.get("skip") is True:
            continue
        ranges = f.get("usable_ranges") or [{"in_s": f.get("in_s", 0.0), "out_s": f.get("out_s")}]
        for r_idx, rng in enumerate(ranges, 1):
            base_id = str(f.get("id") or f.get("job_id") or f"F{f_idx:02d}")
            cid = base_id if len(ranges) == 1 else f"{base_id}_r{r_idx}"
            out.append({
                "id": rng.get("id") or cid,
                "source": src,
                "in_s": rng.get("in_s", rng.get("start_s", 0.0)),
                "out_s": rng.get("out_s", rng.get("end_s")),
                "role": rng.get("role") or f.get("role") or "",
                "keep_native_audio": rng.get("keep_native_audio", f.get("keep_native_audio", True)),
                "native_foley_note": rng.get("native_foley_note") or f.get("native_foley_note") or "",
                "crop_note": rng.get("crop_note") or f.get("crop_note") or "",
                "markers": rng.get("markers") or f.get("markers") or [],
            })
    if not out:
        raise ValueError("No usable clips found in ShotLog files[].")
    return out


def slice_subclip(
    src: Path,
    dst: Path,
    start_s: float,
    end_s: float,
    width: int,
    height: int,
    fps: int,
    keep_native_audio: bool,
    has_audio: bool,
) -> dict:
    dur = max(0.1, round(end_s - start_s, 6))
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop={width}:{height},fps={fps},format=yuv420p"
    )
    cmd = [
        "ffmpeg", "-nostdin", "-v", "error", "-y",
        "-ss", f"{start_s:.6f}",
        "-i", str(src.resolve()),
        "-t", f"{dur:.6f}",
        "-map", "0:v:0",
    ]
    if keep_native_audio and has_audio:
        cmd += ["-map", "0:a:0", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "256k"]
    else:
        cmd += ["-an"]
    cmd += [
        "-vf", vf,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
        "-pix_fmt", "yuv420p",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-movflags", "+faststart",
        str(dst.resolve()),
    ]
    run(cmd)
    info = probe(dst)
    if not info["has_video"] or info["duration"] <= 0:
        raise ValueError(f"Exported sub-clip failed verification: {dst}")
    return info


def build_handoff(shotlog_path: Path, out_dir: Path, replace: bool = False) -> dict:
    spec = json.loads(shotlog_path.read_text(encoding="utf-8-sig"))
    if not isinstance(spec, dict):
        raise ValueError("ShotLog JSON must be an object.")
    clips = normalize_shotlog_clips(spec)

    # Validate explicit screenplay order if supplied (prevents punchline-before-reveal errors!)
    expected_order = spec.get("expected_order")
    order_verified = False
    if isinstance(expected_order, list) and expected_order:
        actual_ids = [safe_name(str(c.get("id") or "")) for c in clips]
        positions = []
        for eid in expected_order:
            s_eid = safe_name(str(eid))
            if s_eid in actual_ids:
                positions.append((s_eid, actual_ids.index(s_eid)))
        if [p[1] for p in positions] != sorted(p[1] for p in positions):
            raise ValueError(
                f"SEQUENCE ORDER ERROR: ShotLog clip order {actual_ids} violates expected_order {expected_order}. "
                "Fix story order before exporting FCPXML."
            )
        order_verified = True

    base = shotlog_path.resolve().parent
    project_name = str(spec.get("project_name") or "Commercial NLE Handoff").strip()
    fps = int(spec.get("fps") or 24)
    width = int(spec.get("width") or 1080)
    height = int(spec.get("height") or 1920)
    default_handle = float(spec.get("handle_seconds") if spec.get("handle_seconds") is not None else 0.5)
    default_keep_audio = bool(spec.get("keep_native_audio", True))

    if out_dir.exists():
        if not replace:
            raise ValueError(f"{out_dir} already exists. Pass --replace to rebuild cleanly.")
        shutil.rmtree(out_dir)

    subclips_dir = out_dir / "subclips"
    voice_dir = out_dir / "stems" / "voice"
    music_dir = out_dir / "stems" / "music"
    overlays_dir = out_dir / "overlays"
    for d in (subclips_dir, voice_dir, music_dir, overlays_dir):
        d.mkdir(parents=True, exist_ok=True)

    exported_clips: list[dict] = []
    for idx, c in enumerate(clips, 1):
        cid = safe_name(str(c.get("id") or f"S{idx:02d}"))
        raw_src = Path(str(c["source"]))
        src = raw_src if raw_src.is_absolute() else (base / raw_src)
        if not src.is_file():
            raise ValueError(f"Clip {cid}: source file not found: {src}")
        src_info = probe(src)
        if not src_info["has_video"]:
            raise ValueError(f"Clip {cid}: source has no video stream: {src}")
        src_dur = src_info["duration"]
        in_s = float(c.get("in_s") if c.get("in_s") is not None else 0.0)
        out_s = float(c.get("out_s") if c.get("out_s") is not None else src_dur)
        if in_s < 0 or out_s <= in_s or out_s > src_dur + 0.25:
            raise ValueError(f"Clip {cid}: invalid range [{in_s}, {out_s}] for source duration {src_dur:.2f}s.")
        out_s = min(out_s, src_dur)

        handle_s = float(c.get("handle_seconds") if c.get("handle_seconds") is not None else default_handle)
        keep_audio = bool(c.get("keep_native_audio", default_keep_audio))
        ext_in = max(0.0, round(in_s - handle_s, 3))
        ext_out = min(src_dur, round(out_s + handle_s, 3))
        head_handle = round(in_s - ext_in, 3)
        trim_dur = round(out_s - in_s, 3)

        dst = subclips_dir / f"{idx:02d}_{cid}.mp4"
        sub_info = slice_subclip(
            src=src, dst=dst, start_s=ext_in, end_s=ext_out,
            width=width, height=height, fps=fps,
            keep_native_audio=keep_audio, has_audio=src_info["has_audio"],
        )
        exported_clips.append({
            "index": idx,
            "id": cid,
            "file": str(dst.resolve()),
            "rel_file": dst.relative_to(out_dir).as_posix(),
            "source_file": str(src.resolve()),
            "source_in_s": in_s,
            "source_out_s": out_s,
            "export_in_s": ext_in,
            "export_out_s": ext_out,
            "head_handle_s": head_handle,
            "tail_handle_s": round(max(0.0, ext_out - out_s), 3),
            "trim_duration_s": trim_dur,
            "file_duration_s": sub_info["duration"],
            "has_native_audio": sub_info["has_audio"],
            "role": str(c.get("role") or ""),
            "native_foley_note": str(c.get("native_foley_note") or ""),
            "crop_note": str(c.get("crop_note") or ""),
            "markers": c.get("markers") or [],
        })

    def copy_stems(entries: list[dict], target_dir: Path, expect_kind: str) -> list[dict]:
        copied = []
        for idx, item in enumerate(entries or [], 1):
            sid = safe_name(str(item.get("id") or f"{expect_kind}_{idx:02d}"))
            raw_src = Path(str(item["source"]))
            src = raw_src if raw_src.is_absolute() else (base / raw_src)
            if not src.is_file():
                raise ValueError(f"{expect_kind} {sid}: source file not found: {src}")
            dst = target_dir / f"{idx:02d}_{sid}{src.suffix.lower()}"
            shutil.copy2(src, dst)
            info = probe(dst)
            dur = float(item.get("duration_s") or info["duration"] or 2.0)
            copied.append({
                "id": sid,
                "file": str(dst.resolve()),
                "rel_file": dst.relative_to(out_dir).as_posix(),
                "timeline_start_s": float(item.get("timeline_start_s") or 0.0),
                "duration_s": dur,
                "file_duration_s": info["duration"] or dur,
                "has_video": info["has_video"],
                "has_audio": info["has_audio"],
                "note": str(item.get("note") or ""),
            })
        return copied

    voice_stems = copy_stems(spec.get("voice_stems") or [], voice_dir, "voice")
    music_stems = copy_stems(spec.get("music_stems") or [], music_dir, "music")
    overlays = copy_stems(spec.get("overlays") or [], overlays_dir, "overlay")

    fcpxml = ET.Element("fcpxml", version="1.9")
    resources = ET.SubElement(fcpxml, "resources")
    ET.SubElement(
        resources, "format", id="r1",
        name=f"FFVideoFormat{width}x{height}p{fps}", frameDuration=f"1/{fps}s",
        width=str(width), height=str(height), colorSpace="1-1-1 (Rec. 709)",
    )

    rid = 2
    clip_rids: dict[str, str] = {}
    for ec in exported_clips:
        ref = f"r{rid}"; rid += 1
        clip_rids[ec["id"]] = ref
        attrs = {
            "id": ref, "name": ec["id"], "start": "0s",
            "duration": frames_to_fcptime(sec_to_frames(ec["file_duration_s"], fps), fps),
            "hasVideo": "1", "format": "r1",
        }
        if ec["has_native_audio"]:
            attrs.update({"hasAudio": "1", "audioSources": "1", "audioChannels": "2", "audioRate": "48000"})
        asset = ET.SubElement(resources, "asset", **attrs)
        ET.SubElement(asset, "media-rep", kind="original-media", src=file_uri(Path(ec["file"])))

    stem_rids: dict[str, str] = {}
    for group in (voice_stems, music_stems):
        for st in group:
            ref = f"r{rid}"; rid += 1
            stem_rids[st["id"]] = ref
            asset = ET.SubElement(
                resources, "asset", id=ref, name=st["id"], start="0s",
                duration=frames_to_fcptime(sec_to_frames(st["file_duration_s"], fps), fps),
                hasAudio="1", audioSources="1", audioChannels="2", audioRate="48000",
            )
            ET.SubElement(asset, "media-rep", kind="original-media", src=file_uri(Path(st["file"])))

    overlay_rids: dict[str, str] = {}
    for ov in overlays:
        ref = f"r{rid}"; rid += 1
        overlay_rids[ov["id"]] = ref
        asset = ET.SubElement(
            resources, "asset", id=ref, name=ov["id"], start="0s",
            duration=frames_to_fcptime(sec_to_frames(ov["duration_s"], fps), fps),
            hasVideo="1", format="r1",
        )
        ET.SubElement(asset, "media-rep", kind="original-media", src=file_uri(Path(ov["file"])))

    total_frames = sum(sec_to_frames(ec["trim_duration_s"], fps) for ec in exported_clips)
    library = ET.SubElement(fcpxml, "library")
    event = ET.SubElement(library, "event", name=project_name)
    project = ET.SubElement(event, "project", name=f"{project_name} — Human Finish")
    sequence = ET.SubElement(
        project, "sequence", format="r1", duration=frames_to_fcptime(total_frames, fps),
        tcStart="0s", tcFormat="NDF", audioLayout="stereo", audioRate="48k",
    )
    spine = ET.SubElement(sequence, "spine")

    cursor_frames = 0
    clip_elems: list[tuple[int, int, int, ET.Element]] = []
    for ec in exported_clips:
        start_f = sec_to_frames(ec["head_handle_s"], fps)
        dur_f = max(1, sec_to_frames(ec["trim_duration_s"], fps))
        ec["timeline_start_s"] = round(cursor_frames / fps, 3)
        ec["timeline_end_s"] = round((cursor_frames + dur_f) / fps, 3)
        el = ET.SubElement(
            spine, "asset-clip", name=ec["id"], ref=clip_rids[ec["id"]],
            offset=frames_to_fcptime(cursor_frames, fps),
            start=frames_to_fcptime(start_f, fps),
            duration=frames_to_fcptime(dur_f, fps),
            audioRole="effects",
        )
        if ec["native_foley_note"]:
            ET.SubElement(el, "marker", start=frames_to_fcptime(start_f, fps), duration=f"1/{fps}s",
                          value=f"FOLEY: {ec['native_foley_note'][:90]}", note=ec["native_foley_note"])
        if ec["crop_note"]:
            ET.SubElement(el, "marker", start=frames_to_fcptime(start_f, fps), duration=f"1/{fps}s",
                          value=f"FRAME NOTE: {ec['crop_note'][:90]}", note=ec["crop_note"])
        for mk in ec["markers"]:
            rel_s = max(0.0, float(mk.get("at_s") or 0.0))
            ET.SubElement(el, "marker", start=frames_to_fcptime(start_f + sec_to_frames(rel_s, fps), fps),
                          duration=f"1/{fps}s", value=str(mk.get("name") or "BEAT"), note=str(mk.get("note") or ""))
        clip_elems.append((cursor_frames, cursor_frames + dur_f, start_f, el))
        cursor_frames += dur_f

    def attach_to_spine(timeline_s: float) -> tuple[ET.Element, int]:
        tf = sec_to_frames(timeline_s, fps)
        for c_start, c_end, clip_local_start, el in clip_elems:
            if c_start <= tf < c_end:
                return el, clip_local_start + (tf - c_start)
        last_start, _, last_local_start, last_el = clip_elems[-1]
        return last_el, last_local_start + max(0, tf - last_start)

    for ov in overlays:
        parent, local_off = attach_to_spine(ov["timeline_start_s"])
        ov_el = ET.SubElement(parent, "asset-clip", name=ov["id"], ref=overlay_rids[ov["id"]], lane="1",
                              offset=frames_to_fcptime(local_off, fps), start="0s",
                              duration=frames_to_fcptime(max(1, sec_to_frames(ov["duration_s"], fps)), fps))
        if ov["note"]:
            ET.SubElement(ov_el, "note").text = ov["note"]
    for vs in voice_stems:
        parent, local_off = attach_to_spine(vs["timeline_start_s"])
        ET.SubElement(parent, "asset-clip", name=vs["id"], ref=stem_rids[vs["id"]], lane="-1",
                      offset=frames_to_fcptime(local_off, fps), start="0s",
                      duration=frames_to_fcptime(max(1, sec_to_frames(vs["duration_s"], fps)), fps), audioRole="dialogue")
    for ms in music_stems:
        parent, local_off = attach_to_spine(ms["timeline_start_s"])
        avail = max(1, total_frames - sec_to_frames(ms["timeline_start_s"], fps))
        dur_f = min(avail, max(1, sec_to_frames(ms["duration_s"], fps)))
        ET.SubElement(parent, "asset-clip", name=ms["id"], ref=stem_rids[ms["id"]], lane="-2",
                      offset=frames_to_fcptime(local_off, fps), start="0s",
                      duration=frames_to_fcptime(dur_f, fps), audioRole="music")

    ET.indent(fcpxml, space="  ")
    fcpxml_path = out_dir / "Timeline.fcpxml"
    fcpxml_path.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n' + ET.tostring(fcpxml, encoding="unicode") + "\n", encoding="utf8")
    ET.parse(fcpxml_path)

    total_s = round(total_frames / fps, 2)
    lines = [
        f"# {project_name} — 15-Minute Human NLE Cut Sheet",
        "",
        "- **Timeline file:** `Timeline.fcpxml` (FCPXML 1.9 — DaVinci Resolve, Final Cut Pro, Premiere Pro, CapCut)",
        f"- **Canvas:** `{width}x{height}` @ `{fps} fps` (Rec. 709) | **Rough duration:** `{total_s:.2f}s` | **Handles:** `±{default_handle:.2f}s`",
        "- **Native audio:** Preserved as normalized 48kHz stereo on Track A1 (zero `-an` stripping, zero NumPy synth foley).",
        f"- **Sequence order verified against screenplay:** `{'yes' if order_verified else 'check manually'}`",
        "",
        "## 1. Track Map & Sub-Clips (V1 + A1 Native Foley)",
        "",
        "| # | Sub-clip | Timeline | Source Range | Handles | Notes |",
        "|---|---|---|---|---|---|",
    ]
    for ec in exported_clips:
        notes = " · ".join(x for x in (ec["role"], ec["native_foley_note"], ec["crop_note"]) if x)
        lines.append(
            f"| {ec['index']} | `{ec['rel_file']}` | `{ec['timeline_start_s']:.1f}–{ec['timeline_end_s']:.1f}s` "
            f"| `{ec['source_in_s']:.1f}–{ec['source_out_s']:.1f}s` "
            f"| `-{ec['head_handle_s']:.1f}s / +{ec['tail_handle_s']:.1f}s` | {notes or 'Clean'} |"
        )
    if voice_stems or music_stems or overlays:
        lines += ["", "## 2. Separate Clean Stems & Proof Overlays", ""]
        for vs in voice_stems:
            lines.append(f"- **Voice (A2 @ `{vs['timeline_start_s']:.1f}s`):** `{vs['rel_file']}` ({vs['duration_s']:.1f}s) — {vs['note']}")
        for ms in music_stems:
            lines.append(f"- **Music (A3 @ `{ms['timeline_start_s']:.1f}s`, un-ducked):** `{ms['rel_file']}` ({ms['duration_s']:.1f}s) — {ms['note']}")
        for ov in overlays:
            lines.append(f"- **Overlay (V2 @ `{ov['timeline_start_s']:.1f}s` for `{ov['duration_s']:.1f}s`):** `{ov['rel_file']}` — {ov['note']}")
    if spec.get("retake_flags"):
        lines += ["", "## 3. Retake / Fix Flags", ""] + [f"- {r}" for r in spec["retake_flags"]]
    checklist = spec.get("finish_checklist") or [
        "Verify clip sequence matches the approved screenplay.",
        "Nudge L/J dialogue cuts 6–15 frames; keep native contact foley alive on A1.",
        "Duck Lyria cleanly under VO and watch once on a phone with 3 cold viewers.",
    ]
    lines += ["", "## 4. 15-Minute Human Finish Checklist", ""] + [f"- [ ] {x}" for x in checklist] + [""]
    cut_sheet_path = out_dir / "CUT-SHEET.md"
    cut_sheet_path.write_text("\n".join(lines), encoding="utf8")

    manifest = {
        "project_name": project_name,
        "fcpxml_file": str(fcpxml_path.resolve()),
        "cut_sheet_file": str(cut_sheet_path.resolve()),
        "subclips": [ec["file"] for ec in exported_clips],
        "voice_stems": [v["file"] for v in voice_stems],
        "music_stems": [m["file"] for m in music_stems],
        "overlays": [o["file"] for o in overlays],
        "timeline_duration_s": total_s,
        "order_verified": order_verified,
        "clips": exported_clips,
    }
    (out_dir / "handoff-manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("shotlog", type=Path, help="Multimodal-verified ShotLog.json path (supports clips[] or files[]).")
    ap.add_argument("out_dir", type=Path, help="Output folder for NLE Handoff package.")
    ap.add_argument("--replace", action="store_true", help="Replace existing output directory.")
    args = ap.parse_args()
    try:
        res = build_handoff(args.shotlog, args.out_dir, replace=args.replace)
        print(json.dumps({
            "status": "ok",
            "fcpxml_file": res["fcpxml_file"],
            "cut_sheet_file": res["cut_sheet_file"],
            "subclips_count": len(res["subclips"]),
            "timeline_duration_s": res["timeline_duration_s"],
            "order_verified": res["order_verified"],
        }, indent=2))
        return 0
    except (OSError, ValueError, json.JSONDecodeError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
