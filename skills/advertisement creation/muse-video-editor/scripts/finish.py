#!/usr/bin/env python3
"""Join normalized silent picture parts to a continuous mix, or verify an H.264/AAC master."""
from __future__ import annotations

import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import shutil
import tempfile

from inspect_media import inspect, run


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def number(value, field):
    require(type(value) is int and value > 0, f'Expected a positive integer for {field}.')
    return value


def source(root, name):
    require(isinstance(name, str) and name and not Path(name).is_absolute(), 'Use relative file names.')
    p = (root / name).resolve(strict=True)
    require(p.is_relative_to(root) and p.is_file() and not any(c in str(p) for c in '\r\n'),
            'Choose files within the plan directory. Avoid newlines in paths.')
    return p


def streams(p):
    return json.loads(run(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(p)])[0])['streams']


def video(p, fps, frames, master=False):
    items = streams(p)
    vids = [v for v in items if v['codec_type'] == 'video']
    sound = [a for a in items if a['codec_type'] == 'audio']
    require(len(vids) == 1 and len(sound) == int(master) and (master or len(items) == 1),
            f'{p.name} needs one picture track and {"one audio track" if master else "nothing else"}.')
    v = vids[0]
    require(v['codec_name'] == 'h264' and v.get('pix_fmt') == 'yuv420p' and
            v.get('sample_aspect_ratio', '1:1') == '1:1' and v.get('field_order', 'progressive') == 'progressive',
            f'{p.name} must be progressive H.264, square pixels, yuv420p.')
    require(not any(int(x.get('rotation', 0)) for x in v.get('side_data_list', [])),
            f'Bake the rotation of {p.name} into the picture first.')
    require(Fraction(v['avg_frame_rate']) == fps, f'Unexpected frame rate in {p.name}.')
    scale = Fraction(v['time_base'])
    require(scale <= Fraction(1, fps), f'Coarse time base in {p.name}.')
    raw = run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'packet=pts',
               '-of', 'json', str(p)])[0]
    pts = sorted(int(k['pts']) for k in json.loads(raw)['packets'])
    require(len(pts) == frames, f'{p.name} has {len(pts)} frames, expected {frames}.')
    for i, tick in enumerate(pts):
        require(abs(tick * scale - Fraction(i, fps)) <= scale / 2, f'Off-grid frame {i} in {p.name}.')
    length = Fraction(frames, fps)
    require(abs(Fraction(v['duration']) - length) < Fraction(1, 1000), f'Picture length mismatch in {p.name}.')
    if master:
        a = sound[0]
        require(a.get('codec_name') == 'aac' and a['sample_rate'] == '48000' and a['channels'] in (1, 2),
                'Expected mono or stereo AAC at 48 kHz.')
        require(abs(Fraction(a['start_time'])) <= Fraction(1, 1000) and
                abs(Fraction(a['duration']) - length) <= Fraction(1, 1000), 'Audio start or length mismatch.')
        packets = json.loads(run(['ffprobe', '-v', 'error', '-select_streams', 'a:0',
                                  '-show_entries', 'packet=pts,duration', '-of', 'json', str(p)])[0])['packets']
        require(packets and all(int(a['pts']) + int(a['duration']) == int(b['pts'])
                                for a, b in zip(packets, packets[1:])), 'Gap or overlap in audio timestamps.')
        row = inspect(p, verify=True, levels=True, checksum=True)
        row.update(checked_frames=frames, colour=v.get('color_space', 'unspecified'),
                   language=sound[0].get('tags', {}).get('language', 'und'))
        return row
    return tuple(v.get(k) for k in ('width', 'height', 'profile', 'level', 'time_base', 'pix_fmt',
                                   'color_space', 'color_range', 'color_primaries', 'color_transfer'))


def assemble(plan, output):
    require(not output.exists() and output.suffix.lower() == '.mp4', 'Choose a new output MP4.')
    root = plan.resolve().parent
    data = json.loads(plan.read_text(encoding='utf-8-sig'))
    require(isinstance(data, dict), 'Expected a plan object.')
    fps = number(data['fps'], 'fps')
    require(fps <= 240, 'Use a supported delivery frame rate.')
    language = data.get('language', 'und')
    require(isinstance(language, str) and re.fullmatch('[a-z]{3}', language),
            'Use a three-letter language code such as tam.')
    require(isinstance(data['parts'], list) and data['parts'], 'List the parts in edit order.')
    lines, reference, total = ['ffconcat version 1.0'], None, 0
    for clip in data['parts']:
        p = source(root, clip['file'])
        count = number(clip['frames'], 'frames')
        spec = video(p, fps, count)
        require(reference in (None, spec), f'{p.name} needs the same encoding settings as part one.')
        reference = spec
        # Explicit durations prevent accumulated container rounding at each cut.
        escaped = p.as_posix().replace("'", "'\\''")
        length = round((total + count) * 1000000 / fps) - round(total * 1000000 / fps)
        lines.extend([f"file '{escaped}'", f'duration {length / 1000000:.6f}'])
        total += count
    mix = source(root, data['mix'])
    tracks = streams(mix)
    require(len(tracks) == 1 and tracks[0]['codec_name'].startswith('pcm_') and
            tracks[0].get('sample_rate') == '48000' and tracks[0]['channels'] in (1, 2),
            'Use one mono or stereo PCM mix at 48 kHz.')
    a = tracks[0]
    require(abs(int(a['duration_ts']) * Fraction(a['time_base']) - Fraction(total, fps)) <= Fraction(1, 48000),
            'Mix length must match picture within one sample. Fix the timeline first.')
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        listing = Path(temp) / 'parts.ffconcat'
        listing.write_text('\n'.join(lines) + '\n', encoding='utf8')
        draft = Path(temp) / 'checked.mp4'
        run(['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-f', 'concat', '-safe', '0',
             '-protocol_whitelist', 'file', '-i', str(listing.resolve()), '-i', str(mix),
             '-map', '0:v:0', '-map', '1:a:0', '-map_metadata', '-1', '-map_chapters', '-1',
             '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000',
             '-metadata:s:a:0', 'language=' + language, '-movie_timescale', str(fps * 1000),
             '-video_track_timescale', str(fps * 1000), '-movflags', '+faststart', str(draft)])
        result = video(draft, fps, total, master=True)
        with draft.open('rb') as src, output.open('xb') as dest:
            shutil.copyfileobj(src, dest)
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='task', required=True)
    check = sub.add_parser('check')
    check.add_argument('movie', type=Path)
    check.add_argument('--fps', required=True, type=int)
    check.add_argument('--frames', required=True, type=int)
    build = sub.add_parser('assemble')
    build.add_argument('plan', type=Path)
    build.add_argument('output', type=Path)
    args = cli.parse_args()
    try:
        result = (video(args.movie.resolve(), number(args.fps, 'fps'), number(args.frames, 'frames'), master=True)
                  if args.task == 'check' else assemble(args.plan, args.output))
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (OSError, ValueError, TypeError, KeyError, ArithmeticError) as exc:
        cli.error(str(exc))
