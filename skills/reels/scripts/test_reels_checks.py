"""Brief, export and approval gates."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from PIL import Image

SCRIPTS = Path(__file__).resolve().parent
REPO = SCRIPTS.parents[2]
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from reels import _build_remotion_job, _make_outro_image, approve_reel, check_reel_export, load_brand, validate_reel_brief


class GateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.brand_dir = self.root / 'COPPER-KETTLE-CAFE'
        shutil.copytree(REPO / 'examples/BRANDS/COPPER-KETTLE-CAFE', self.brand_dir)
        self.brand = load_brand('copper-kettle-cafe', self.root)
        media = self.brand_dir / 'Research/media'
        media.mkdir(parents=True, exist_ok=True)
        self.video(media / 'clip.mp4', 1.5, size='360x640', audio=None)
        self.post = self.brand_dir / 'Building/gate'
        self.post.mkdir(parents=True)

    def video(self, path, seconds, size='1080x1920', audio='anullsrc=channel_layout=stereo:sample_rate=48000'):
        cmd = ['ffmpeg', '-y', '-f', 'lavfi', '-i', f'color=c=#3B2A20:s={size}:d={seconds}:r=30']
        if audio:
            cmd += ['-f', 'lavfi', '-t', str(seconds), '-i', audio, '-c:a', 'aac']
        subprocess.run([*cmd, '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', str(path)],
                       check=True, capture_output=True)

    def brief(self, clip=None, **extra):
        return {'brand': 'copper-kettle-cafe', 'mode': 'footage-edit', 'feed_role': 'L', 'feed_override': True,
                'show_logo_outro': False, 'cover': {'headline': 'Warm pour at noon', 'background': '#F3EBDD'},
                'clips': [{'source': 'Research/media/clip.mp4', 'start': 0, 'duration': 1.0, **(clip or {})}], **extra}

    def errors(self, brief):
        return '\n'.join(validate_reel_brief(brief, base_dir=self.post, brands_dir=self.root)[2])

    def ready_post(self, **extra):
        (self.post / 'reel-brief.json').write_text(json.dumps(self.brief(**extra)), encoding='utf-8')
        (self.post / 'caption.txt').write_text('Warm filter coffee in the afternoon.', encoding='utf-8')
        Image.new('RGB', (1080, 1350), '#F3EBDD').save(self.post / 'cover-v1.png')
        self.video(self.post / 'reel-v1.mp4', 1.0)

    def assertRefused(self, pattern):
        with self.assertRaisesRegex(ValueError, pattern):
            approve_reel(self.brand, 'gate')
        self.assertFalse((self.brand_dir / 'Output/gate').exists())

    def test_brief_accepts_valid_and_rejects_bad_values(self):
        self.assertEqual(self.errors(self.brief()), '')
        no_duration = self.brief()
        del no_duration['clips'][0]['duration']
        cases = [
            (no_duration, 'duration'),
            (self.brief({'duration': -2}), 'duration'),
            (self.brief({'duration': '1'}), 'duration'),
            (self.brief({'duration': float('nan')}), 'duration'),
            (self.brief({'start': -1}), 'start'),
            (self.brief(mode='banana'), 'mode'),
            (self.brief(video_style='not-a-style'), 'video_style'),
            (self.brief(cover={'headline': 'Warm pour', 'background': '#F3EBDD', 'preview_clip_index': 9}), 'preview_clip_index'),
        ]
        for brief, field in cases:
            with self.subTest(field=field):
                self.assertIn(field, self.errors(brief))

    def test_brief_rejects_clip_longer_than_its_footage(self):
        self.assertIn('1.5', self.errors(self.brief({'duration': 4.0})))
        self.assertIn('1.5', self.errors(self.brief({'start': 1.0, 'duration': 1.0})))

    def test_code_motion_text_scene_needs_no_source(self):
        brief = self.brief(mode='code-motion')
        brief['clips'] = [{'duration': 1.0, 'headline': 'Warm pour at noon'}]
        self.assertEqual(self.errors(brief), '')

    def test_schema_styles_match_the_style_guide(self):
        refs = SCRIPTS.parent / 'references'
        schema = json.loads((refs / 'reel-brief-schema.json').read_text(encoding='utf-8'))
        listed = re.findall(r'^\| `([a-z-]+)` \|', (refs / 'video-styles.md').read_text(encoding='utf-8'), re.M)
        self.assertEqual(sorted(schema['properties']['video_style']['enum']), sorted(listed))

    def test_export_check_compares_planned_length(self):
        self.ready_post()
        video = self.post / 'reel-v1.mp4'
        self.assertEqual(check_reel_export(video)['issues'], [])
        (self.post / 'reel-brief.json').write_text(json.dumps(self.brief({'duration': 1.5})), encoding='utf-8')
        self.assertIn('1.50', '\n'.join(check_reel_export(video)['issues']))

    def test_approve_accepts_a_checked_silent_reel(self):
        self.ready_post()
        self.assertTrue((approve_reel(self.brand, 'gate') / 'reel.mp4').is_file())

    def test_approve_refuses_unreadable_files(self):
        self.ready_post()
        (self.post / 'reel-v2.mp4').write_bytes(b'not a video')
        self.assertRefused('reel-v2.mp4')
        (self.post / 'reel-v2.mp4').unlink()
        (self.post / 'cover-v2.png').write_bytes(b'nope')
        self.assertRefused('cover-v2.png')

    def test_approve_refuses_missing_or_bad_caption(self):
        self.ready_post()
        (self.post / 'caption.txt').write_text('Fresh coffee! Come in! Cold brew ₹999.', encoding='utf-8')
        self.assertRefused('(?i)caption')
        (self.post / 'caption.txt').unlink()
        self.assertRefused('caption.txt')

    def test_approve_refuses_failed_sound(self):
        self.ready_post(audio={'path': 'Research/media/music.wav'})
        self.assertRefused('(?i)sound')

    def outro(self, **brand):
        out = self.root / 'outro.png'
        _make_outro_image({**self.brand, **brand}, out)
        return out.read_bytes()

    def test_outro_follows_name_on_art(self):
        self.assertNotEqual(self.outro(name='First'), self.outro(name='Second'))
        self.assertEqual(self.outro(name='First', name_on_art=False), self.outro(name='Second', name_on_art=False))
        for allowed, shown in ((True, self.brand['name']), (False, '')):
            job = _build_remotion_job({**self.brand, 'name_on_art': allowed}, self.brief(), self.post, self.post / 'x.mp4')
            self.assertEqual(job['props']['brandName'], shown)

    def test_outro_text_is_checked(self):
        def outro_errors(cta):
            path = self.brand_dir / 'brand.json'
            data = json.loads(path.read_text(encoding='utf-8'))
            path.write_text(json.dumps({**data, 'name_on_art': False, 'cta': cta}), encoding='utf-8')
            return self.errors(self.brief(show_logo_outro=True))
        self.assertEqual(outro_errors('Visit us today'), '')
        self.assertIn('name_on_art', outro_errors('Visit Copper Kettle Cafe'))

    def test_copied_install_runs_beside_reg(self):
        skip = shutil.ignore_patterns('node_modules', '.remotion', '__pycache__', 'design-references')
        copied = self.root / 'installed'
        shutil.copytree(SCRIPTS.parent, copied / 'reels', ignore=skip)
        cmd = [sys.executable, str(copied / 'reels/scripts/reels.py'), '--help']
        alone = subprocess.run(cmd, capture_output=True, text=True, cwd=self.root)
        self.assertIn('Install the reg skill next to reels', alone.stderr)
        shutil.copytree(REPO / 'skills/reg', copied / 'reg', ignore=skip)
        beside = subprocess.run(cmd, capture_output=True, text=True, cwd=self.root)
        self.assertEqual(beside.returncode, 0, beside.stderr)


if __name__ == '__main__':
    unittest.main()
