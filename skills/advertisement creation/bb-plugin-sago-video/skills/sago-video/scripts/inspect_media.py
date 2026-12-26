#!/usr/bin/env python3
"""Inventory local audiovisual files. No modification of the input media."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

EXTENSIONS = set((
    '.aac .ac3 .aif .aiff .alac .avi .bwf .caf .flac .m2ts .m4a .m4v .mka .mkv .mov .mp3 '
    '.mp4 .mpeg .mpg .mxf .oga .ogg .opus .ts .wav .webm .wma .wmv .3gp'
).split())
FIELDS = ['file', 'seconds', 'video', 'dimensions', 'fps', 'frames', 'audio', 'hz',
          'channels', 'lufs_i', 'dbtp', 'sha256', 'duplicate_of', 'decode', 'error']


def candidates(input_path: Path):
    if input_path.is_symlink():
        raise ValueError('Choose a file or directory directly, outside any symlink.')
    if input_path.is_file():
        return [input_path]
    if not input_path.is_dir():
        raise ValueError('The input path is missing.')
    return sorted(p for p in input_path.rglob('*')
                  if not p.is_symlink() and p.is_file() and p.suffix.lower() in EXTENSIONS)


def run(command):
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            encoding='utf8', errors='replace', stdin=subprocess.DEVNULL)
    if result.returncode:
        raise ValueError(result.stderr.strip()[-330:] or 'Media tool exited unsuccessfully.')
    return result.stdout, result.stderr


def inspect(path: Path, verify=False, levels=False, checksum=False):
    p = str(path.resolve())
    data = json.loads(run(['ffprobe', '-v', 'error', '-of', 'json', '-show_streams',
                           '-show_format', p])[0])
    streams = data.get('streams', [])
    vid = next((v for v in streams if v['codec_type'] == 'video'
                and not v.get('disposition', {}).get('attached_pic')), {})
    aud = next((a for a in streams if a['codec_type'] == 'audio'), {})
    if not (aud or vid):
        raise ValueError('No playable audio or video stream.')
    durations = (data.get('format', {}).get('duration'), vid.get('duration'), aud.get('duration'))
    seconds = next((float(t) for t in durations if t not in (None, '', 'N/A')), None)
    if seconds is None or seconds <= 0:
        raise ValueError('Unknown or empty duration. Inspect manually.')
    row = dict(seconds=round(seconds, 6), video=vid.get('codec_name', ''),
               dimensions=f"{vid['width']}x{vid['height']}" if vid else '',
               fps=vid.get('avg_frame_rate', ''), frames=vid.get('nb_frames', ''),
               audio=aud.get('codec_name', ''), hz=aud.get('sample_rate', ''),
               channels=aud.get('channels', ''), decode='pending' if verify else 'not run')
    if checksum:
        digest = hashlib.sha256()
        with path.open('rb') as f:
            for buf in iter(lambda: f.read(1024*1024), b''):
                digest.update(buf)
        row['sha256'] = digest.hexdigest()
    if verify:
        run(['ffmpeg','-nostdin','-v','error','-xerror','-threads','2','-i',p,'-map',
             '0:V?', '-map','0:a?', '-f','null','-'])
        row['decode'] = 'ok'
    if levels and aud:
        _, log = run(['ffmpeg','-nostdin','-hide_banner','-nostats','-i',p,'-map','0:a:0',
                      '-vn','-af','ebur128=peak=true:framelog=verbose','-f','null','-'])
        summary = log.rsplit('Summary:', 1)[-1]
        for k, label in [('lufs_i',r'\bI:\s+([-+\d.inf]+)\s+LUFS'),
                         ('dbtp',r'Peak:\s+([-+\d.inf]+)\s+dBFS')]:
            match = re.search(label, summary)
            if not match:
                raise ValueError('Could not read the loudness summary.')
            row[k] = match[1]
    return row


def protect_cell(cell):
    # Private reports can be opened in a spreadsheet. Escape formula-like names.
    s = str(cell)
    if s.lstrip().startswith(('=', '+', '-', '@')) and not re.fullmatch(r'-?\d+([.]\d+)?', s):
        return "'" + s
    return cell


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    parser.add_argument('--hash', action='store_true', help='Identify exact duplicates with SHA-256.')
    parser.add_argument('--verify', action='store_true', help='Decode all picture and audio streams.')
    parser.add_argument('--levels', action='store_true', help='Measure I and peak of first audio stream.')
    parser.add_argument('--csv', type=Path, help='New CSV path. Existing files are preserved.')
    args = parser.parse_args()
    try:
        found = candidates(args.path)
    except ValueError as e:
        parser.error(str(e))
    if not found:
        parser.error('No supported audiovisual files.')
    base = args.path if args.path.is_dir() else args.path.parent
    if args.csv and (args.csv.exists() or args.csv.suffix.lower() != '.csv'):
        parser.error('Use a new .csv path for the report.')
    rows, seen, errors = [], {}, 0
    for path in found:
        name = path.relative_to(base).as_posix()
        row = {'file': name}
        try:
            row.update(inspect(path, args.verify, args.levels, args.hash))
            if args.hash:
                key = row['sha256']
                if key in seen:
                    row['duplicate_of'] = seen[key]
                else:
                    seen[key] = name
        except (OSError, ValueError) as e:
            errors += 1
            row['error'] = str(e).replace('\n',' ')[:340]
        rows.append(row)
    output = args.csv.open('x', encoding='utf-8-sig', newline='') if args.csv else sys.stdout
    try:
        writer = csv.DictWriter(output, FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: protect_cell(v) for k,v in row.items()})
    finally:
        if args.csv:
            output.close()
    print(f'{len(rows)} file(s), {errors} error(s), {sum("duplicate_of" in r for r in rows)} duplicate(s).',
          file=sys.stderr)
    return int(errors > 0)


if __name__ == '__main__':
    raise SystemExit(main())
