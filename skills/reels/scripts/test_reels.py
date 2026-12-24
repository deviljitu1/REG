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
SKILL = SCRIPTS.parent
REPO = SKILL.parents[1]
EXAMPLES = REPO / 'examples/BRANDS'

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
if str(REPO / 'skills/reg/scripts') not in sys.path:
    sys.path.insert(0, str(REPO / 'skills/reg/scripts'))

from brand import load_brand
from photo_check import build_photo_check
from reels import approve_reel, check_reel_export, inspect_footage, new_reel, render_reel, validate_reel_brief
from sound_check import check_sound


class ReelsTests(unittest.TestCase):
    def test_no_brand_data_and_valid_links_in_reels_skill(self):
        from test_repo_hygiene import brand_markers
        markers = brand_markers()
        hits = []
        link_re = re.compile(r'\]\(([^)\s]+)\)')
        broken = []
        for path in SKILL.rglob('*'):
            if not path.is_file() or path.name.startswith('test_') or {'__pycache__', '.remotion'} & set(path.parts):
                continue
            text = path.read_text(encoding='utf-8', errors='ignore')
            if path.suffix.lower() == '.md':
                for target in link_re.findall(text):
                    if re.match(r'[a-z]+:', target) or target.startswith('#'):
                        continue
                    tf = target.split('#')[0]
                    if tf and not (path.parent / tf).exists():
                        broken.append(f'{path.relative_to(SKILL)} -> {target}')
            for n, line in enumerate(text.splitlines(), 1):
                if markers.search(line) or 'dealdock' in line.lower() or '#ff7a1a' in line.lower():
                    hits.append(f'{path.relative_to(SKILL)}:{n}: {line.strip()[:80]}')
        self.assertEqual(broken, [], '\n'.join(broken))
        self.assertEqual(hits, [], '\n'.join(hits[:40]))

    def test_inspect_render_safe_zone_and_approve_with_ffmpeg(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            brand_dir = root / 'COPPER-KETTLE-CAFE'
            shutil.copytree(EXAMPLES / 'COPPER-KETTLE-CAFE', brand_dir)
            raw_dir = brand_dir / 'Research/media/raw-footages'
            raw_dir.mkdir(parents=True, exist_ok=True)
            clip = raw_dir / 'sample-pour.mp4'
            subprocess.run([
                'ffmpeg', '-y', '-f', 'lavfi', '-i', 'color=c=#3B2A20:s=720x1280:d=1.2',
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p', str(clip),
            ], check=True, capture_output=True)

            brand = load_brand('copper-kettle-cafe', root)
            audit = inspect_footage(brand)
            self.assertEqual(len(audit['videos']), 1)
            self.assertTrue((brand_dir / 'Research/footage-contact-sheet.jpg').is_file())

            post_dir = brand_dir / 'Building/coffee-pour-reel'
            post_dir.mkdir(parents=True)
            brief = {
                'brand': 'copper-kettle-cafe',
                'mode': 'footage-edit',
                'feed_role': 'L',
                'feed_override': True,
                'owner_supplied_amounts': ['₹180'],
                'caption': 'Warm filter coffee in the afternoon.\n\nCold brew ₹180.',
                'cover': {'headline': 'Warm pour at noon', 'body': 'Cold brew at ₹180.', 'background': '#F3EBDD'},
                'show_logo_outro': True,
                'outro_duration': 1.0,
                'clips': [
                    {'source': 'Research/media/raw-footages/sample-pour.mp4', 'start': 0.0, 'duration': 1.0, 'headline': 'Warm pour at noon', 'subtext': 'Cold brew at ₹180.'},
                ],
            }
            brief_path = post_dir / 'reel-brief.json'
            brief_path.write_text(json.dumps(brief), encoding='utf-8')
            (post_dir / 'caption.txt').write_text(brief['caption'], encoding='utf-8')

            _, _, errs = validate_reel_brief(brief, base_dir=post_dir, brands_dir=root)
            self.assertEqual(errs, [])

            res = render_reel(brief_path, brands_dir=root)
            mp4 = Path(res['video'])
            cov = Path(res['cover'])
            self.assertTrue(mp4.is_file())
            self.assertTrue(cov.is_file())
            with Image.open(cov) as im:
                self.assertEqual(im.size, (1080, 1350))

            rep = check_reel_export(mp4)
            self.assertEqual(rep['issues'], [])
            self.assertEqual((rep['meta']['width'], rep['meta']['height']), (1080, 1920))
            self.assertTrue(Path(rep['safe_zone_sheet']).is_file())

            out = approve_reel(brand, 'coffee-pour-reel')
            self.assertTrue((out / 'reel.mp4').is_file())
            self.assertTrue((out / 'slide-01.png').is_file())
            log = json.loads((brand_dir / 'Output/feed-log.json').read_text(encoding='utf-8'))
            self.assertEqual(log[-1]['format'], 'reel')

    def test_validate_rejects_banned_claim_and_missing_clip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            brand_dir = root / 'COPPER-KETTLE-CAFE'
            shutil.copytree(EXAMPLES / 'COPPER-KETTLE-CAFE', brand_dir)
            brief = {
                'brand': 'copper-kettle-cafe',
                'mode': 'footage-edit',
                'feed_role': 'L',
                'feed_override': True,
                'cover': {'headline': 'Best coffee in town!', 'background': '#F3EBDD'},
                'clips': [{'source': 'missing.mp4', 'start': 0, 'duration': 1.5}],
            }
            _, _, errs = validate_reel_brief(brief, brands_dir=root)
            self.assertTrue(any('missing' in e.lower() for e in errs))
            self.assertTrue(errs)

    def test_new_reel_folder_photo_check_sound_check_and_reference_breakdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            brand_dir = root / 'COPPER-KETTLE-CAFE'
            shutil.copytree(EXAMPLES / 'COPPER-KETTLE-CAFE', brand_dir)
            brand = load_brand('copper-kettle-cafe', root)

            created = new_reel(brand, 'Spring Brew Story', with_reference=True)
            self.assertEqual(created.name, 'spring-brew-story')
            self.assertTrue((created / 'stems').is_dir())
            self.assertTrue((created / 'reference').is_dir())

            # Photo check contact sheet
            p1 = created / 'p1.png'
            s1 = created / 's1.png'
            Image.new('RGB', (400, 400), (240, 230, 210)).save(p1)
            Image.new('RGB', (270, 480), (59, 42, 32)).save(s1)
            sheet = build_photo_check(created / 'photo-check.png', 'Copper Kettle — Spring Brew', [str(p1)], [str(s1)])
            self.assertTrue(sheet.is_file())

            # Build two clean -14 LUFS video clips & verify sound_check + reference_breakdown
            ref_mp4 = created / 'ref.mp4'
            our_mp4 = created / 'reel-v1.mp4'
            for mp4, color in ((ref_mp4, '#3B2A20'), (our_mp4, '#F3EBDD')):
                subprocess.run([
                    'ffmpeg', '-y',
                    '-f', 'lavfi', '-i', f'color=c={color}:s=540x960:d=1.6',
                    '-f', 'lavfi', '-i', 'sine=frequency=440:sample_rate=48000:duration=1.6',
                    '-af', 'loudnorm=I=-14:TP=-1.5:LRA=7,afade=t=out:st=1.2:d=0.4',
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(mp4),
                ], check=True, capture_output=True)

            snd = check_sound(str(our_mp4))
            self.assertEqual(snd['result'], 'PASS', snd)
            self.assertTrue((created / 'sound-check.json').is_file())

            from reference_breakdown import compare, measure
            spec_dir = created / 'reference'
            b_doc = measure(str(ref_mp4), spec_dir, do_words=False, brand_name=brand['name'])
            self.assertIn('shots', b_doc)
            spec_md = (spec_dir / 'style-spec.md').read_text(encoding='utf-8')
            self.assertIn(f"{brand['name']} colour", spec_md)
            self.assertNotIn('dealdock', spec_md.lower())
            self.assertTrue((spec_dir / 'sheets/sheet-01.jpg').is_file())
            cmp_code = compare(ref_mp4, our_mp4, created / 'compare')
            self.assertEqual(cmp_code, 0)
            self.assertTrue((created / 'compare/side-by-side.jpg').is_file())

            # Test copy-a-reference validation + approve deliverable copy
            (created / 'cover-v1.png').write_bytes(s1.read_bytes())
            Image.new('RGB', (1080, 1350), (243, 235, 221)).save(created / 'cover-v1.png')
            (created / 'caption.txt').write_text('Fresh pour each morning.', encoding='utf-8')
            (created / 'credits.md').write_text('No third-party audio.', encoding='utf-8')
            (created / 'captions.srt').write_text('1\n00:00:00,000 --> 00:00:01,500\nFresh pour\n', encoding='utf-8')
            raw_dir = brand_dir / 'Research/media/raw-footages'
            raw_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(our_mp4, raw_dir / 'clip.mp4')
            brief = {
                'brand': 'copper-kettle-cafe',
                'mode': 'copy-a-reference',
                'video_style': 'editorial-poster',
                'feed_role': 'L',
                'feed_override': True,
                'cover': {'headline': 'Warm pour at noon', 'background': '#F3EBDD'},
                'clips': [{'source': 'Research/media/raw-footages/clip.mp4', 'start': 0.0, 'duration': 1.2}],
            }
            _, _, errs = validate_reel_brief(brief, base_dir=created, brands_dir=root)
            self.assertEqual(errs, [])
            (created / 'reel-brief.json').write_text(json.dumps(brief), encoding='utf-8')
            out = approve_reel(brand, 'spring-brew-story')
            self.assertTrue((out / 'credits.md').is_file())
            self.assertTrue((out / 'sound-check.json').is_file())
            self.assertTrue((out / 'captions.srt').is_file())

    def test_code_motion_remotion_job_and_multistem_audio_ducking(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            brand_dir = root / 'COPPER-KETTLE-CAFE'
            shutil.copytree(EXAMPLES / 'COPPER-KETTLE-CAFE', brand_dir)
            brand = load_brand('copper-kettle-cafe', root)
            post_dir = new_reel(brand, 'Winter Motion Stems')

            audio_dir = brand_dir / 'Research/media/audio'
            audio_dir.mkdir(parents=True, exist_ok=True)
            for fname, freq, dur in (('vo.wav', 440, 3.8), ('music.wav', 220, 3.8), ('sfx.wav', 880, 0.5)):
                subprocess.run([
                    'ffmpeg', '-y', '-f', 'lavfi', '-i', f'sine=frequency={freq}:sample_rate=48000:duration={dur}',
                    str(audio_dir / fname),
                ], check=True, capture_output=True)

            brief = {
                'brand': 'copper-kettle-cafe',
                'mode': 'code-motion',
                'video_style': 'editorial-poster',
                'feed_role': 'D',
                'feed_override': True,
                'audio': {
                    'vo_path': 'Research/media/audio/vo.wav',
                    'music_path': 'Research/media/audio/music.wav',
                    'sfx_path': 'Research/media/audio/sfx.wav',
                },
                'cover': {'headline': 'Roast notes at dusk', 'background': '#3B2A20'},
                'show_logo_outro': True,
                'outro_duration': 1.4,
                'clips': [
                    {'start': 0.0, 'duration': 2.3, 'headline': 'Warm roast notes', 'subtext': 'Freshly brewed each evening.'},
                ],
            }
            brief_path = post_dir / 'reel-brief.json'
            brief_path.write_text(json.dumps(brief), encoding='utf-8')
            res = render_reel(brief_path, brands_dir=root)
            self.assertTrue((post_dir / 'remotion-job.json').is_file())
            job = json.loads((post_dir / 'remotion-job.json').read_text(encoding='utf-8'))
            self.assertEqual(job['props']['videoStyle'], 'editorial-poster')
            self.assertEqual(job['props']['width'], 1080)
            self.assertEqual(job['props']['height'], 1920)
            self.assertIn('stems', res)
            snd = check_sound(res['video'], vo=res['stems']['vo'], music=res['stems']['music'], sfx=res['stems']['sfx'])
            self.assertEqual(snd['result'], 'PASS', snd)
            rep = check_reel_export(Path(res['video']))
            self.assertEqual(rep['issues'], [])


if __name__ == '__main__':
    unittest.main()
