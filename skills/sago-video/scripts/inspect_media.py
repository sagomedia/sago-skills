#!/usr/bin/env python3
"""Inspect media, verify returns against Expected.csv, flag silent 360p/duplicate Flow IDs, and build QA/join sheets (v5)."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

EXTENSIONS = set((
    '.aac .ac3 .aif .aiff .alac .avi .bwf .caf .flac .m2ts .m4a .m4v .mka .mkv .mov .mp3 '
    '.mp4 .mpeg .mpg .mxf .oga .ogg .opus .ts .wav .webm .wma .wmv .3gp'
).split())
FIELDS = ['file', 'seconds', 'video', 'dimensions', 'fps', 'frames', 'audio', 'hz',
          'channels', 'lufs_i', 'dbtp', 'sha256', 'duplicate_of', 'gen_id', 'warnings', 'decode', 'error']
GEN_ID_RE = re.compile(r'[_-]([0-9a-f]{8})(?:_(?:360p|480p|720p|1080p|4k))?$', re.I)


def candidates(input_path: Path) -> list[Path]:
    if input_path.is_symlink():
        raise ValueError('Choose a file or directory directly, outside any symlink.')
    if input_path.is_file():
        return [input_path]
    if not input_path.is_dir():
        raise ValueError(f'Path not found: {input_path}')
    return sorted(p for p in input_path.rglob('*')
                  if not p.is_symlink() and p.is_file() and p.suffix.lower() in EXTENSIONS)


def run(command: list[str]) -> tuple[str, str]:
    res = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         encoding='utf8', errors='replace', stdin=subprocess.DEVNULL)
    if res.returncode:
        raise ValueError(res.stderr.strip()[-360:] or 'Media command failed.')
    return res.stdout, res.stderr


def protect_cell(cell) -> str:
    s = str(cell)
    if s.lstrip().startswith(('=', '+', '-', '@')) and not re.fullmatch(r'-?\d+([.]\d+)?', s):
        return "'" + s
    return s


def extract_gen_id(path: Path) -> str:
    m = GEN_ID_RE.search(path.stem)
    return m.group(1).lower() if m else ''


def inspect(path: Path, verify: bool = False, levels: bool = False, checksum: bool = False, min_dim: int = 720) -> dict:
    p = str(path.resolve())
    data = json.loads(run(['ffprobe', '-v', 'error', '-of', 'json', '-show_streams', '-show_format', p])[0])
    streams = data.get('streams', [])
    vid = next((v for v in streams if v['codec_type'] == 'video'
                and not v.get('disposition', {}).get('attached_pic')), {})
    aud = next((a for a in streams if a['codec_type'] == 'audio'), {})
    if not (aud or vid):
        raise ValueError('No playable audio or video stream.')
    durations = (data.get('format', {}).get('duration'), vid.get('duration'), aud.get('duration'))
    seconds = next((float(t) for t in durations if t not in (None, '', 'N/A')), None)
    if seconds is None or seconds <= 0:
        raise ValueError('Unknown or empty duration.')

    warns = []
    dims = ''
    if vid:
        w, h = int(vid['width']), int(vid['height'])
        dims = f'{w}x{h}'
        if min(w, h) < min_dim:
            warns.append(f'LOW_RES({dims}<{min_dim}p)')
    row = dict(
        seconds=round(seconds, 6),
        video=vid.get('codec_name', ''),
        dimensions=dims,
        fps=vid.get('avg_frame_rate', ''),
        frames=vid.get('nb_frames', ''),
        audio=aud.get('codec_name', ''),
        hz=aud.get('sample_rate', ''),
        channels=aud.get('channels', ''),
        gen_id=extract_gen_id(path),
        warnings='; '.join(warns),
        decode='pending' if verify else 'not run',
    )
    if checksum:
        digest = hashlib.sha256()
        with path.open('rb') as f:
            for buf in iter(lambda: f.read(1024 * 1024), b''):
                digest.update(buf)
        row['sha256'] = digest.hexdigest()
    if verify:
        run(['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-threads', '2',
             '-i', p, '-map', '0:V?', '-map', '0:a?', '-f', 'null', '-'])
        row['decode'] = 'ok'
    if levels and aud:
        _, log = run(['ffmpeg', '-nostdin', '-hide_banner', '-nostats', '-i', p,
                      '-map', '0:a:0', '-vn', '-af', 'ebur128=peak=true:framelog=verbose', '-f', 'null', '-'])
        summary = log.rsplit('Summary:', 1)[-1]
        for k, pat in [('lufs_i', r'\bI:\s+([-+\d.inf]+)\s+LUFS'),
                       ('dbtp', r'Peak:\s+([-+\d.inf]+)\s+dBFS')]:
            m = re.search(pat, summary)
            if not m:
                raise ValueError('Could not read loudness summary.')
            row[k] = m[1]
    return row


def make_qa_sheet(video_path: Path, out_png: Path, tile_w: int = 384, verify: bool = False, levels: bool = False) -> dict:
    """Extract 5 evenly spaced frames (5%, 25%, 50%, 75%, 95%) into one PNG strip for the HTML Freeze Test."""
    if out_png.suffix.lower() != '.png':
        raise ValueError('QA sheet output must end with .png.')
    info = inspect(video_path, verify=verify, levels=levels)
    if not info['video']:
        raise ValueError(f'{video_path} has no video stream.')
    dur = float(info['seconds'])
    stamps = [round(dur * frac, 3) for frac in (0.05, 0.25, 0.50, 0.75, 0.95)]
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        frames = []
        for idx, ts in enumerate(stamps, 1):
            frame_p = Path(tmp) / f'f{idx}.png'
            run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{ts:.3f}',
                 '-i', str(video_path.resolve()), '-frames:v', '1',
                 '-vf', f'scale={tile_w}:-2:flags=lanczos', str(frame_p)])
            if not frame_p.is_file():
                raise ValueError(f'Failed to extract QA frame at {ts:.3f}s.')
            frames.append(frame_p)
        cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-y']
        for fp in frames:
            cmd += ['-i', str(fp)]
        cmd += ['-filter_complex', f'hstack=inputs={len(frames)}', str(out_png.resolve())]
        run(cmd)
    out = {'qa_sheet': str(out_png.resolve()), 'timestamps_s': stamps, 'duration_s': dur,
           'dimensions': info['dimensions'], 'decode': info['decode'], 'warnings': info['warnings']}
    if levels:
        out['lufs_i'] = info.get('lufs_i', '')
        out['dbtp'] = info.get('dbtp', '')
    return out


def make_join_sheet(prev_clip: Path, next_clip: Path, out_png: Path, tile_w: int = 384) -> dict:
    if out_png.suffix.lower() != '.png':
        raise ValueError('Join sheet output must end with .png.')
    p_info = inspect(prev_clip)
    n_info = inspect(next_clip)
    if not p_info['video'] or not n_info['video']:
        raise ValueError('Both join clips must contain video streams.')
    p_dur, n_dur = float(p_info['seconds']), float(n_info['seconds'])
    pulls = [
        (prev_clip, max(0.0, round(p_dur - 0.35, 3))),
        (prev_clip, max(0.0, round(p_dur - 0.05, 3))),
        (next_clip, min(n_dur, 0.02)),
        (next_clip, min(n_dur, 0.35)),
    ]
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tiles = []
        for idx, (clip, ts) in enumerate(pulls, 1):
            fp = Path(tmp) / f'j{idx}.png'
            run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{ts:.3f}',
                 '-i', str(clip.resolve()), '-frames:v', '1',
                 '-vf', f'scale={tile_w}:{int(tile_w * 9 / 16)}:force_original_aspect_ratio=decrease,pad={tile_w}:{int(tile_w * 9 / 16)}:(ow-iw)/2:(oh-ih)/2:black',
                 str(fp)])
            tiles.append(fp)
        cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-y']
        for fp in tiles:
            cmd += ['-i', str(fp)]
        cmd += ['-filter_complex', 'hstack=inputs=4', str(out_png.resolve())]
        run(cmd)
    return {'join_sheet': str(out_png.resolve()), 'prev': str(prev_clip), 'next': str(next_clip)}


def match_returns(plan_csv: Path, folder: Path, verify: bool = True, levels: bool = False,
                  variant: str | None = None, min_dim: int = 720) -> int:
    if not folder.is_dir():
        raise ValueError('Return path for --match must be a directory.')
    plan = {}
    with plan_csv.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        req_cols = {'id', 'kind', 'target_seconds', 'required'}
        if not req_cols <= set(reader.fieldnames or []):
            raise ValueError('Expected.csv requires headers: id,kind,target_seconds,required.')
        for line_no, row in enumerate(reader, 2):
            if variant and (row.get('variant') or '').strip() not in ('', variant):
                continue
            name = (row.get('id') or '').strip()
            kind = (row.get('kind') or '').strip().lower()
            mandatory = (row.get('required') or '').strip().lower()
            seconds = float((row.get('target_seconds') or '').strip())
            if not name or '/' in name or '\\' in name or name.casefold() in plan:
                raise ValueError(f'Invalid or duplicate ID on line {line_no}.')
            if kind not in ('voice', 'video', 'audio', 'music') or mandatory not in ('yes', 'no'):
                raise ValueError(f'Invalid kind or required value on line {line_no}.')
            if not math.isfinite(seconds) or seconds <= 0:
                raise ValueError(f'Invalid target_seconds on line {line_no}.')
            native = (row.get('native_audio') or '').strip().lower() == 'yes'
            if (row.get('audio_expected') or '').strip().lower() == 'native_speech':
                native = True
            plan[name.casefold()] = (name, kind, seconds, mandatory == 'yes', native)
    if not plan:
        raise ValueError('Expected.csv contains no takes.')

    all_files = candidates(folder)
    gen_groups: dict[str, list[Path]] = {}
    groups: dict[str, list[Path]] = {}
    for fp in all_files:
        groups.setdefault(fp.stem.casefold(), []).append(fp)
        gid = extract_gen_id(fp)
        if gid:
            gen_groups.setdefault(gid, []).append(fp)

    writer = csv.writer(sys.stdout)
    writer.writerow(['id', 'kind', 'target_s', 'actual_s', 'delta_s', 'dimensions', 'lufs_i', 'warnings', 'status', 'file'])
    error = False
    for key, (name, kind, duration, required, native) in plan.items():
        hits = groups.pop(key, [])
        prefix = [protect_cell(name), kind, duration]
        if not hits:
            writer.writerow(prefix + ['', '', '', '', '', 'missing' if required else 'optional', ''])
            error |= required
            continue
        if len(hits) > 1:
            writer.writerow(prefix + ['', '', '', '', 'MULTIPLE_FILES', 'choose version',
                                      protect_cell(' | '.join(str(p.relative_to(folder)) for p in hits))])
            error = True
            continue
        fp = hits[0]
        rel = protect_cell(fp.relative_to(folder).as_posix())
        try:
            info = inspect(fp, verify=verify, levels=levels, min_dim=min_dim)
            if not info['video' if kind == 'video' else 'audio']:
                raise ValueError('Expected media stream missing.')
            if native and not info['audio']:
                raise ValueError('Native audio expected but video has no audio track.')
            warns = [w for w in [info.get('warnings', '')] if w]
            gid = info.get('gen_id', '')
            if gid and len(gen_groups.get(gid, [])) > 1:
                warns.append(f'DUPLICATE_GEN_ID({gid})')
            actual = info['seconds']
            delta = round(actual - duration, 3)
            status = 'on length' if abs(delta) < 0.1 else ('longer' if delta > 0 else 'shorter')
            writer.writerow(prefix + [actual, delta, info['dimensions'], info.get('lufs_i', ''), '; '.join(warns), status, rel])
        except (OSError, ValueError) as exc:
            writer.writerow(prefix + ['', '', '', '', '', 'inspect manually', rel])
            print(f'{name} • {exc}', file=sys.stderr)
            error = True

    for paths in groups.values():
        for fp in paths:
            gid = extract_gen_id(fp)
            warns = []
            try:
                info = inspect(fp, verify=False, min_dim=min_dim)
                if info.get('warnings'):
                    warns.append(info['warnings'])
                dims = info['dimensions']
            except ValueError:
                dims = ''
            if gid and len(gen_groups.get(gid, [])) > 1:
                warns.append(f'DUPLICATE_GEN_ID({gid})')
            writer.writerow([protect_cell(fp.stem), '', '', '', '', dims, '', '; '.join(warns), 'unmapped',
                             protect_cell(fp.relative_to(folder).as_posix())])
    return int(error)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('path', type=Path, help='Media file or directory.')
    ap.add_argument('--hash', action='store_true', help='Compute SHA-256 and flag duplicates.')
    ap.add_argument('--verify', action='store_true', help='Full FFmpeg decode check.')
    ap.add_argument('--levels', action='store_true', help='Measure integrated LUFS and true peak.')
    ap.add_argument('--min-dim', type=int, default=720, help='Flag videos whose shorter dimension is below this (default 720).')
    ap.add_argument('--csv', type=Path, help='Write inventory CSV to a new path.')
    ap.add_argument('--match', type=Path, help='Match returned folder against Expected.csv.')
    ap.add_argument('--variant', help='With --match, check only rows matching this variant ID.')
    ap.add_argument('--qa-sheet', type=Path, help='Extract 5-frame HTML Freeze Test PNG strip from a video file.')
    ap.add_argument('--join-next', type=Path, help='With --qa-sheet, extract a 4-frame join strip from path -> join-next.')
    args = ap.parse_args()

    try:
        if args.qa_sheet:
            if not args.path.is_file():
                raise ValueError('--qa-sheet requires a single video file as path.')
            res = (make_join_sheet(args.path, args.join_next, args.qa_sheet)
                   if args.join_next else make_qa_sheet(args.path, args.qa_sheet, verify=args.verify, levels=args.levels))
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0
        if args.match:
            return match_returns(args.match, args.path, verify=True, levels=args.levels, variant=args.variant, min_dim=args.min_dim)

        found = candidates(args.path)
        if not found:
            ap.error('No supported audiovisual files found.')
        base = args.path if args.path.is_dir() else args.path.parent
        if args.csv and (args.csv.exists() or args.csv.suffix.lower() != '.csv'):
            ap.error('Use a new .csv path for --csv.')
        gen_counts: dict[str, int] = {}
        for fp in found:
            gid = extract_gen_id(fp)
            if gid:
                gen_counts[gid] = gen_counts.get(gid, 0) + 1
        rows, seen, errors = [], {}, 0
        for fp in found:
            rel = fp.relative_to(base).as_posix()
            row = {'file': rel}
            try:
                row.update(inspect(fp, args.verify, args.levels, args.hash, min_dim=args.min_dim))
                gid = row.get('gen_id', '')
                if gid and gen_counts.get(gid, 0) > 1:
                    row['warnings'] = '; '.join(x for x in (row.get('warnings', ''), f'DUPLICATE_GEN_ID({gid})') if x)
                if args.hash:
                    k = row['sha256']
                    if k in seen:
                        row['duplicate_of'] = seen[k]
                    else:
                        seen[k] = rel
            except (OSError, ValueError) as exc:
                errors += 1
                row['error'] = str(exc).replace('\n', ' ')[:340]
            rows.append(row)
        out = args.csv.open('x', encoding='utf-8-sig', newline='') if args.csv else sys.stdout
        try:
            w = csv.DictWriter(out, FIELDS)
            w.writeheader()
            for r in rows:
                w.writerow({k: protect_cell(v) for k, v in r.items()})
        finally:
            if args.csv:
                out.close()
        low_res = sum('LOW_RES(' in r.get('warnings', '') for r in rows)
        dupes = sum('DUPLICATE_GEN_ID(' in r.get('warnings', '') for r in rows)
        print(f'{len(rows)} file(s), {errors} error(s), {low_res} low-res warning(s), {dupes} duplicate-gen warning(s).',
              file=sys.stderr)
        return int(errors > 0)
    except (OSError, ValueError) as exc:
        ap.error(str(exc))


if __name__ == '__main__':
    raise SystemExit(main())
