import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

import re

from feed_preview import (PATTERNS_PATH, _grid, layout_for, load_patterns, palette_for, patterns_for, render_overview_svg,
                          render_pattern_svg, write_previews)

VALID_ROLES = set('LDASNPFIZHT')


class FeedPreviewTests(unittest.TestCase):
    def test_patterns_are_valid(self):
        data = load_patterns()
        ids = [p['id'] for p in data['patterns']]
        self.assertEqual(len(ids), len(set(ids)))
        for pattern in data['patterns']:
            self.assertEqual(len(pattern['layout']), 9, pattern['id'])
            self.assertTrue(set(pattern['layout']) <= VALID_ROLES, pattern['id'])
            self.assertIn(pattern['sturdiness'], {'high', 'medium', 'low'})
            if 'P' in pattern['layout']:
                self.assertIn('PPP', [pattern['layout'][i:i + 3] for i in (0, 3, 6)], pattern['id'])
            if 'Z' in pattern['layout']:
                self.assertEqual(pattern['layout'], 'Z' * 9, pattern['id'])

    def test_twenty_patterns_with_safe_default_first(self):
        data = load_patterns()
        self.assertEqual(len(data['patterns']), 20)
        self.assertEqual(data['patterns'][0]['id'], 'soft-rotation')

    def test_every_pattern_renders(self):
        data = load_patterns()
        for pattern in data['patterns']:
            ET.fromstring(render_pattern_svg(pattern, data['preview_palette']))

    def test_svg_parses_and_uses_given_colours(self):
        data = load_patterns()
        palette = dict(data['preview_palette'], A='#123456')
        svg = render_pattern_svg(data['patterns'][0], palette)
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith('svg'))
        self.assertIn('#123456', svg)
        self.assertIn('Soft rotation', svg)

    def test_overview_lists_every_pattern(self):
        data = load_patterns()
        svg = render_overview_svg(data['patterns'], data['preview_palette'])
        ET.fromstring(svg)
        for pattern in data['patterns']:
            self.assertIn(pattern['name'], svg)

    def test_names_with_markup_are_escaped(self):
        pattern = dict(load_patterns()['patterns'][0], name='A & <B>')
        ET.fromstring(render_pattern_svg(pattern, load_patterns()['preview_palette']))

    def test_missing_palette_role_falls_back_to_preview_colour(self):
        data = load_patterns()
        svg = render_pattern_svg(data['patterns'][0], {'A': '#123456'})
        self.assertIn(data['preview_palette']['L'], svg)

    def test_write_previews(self):
        with tempfile.TemporaryDirectory() as tmp:
            written = write_previews(Path(tmp), colours=4)
            names = {p.name for p in written}
            self.assertIn('all-patterns.svg', names)
            self.assertEqual(len(names), len(patterns_for(4)) + 1)

    def test_every_pattern_says_its_minimum_colours(self):
        for pattern in load_patterns()['patterns']:
            self.assertIn(pattern['min_colours'], {2, 3, 4}, pattern['id'])

    def test_never_more_colours_than_the_theme(self):
        data = load_patterns()
        for n in (2, 3, 4):
            pal = palette_for(data['preview_palette'], n)
            for pattern in patterns_for(n):
                fills = set(re.findall(r'fill="(#[0-9A-Fa-f]{6})"', ''.join(_grid(pattern, pal, 0, 0, n)))) - {'#FFFFFF'}
                self.assertLessEqual(len(fills), n, (pattern['id'], n, fills))

    def test_two_colour_sheet_leaves_out_three_colour_patterns(self):
        two = {p['id'] for p in patterns_for(2)}
        self.assertIn('checkerboard', two)
        self.assertIn('brand-type', two)
        self.assertNotIn('balanced-rows', two)
        self.assertEqual(len(patterns_for(4)), 20)

    def test_brand_colour_stays_restrained_in_calm_patterns(self):
        data = load_patterns()
        calm = [p for p in data['patterns'] if p['id'] in ('soft-rotation', 'one-pop', 'checkerboard', 'brand-type')]
        for n in (2, 3, 4):
            fold = data['colour_folds'][str(n)]
            for pattern in calm:
                accent = sum(1 for r in layout_for(pattern, n) if fold.get(r) == 'A')
                limit = 1 if pattern['id'] == 'one-pop' else 3 if pattern['id'] == 'soft-rotation' else 4
                self.assertLessEqual(accent, limit, (pattern['id'], n))

    def test_layout_overrides_are_valid(self):
        for pattern in load_patterns()['patterns']:
            for n, layout in pattern.get('layouts_by_colours', {}).items():
                self.assertIn(n, {'2', '3', '4'})
                self.assertEqual(len(layout), 9)
                self.assertTrue(set(layout) <= VALID_ROLES)

    def test_more_than_four_colours_rejected(self):
        with self.assertRaises(ValueError):
            palette_for(load_patterns()['preview_palette'], 5)
        with self.assertRaises(ValueError):
            palette_for(load_patterns()['preview_palette'], 1)


if __name__ == '__main__':
    unittest.main()
