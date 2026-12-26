"""Offline end-to-end checks. All fixtures are generated in a temporary directory."""
import csv
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'muse-video-editor'
TOOLS = SKILL / 'scripts'
MEDIA = bool(shutil.which('ffmpeg') and shutil.which('ffprobe'))


class Workflow(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(prefix='video test ')
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)
        self.plan = self.path / 'input.json'

    def cmd(self, *args, good=True):
        result = sp.run(args, cwd=self.path, capture_output=True, text=True, encoding='utf8',
                        env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
        if good:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result.stdout

    def packet(self, kind, data, good=True):
        self.plan.write_text(json.dumps(data, ensure_ascii=False), encoding='utf8')
        out = self.path / (kind + '.zip')
        self.cmd(sys.executable, TOOLS / 'packets.py', kind, self.plan, out, good=good)
        return out

    def test_bundles_and_links(self):
        self.cmd(sys.executable, ROOT / 'bundle.py', '--out', self.path)
        for archive in ('SAGO-Video-Portable.zip','SAGO-Video-bb.zip'):
            with ZipFile(self.path / archive) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(sum(f.endswith('/SKILL.md') for f in z.namelist()), 1)
                self.assertFalse(any(re.search(r'node_modules|__pycache__|\.(?:wav|mp4|zip)$', p) for p in z.namelist()))
        for skill in [SKILL, ROOT / 'bb-plugin-sago-video' / 'skills' / 'sago-video']:
            for md in skill.rglob('*.md'):
                for link in re.findall(r'\]\(([^)]+)\)', md.read_text(encoding='utf8')):
                    if '://' not in link:
                        self.assertTrue((md.parent / link.split('#')[0]).is_file(), link)
        for p in SKILL.rglob('*'):
            if p.is_file() and p.suffix in ('.md','.py','.yaml'):
                self.assertIsNone(re.search(r'(?im)\bbb (?:provider|plugin|thread|skill|sago-video)|BB_THREAD_STORAGE|@get-bb', p.read_text(encoding='utf8')))

    def test_voice_order_exact_text_and_rejections(self):
        turns = [dict(role=r, style=s, text=t) for r,s,t in [
            ('A','Calm','தயாரா?'),('B','Friendly','தயார்.'),('B','Friendly','வாங்க!'),
            ('A','Calm','₹7 <short pause> சரியா?')]]
        plan = dict(voices={'A':'Lower pitch', 'B':'Warm medium pitch'},
                    approved_tags=['<short pause>'], turns=turns)
        for bad in [dict(role='C'), dict(style='Invented'), dict(text='A: test'),
                    dict(text='<unlisted>'), dict(text='[pause]'), dict(text='')]:
            self.assertFalse(self.packet('voice', {**plan,'turns':turns+[{**turns[0], **bad}]}, False).exists())
        out = self.packet('voice', plan)
        with ZipFile(out) as z:
            blocks = json.loads(z.read('Blocks.json'))['blocks']
            self.assertEqual([b['speaker'] for b in blocks], [1,2,1])
            self.assertEqual(z.read('02-speaker-2.txt').decode(), 'தயார்.\nவாங்க!')
            self.assertIn('Provisional', z.read('Assignment.txt').decode())
            self.assertEqual(blocks[-1]['text'], turns[-1]['text'])
        old = out.read_bytes()
        self.packet('voice', plan, False)
        self.assertEqual(out.read_bytes(), old)

    def test_shot_and_music_manifest(self):
        # Byte-preservation fixture. Content is reviewed separately by the editor.
        ref = self.path / 'source.png'
        ref.write_bytes(b'fixture')
        one = dict(id='M01', source=ref.name, seconds=8, aspect='16:9',
                   prompt='Hold on three chairs.', accept='Keep all three in place.')
        for values in [[one, {**one, 'id':'m01'}], [{**one,'source':'../source.png'}],
                       [{**one,'id':'../M02'}], [{**one,'seconds':True}]]:
            self.assertFalse(self.packet('muse', {'shots':values}, False).exists())
        with ZipFile(self.packet('muse', {'shots':[one]})) as z:
            self.assertEqual(z.read('M01.png'), ref.read_bytes())
            self.assertEqual(z.read('M01-motion.txt').decode(), one['prompt'])
            self.assertIn('M01.mp4', z.read('Expected.csv').decode('utf-8-sig'))
        cue = dict(id='B01', placement='Intro', seconds=15, prompt='Original instrumental. No voice.', accept='Clean tail.')
        with ZipFile(self.packet('music', {'cues':[cue,{**cue, 'id':'B02','placement':'Ending'}]})) as z:
            self.assertEqual(len([f for f in z.namelist() if f.endswith('-prompt.txt')]), 2)
            self.assertIn('lyrics field empty', z.read('B02-placement.txt').decode())

    @unittest.skipUnless(MEDIA, 'FFmpeg and FFprobe required')
    def test_odd_frame_join_and_refusals(self):
        parts = []
        for name, color, frames in [("one's take.mp4",'red',25), ('two.mp4','blue',23)]:
            self.cmd('ffmpeg','-nostdin','-loglevel','error','-f','lavfi','-i',f'color={color}:s=160x90:r=24',
                     '-frames:v', str(frames), '-an','-pix_fmt','yuv420p','-c:v','libx264','-threads','1', name)
            parts.append(dict(file=name, frames=frames))
        self.cmd('ffmpeg','-nostdin','-loglevel','error','-f','lavfi','-i','anullsrc=r=48000:cl=stereo',
                 '-t','2','-c:a','pcm_s24le','Mix.wav')
        plan = dict(parts=parts, mix='Mix.wav', language='tam', fps=24)
        cmd = (sys.executable, TOOLS / 'finish.py', 'assemble', self.plan, 'test.mp4')
        self.plan.write_text(json.dumps({**plan,'parts':parts[:1]}), encoding='utf8')
        self.cmd(*cmd,good=False)
        self.assertFalse((self.path/'test.mp4').exists())
        self.plan.write_text(json.dumps(plan), encoding='utf8')
        result=json.loads(self.cmd(*cmd))
        self.assertEqual((result['checked_frames'],result['language'],result['decode']), (48,'tam','ok'))
        self.cmd(*cmd,good=False)
        check=(sys.executable, TOOLS/'finish.py','check','test.mp4','--fps','24','--frames')
        self.assertEqual(json.loads(self.cmd(*check,'48'))['sha256'], result['sha256'])
        self.cmd(*check,'49',good=False)

    @unittest.skipUnless(MEDIA, 'FFmpeg and FFprobe required')
    def test_returns_detect_incomplete_downloads(self):
        incoming = self.path / 'returns'
        incoming.mkdir()
        p = incoming / 'M01.mp4'
        plan = self.path / 'Expected.csv'
        plan.write_text('id,kind,target_seconds,required\nM01,video,2,yes\nM02,video,1,no\n')
        cmd=(sys.executable, TOOLS / 'check_returns.py', plan, incoming)
        self.assertIn('missing', self.cmd(*cmd,good=False))
        self.cmd('ffmpeg','-nostdin','-loglevel','error','-f','lavfi','-i','testsrc2=s=160x90:r=24',
                 '-t','2','-an','-c:v','libx264','-threads','1','-movflags','+faststart',p)
        rows=list(csv.DictReader(self.cmd(*cmd).splitlines()))
        self.assertEqual([r['status'] for r in rows], ['on length','optional'])
        (incoming/'alt').mkdir()
        other=incoming/'alt'/'m01.mp4'
        shutil.copyfile(p,other)
        self.assertIn('choose version',self.cmd(*cmd,good=False))
        other.rename(incoming/'spare.mp4')
        p.write_bytes(p.read_bytes()[:p.stat().st_size//2])
        self.assertIn('inspect manually', self.cmd(*cmd,good=False))


if __name__ == '__main__':
    unittest.main()
