#!/usr/bin/env python3
"""Keep both hosts standalone. Default to checking. Package only the listed source files."""
from __future__ import annotations

import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
PORTABLE = ROOT / 'muse-video-editor'
PLUGIN = ROOT / 'bb-plugin-sago-video'
SKILL = PLUGIN / 'skills' / 'sago-video'
COMMON = [
    'references/direction.md', 'references/research.md', 'references/production.md', 'references/voice.md',
    'references/finishing.md', 'references/tools.md',
    'scripts/inspect_media.py', 'scripts/check_returns.py', 'scripts/packets.py', 'scripts/finish.py',
]
BUNDLES = {
    'SAGO-Video-Portable.zip': (PORTABLE, ['SKILL.md', 'agents/openai.yaml', *COMMON]),
    'SAGO-Video-bb.zip': (PLUGIN, [
        'README.md', 'app.tsx', 'server.ts', 'studio.ts', 'studio.css', 'package.json',
        'package-lock.json', 'tsconfig.json', 'test.mjs',
        *['skills/sago-video/' + suffix for suffix in ['SKILL.md', 'references/bb.md', 'scripts/crew.py', *COMMON]],
    ]),
}


def sync(write=False):
    for suffix in COMMON:
        a, b = PORTABLE / suffix, SKILL / suffix
        if a.is_symlink() or b.is_symlink():
            raise ValueError('Use real files in both packages.')
        if write:
            b.parent.mkdir(parents=True, exist_ok=True)
            b.write_bytes(a.read_bytes())
        if not b.is_file() or a.read_bytes() != b.read_bytes():
            raise ValueError(f'Host copies differ for {suffix}. Review and run bundle.py --sync.')
    print('Shared scripts and references match.')


def pack(output):
    output.mkdir(parents=True, exist_ok=True)
    for name, (folder, files) in BUNDLES.items():
        if (output / name).exists():
            raise ValueError(f'{name} exists. Choose a new release directory.')
        for file in files:
            source = folder / file
            if not source.is_file() or source.is_symlink() or not source.resolve().is_relative_to(folder):
                raise ValueError(f'Check {source}.')
            source.read_text(encoding='utf-8')
    for name, (folder, files) in BUNDLES.items():
        target = output / name
        with ZipFile(target, 'x', compression=ZIP_DEFLATED) as out:
            for file in sorted(files):
                entry = ZipInfo(folder.name + '/' + file)
                entry.external_attr = 0o100644 << 16
                out.writestr(entry, (folder / file).read_bytes(), compress_type=ZIP_DEFLATED)
        with ZipFile(target) as z:
            if z.testzip() or len(z.namelist()) != len(files):
                raise ValueError('Archive readback failed.')
        print(f'{target} • {len(files)} files')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sync', action='store_true', help='Refresh shared bb files from the portable version.')
    parser.add_argument('--out', type=Path, help='New output directory for both ZIP files.')
    args = parser.parse_args()
    try:
        sync(args.sync)
        if args.out:
            pack(args.out)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
