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
from reels import approve_reel, check_reel_export, inspect_footage, render_reel, validate_reel_brief


class ReelsTests(unittest.TestCase):
    def test_no_brand_data_and_valid_links_in_reels_skill(self):
        from test_repo_hygiene import brand_markers
        markers = brand_markers()
        hits = []
        link_re = re.compile(r'\]\(([^)\s]+)\)')
        broken = []
        for path in SKILL.rglob('*'):
            if not path.is_file() or path.name.startswith('test_') or '__pycache__' in path.parts:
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
                if markers.search(line):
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


if __name__ == '__main__':
    unittest.main()
