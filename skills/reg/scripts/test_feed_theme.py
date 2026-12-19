import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from brand import BrandError, load_brand, validate_brand
from feed_theme import append_log, next_role, palette_roles, read_log
from post_folders import approve_post, new_post
from prepare_plan import REPO, SKILL, prepare

THEME3 = {'platform': 'instagram', 'colours': 3, 'pattern': 'soft-rotation',
          'roles': {'L': '#F3EBDD', 'D': '#3B2A20', 'A': '#C2673F'}}
THEME4 = {'platform': 'instagram', 'colours': 4, 'pattern': 'soft-rotation',
          'roles': {'L': '#F3EBDD', 'D': '#3B2A20', 'A': '#C2673F', 'S': '#A8B59A'}}
BASE = {'slug': 'test-brand', 'name': 'Test Brand', 'industry': 'cafe', 'one_liner': 'Cafe.',
        'audience': 'Locals', 'goal': 'Visits', 'cta': 'Visit us',
        'palette': {'primary': '#C2673F', 'accents': ['#3B2A20', '#F3EBDD'], 'avoid_full_canvas': [], 'never_use': []}}


def brand_data(**changes):
    data = json.loads(json.dumps(BASE))
    data.update(changes)
    return data


def brief(background, **changes):
    data = {'brand': 'test-brand', 'style_id': 'editorial-cutout', 'canvas': {'width': 1080, 'height': 1350},
            'slides': [{'headline': 'Fresh bakes daily', 'background': background,
                        'image_description': 'Overhead croissant cutout on paper.'}]}
    data.update(changes)
    return data


class FeedThemeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)

    def make(self, **changes) -> dict:
        folder = self.root / 'TEST-BRAND'
        folder.mkdir(exist_ok=True)
        (folder / 'brand.json').write_text(json.dumps(brand_data(**changes)), encoding='utf-8')
        return load_brand('test-brand', self.root)

    def test_soft_rotation_never_repeats_and_caps_accent(self):
        brand = self.make(feed_theme=THEME4)
        log = [{'role': 'A'}, {'role': 'L'}]
        role = next_role(brand, log)
        self.assertNotIn(role, ('L', 'A'))
        for n in range(12):
            role = next_role(brand, log)
            self.assertNotEqual(role, log[-1]['role'])
            self.assertLessEqual([e['role'] for e in log[-2:]].count('A') + (role == 'A'), 1)
            log.append({'role': role})
        self.assertIn('A', [e['role'] for e in log[2:]])

    def test_fixed_pattern_position(self):
        """Newest post is top-left, so a 9-post cycle fills the layout from index 8 down to 0."""
        brand = self.make(feed_theme=dict(THEME3, pattern='row-stripes'))
        layout = 'LLLDDDLLL'
        roles = []
        log = []
        for n in range(9):
            roles.append(next_role(brand, log))
            log.append({'role': roles[-1]})
        self.assertEqual(roles, [layout[8 - n] for n in range(9)])
        checker = self.make(feed_theme=dict(THEME3, pattern='checkerboard'))
        self.assertEqual([next_role(checker, [{}] * n) for n in range(3)], ['L', 'D', 'L'])
        content = self.make(feed_theme=dict(THEME3, pattern='content-rhythm'))
        self.assertEqual(next_role(content, []), 'I')

    def test_two_colour_next_role_only_light_or_brand(self):
        theme = {'platform': 'instagram', 'colours': 2, 'pattern': 'checkerboard', 'roles': {'L': '#F3EBDD', 'A': '#C2673F'}}
        for pattern in ('checkerboard', 'soft-rotation', 'one-pop', 'cross'):
            brand = self.make(feed_theme=dict(theme, pattern=pattern))
            log = []
            for n in range(9):
                role = next_role(brand, log)
                self.assertIn(role, ('L', 'A'), pattern)
                log.append({'role': role})

    def test_theme_colour_count_enforced(self):
        bad = [
            dict(THEME4, colours=5),
            dict(THEME3, roles=THEME4['roles']),
            dict(THEME3, pattern='ombre-columns'),
            dict(THEME3, roles={'L': '#F3EBDD', 'D': '#F3EBDD', 'A': '#C2673F'}),
            dict(THEME3, roles={'L': '#F3EBDD', 'D': 'brown', 'A': '#C2673F'}),
        ]
        for theme in bad:
            with self.subTest(theme=theme):
                with self.assertRaisesRegex(BrandError, 'feed_theme'):
                    validate_brand(brand_data(feed_theme=theme), 'test-brand')

    def test_unknown_pattern_rejected(self):
        with self.assertRaisesRegex(BrandError, 'pattern'):
            validate_brand(brand_data(feed_theme=dict(THEME3, pattern='spiral')), 'test-brand')

    def test_palette_roles(self):
        self.assertEqual(palette_roles(self.make(feed_theme=THEME3)), THEME3['roles'])
        roles = palette_roles(self.make())
        self.assertEqual(roles['A'], '#C2673F')
        self.assertEqual(set(roles), {'L', 'D', 'A'})
        self.assertEqual(roles['D'], '#3B2A20')
        self.assertEqual(roles['L'], '#F3EBDD')
        avoid = self.make(palette={'primary': '#FF0000', 'accents': ['#00AA00'], 'avoid_full_canvas': ['#FF0000'], 'never_use': []})
        self.assertEqual(palette_roles(avoid)['A'], '#00AA00')

    def test_planner_blocks_off_theme_cover(self):
        self.make(feed_theme=THEME4)
        with self.assertRaisesRegex(ValueError, 'feed_role'):
            prepare(brief('#F3EBDD'), brands_dir=self.root)
        with self.assertRaisesRegex(ValueError, 'background'):
            prepare(brief('#FFFFFF', feed_role='L'), brands_dir=self.root)
        self.assertEqual(next_role(load_brand('test-brand', self.root), []), 'D')
        with self.assertRaisesRegex(ValueError, 'next'):
            prepare(brief('#F3EBDD', feed_role='L'), brands_dir=self.root)
        plan = prepare(brief('#F3EBDD', feed_role='L', feed_override=True), brands_dir=self.root)
        self.assertEqual(plan['feed_role'], 'L')
        plan = prepare(brief('#3b2a20', feed_role='D'), brands_dir=self.root)
        self.assertIn('Feed theme: Soft rotation', plan['slides'][0]['prompt'])
        self.assertIn("this post's role D (#3B2A20)", plan['slides'][0]['prompt'])

    def test_brand_without_feed_theme_unchanged(self):
        self.make()
        plan = prepare(brief('#FFFFFF'), brands_dir=self.root)
        self.assertIsNone(plan['feed_role'])
        self.assertNotIn('Feed theme', plan['slides'][0]['prompt'])

    def test_approve_appends_log(self):
        brand = self.make(feed_theme=THEME4)
        plan = prepare(brief('#3B2A20', feed_role='D'), brands_dir=self.root)
        post = new_post(brand, 'Fresh bakes')
        (post / 'plan.json').write_text(json.dumps(plan), encoding='utf-8')
        (post / 'slide-01-v1.png').write_bytes(b'x')
        approve_post(brand, 'fresh-bakes')
        log = read_log(brand)
        self.assertEqual(len(log), 1)
        self.assertEqual({k: log[0][k] for k in ('post', 'role', 'hex', 'style_id')},
                         {'post': 'fresh-bakes', 'role': 'D', 'hex': '#3B2A20', 'style_id': 'editorial-cutout'})
        self.assertIn('approved_on', log[0])
        append_log(brand, {'post': 'other', 'role': 'D'})
        self.assertEqual([e['post'] for e in read_log(brand)], ['fresh-bakes', 'other'])
        self.assertNotEqual(next_role(brand, read_log(brand)), 'D')

    def test_cli_next(self):
        self.make(feed_theme=THEME4)
        out = subprocess.run([sys.executable, str(SKILL / 'scripts/feed_theme.py'), 'next', 'test-brand',
                              '--brands-dir', str(self.root)], check=True, capture_output=True, text=True).stdout
        self.assertEqual(out.strip(), 'D #3B2A20')

    def test_palette_roles_four_colours_before_theme(self):
        brand = self.make(palette={'primary': '#C2673F', 'accents': ['#3B2A20', '#F3EBDD', '#6B8F71'],
                                   'avoid_full_canvas': [], 'never_use': []})
        self.assertEqual(palette_roles(brand, 4)['S'], '#6B8F71')

    def test_brand_previews_use_brand_colours(self):
        self.make(feed_theme=THEME3)
        subprocess.run([sys.executable, str(SKILL / 'scripts/feed_preview.py'), '--brand', 'test-brand',
                        '--brands-dir', str(self.root)], check=True, capture_output=True, text=True)
        out = self.root / 'TEST-BRAND/Brand/feed/previews'
        overview = (out / 'all-patterns.svg').read_text(encoding='utf-8')
        self.assertIn('#C2673F', overview)
        self.assertFalse((out / 'ombre-columns.svg').exists(), 'a 3-colour brand only sees 3-colour patterns')


if __name__ == '__main__':
    unittest.main()
