import json
import os
from pathlib import Path
import shutil
import tempfile
import time
import unittest
from unittest.mock import patch

from brand import (BRAND_SUBFOLDERS, BrandError, brand_folder_name, confirmed_facts, find_brands_dir, layout_report,
                   load_brand, missing_report, save_brand, slugify, stale_notes, validate_brand)

REPO = Path(__file__).resolve().parents[3]
EXAMPLES = REPO / 'examples/BRANDS'


def answers(**changes):
    data = {
        'slug': 'copper-kettle-cafe',
        'name': 'Copper Kettle Cafe',
        'industry': 'cafe',
        'one_liner': 'Neighbourhood cafe with slow coffee and fresh bakes.',
        'audience': 'Students and remote workers nearby',
        'goal': 'More weekday visits',
        'cta': 'Visit us today',
        'tone': ['friendly'],
    }
    data.update(changes)
    return data


class BrandTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def write_brand(self, folder: str, data) -> Path:
        path = self.tmp / folder
        path.mkdir(parents=True, exist_ok=True)
        text = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
        (path / 'brand.json').write_text(text, encoding='utf-8')
        return path

    def test_loads_sample_cafe_with_defaults(self):
        brand = load_brand('copper-kettle-cafe', EXAMPLES)
        self.assertEqual(brand['default_canvas'], {'width': 1080, 'height': 1350})
        self.assertEqual(brand['_dir'].name, 'COPPER-KETTLE-CAFE')
        self.assertEqual(brand['prices_policy'], 'owner_supplied_only')
        self.assertTrue(brand['name_on_art'])

    def test_folder_naming(self):
        self.assertEqual(slugify('Copper Kettle Cafe'), 'copper-kettle-cafe')
        self.assertEqual(slugify("  Joe's Café & Bar "), 'joe-s-café-bar')
        self.assertEqual(brand_folder_name('tallybird'), 'TALLYBIRD')
        self.write_brand('old-brand', answers(slug='old-brand'))
        self.assertEqual(load_brand('old-brand', self.tmp)['_dir'].name, 'old-brand')

    def test_missing_brand_says_run_setup(self):
        with self.assertRaises(BrandError) as ctx:
            load_brand('nope', self.tmp)
        self.assertIn(str(self.tmp / 'NOPE' / 'brand.json'), str(ctx.exception))
        self.assertIn('brand setup', str(ctx.exception))

    def test_bad_types_name_the_field(self):
        cases = [
            (answers(never_claim='x'), 'never_claim'),
            (answers(palette={'never_use': ['orange']}), 'never_use'),
            (answers(industry='bakery'), 'industry'),
            (answers(name_on_art='no'), 'name_on_art'),
            ({k: v for k, v in answers().items() if k != 'cta'}, 'cta'),
        ]
        for data, field in cases:
            with self.subTest(field=field):
                with self.assertRaises(BrandError) as ctx:
                    validate_brand(data, 'copper-kettle-cafe')
                self.assertIn(field, str(ctx.exception))
        self.write_brand('BROKEN', '{"slug": ')
        with self.assertRaises(BrandError) as ctx:
            load_brand('broken', self.tmp)
        self.assertIn('brand.json', str(ctx.exception))

    def test_slug_must_match_folder(self):
        self.write_brand('SAMPLE', answers(slug='other'))
        with self.assertRaises(BrandError):
            load_brand('sample', self.tmp)

    def test_confirmed_facts_only(self):
        self.assertEqual(confirmed_facts(load_brand('copper-kettle-cafe', EXAMPLES)), ['Cold brew ₹180'])

    def test_find_brands_dir_order(self):
        explicit = self.tmp / 'explicit'
        env_dir = self.tmp / 'env'
        with patch.dict(os.environ, {'REG_BRANDS_DIR': str(env_dir)}):
            self.assertEqual(find_brands_dir(explicit), explicit)
            self.assertEqual(find_brands_dir(), env_dir)
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop('REG_BRANDS_DIR', None)
            cwd = os.getcwd()
            try:
                os.chdir(self.tmp)
                self.assertEqual(find_brands_dir(), Path.cwd() / 'BRANDS')
                (self.tmp / 'brands').mkdir()
                self.assertEqual(find_brands_dir().name.lower(), 'brands')
            finally:
                os.chdir(cwd)

    def test_stale_notes(self):
        folder = self.write_brand('STALE', answers(slug='stale'))
        notes = folder / 'Strategy/offer-and-claims.md'
        notes.parent.mkdir(parents=True)
        notes.write_text('x', encoding='utf-8')
        old = time.time() - 100
        os.utime(folder / 'brand.json', (old, old))
        brand = load_brand('stale', self.tmp)
        self.assertEqual(stale_notes(brand), ['Strategy/offer-and-claims.md'])

    def test_save_never_overwrites_notes(self):
        folder = self.tmp / 'COPPER-KETTLE-CAFE'
        folder.mkdir()
        (folder / 'CLIENT.md').write_text('owner notes', encoding='utf-8')
        written = save_brand(answers(), self.tmp)
        self.assertEqual((folder / 'CLIENT.md').read_text(encoding='utf-8'), 'owner notes')
        self.assertNotIn(folder / 'CLIENT.md', written)
        for name in ('audience', 'brand-voice', 'offer-and-claims', 'rejected-and-preferences'):
            self.assertTrue((folder / 'Strategy' / f'{name}.md').is_file(), name)
        for sub in BRAND_SUBFOLDERS:
            self.assertTrue((folder / sub).is_dir(), sub)
        self.assertEqual(json.loads((folder / 'brand.json').read_text(encoding='utf-8'))['slug'], 'copper-kettle-cafe')

    def test_missing_report(self):
        report = missing_report(load_brand('copper-kettle-cafe', EXAMPLES))
        self.assertTrue(any('Opens 7am' in line for line in report), report)
        no_tone = validate_brand(answers(tone=[]), 'copper-kettle-cafe')
        self.assertTrue(any('tone' in line for line in missing_report(no_tone)))

    def test_notes_come_from_templates(self):
        save_brand(answers(), self.tmp)
        client = (self.tmp / 'COPPER-KETTLE-CAFE/CLIENT.md').read_text(encoding='utf-8')
        self.assertIn('Copper Kettle Cafe', client)
        self.assertIn('Neighbourhood cafe with slow coffee and fresh bakes.', client)
        self.assertIn('Still to confirm', client)

    def test_load_restores_missing_subfolders_and_reports_strays(self):
        save_brand(answers(), self.tmp)
        folder = self.tmp / 'COPPER-KETTLE-CAFE'
        shutil.rmtree(folder / 'Output')
        (folder / 'stray.png').write_bytes(b'x')
        brand = load_brand('copper-kettle-cafe', self.tmp)
        self.assertTrue((folder / 'Output').is_dir())
        report = layout_report(brand['_dir'])
        self.assertTrue(any('stray.png' in line and 'Building/' in line for line in report), report)


    def test_cli_output_is_utf8_when_captured(self):
        import subprocess, sys
        env = dict(os.environ, PYTHONIOENCODING='cp1252')
        run = subprocess.run([sys.executable, str(Path(__file__).with_name('brand.py')), 'show', 'tallybird',
                              '--brands-dir', str(REPO / 'examples/BRANDS')], capture_output=True, env=env)
        self.assertEqual(run.returncode, 0, run.stderr.decode('utf-8', 'replace'))
        self.assertIn('₹4,000', run.stdout.decode('utf-8'))

    def test_brands_dir_found_from_a_subfolder(self):
        (self.tmp / 'BRANDS').mkdir()
        nested = self.tmp / 'work' / 'deep'
        nested.mkdir(parents=True)
        cwd = os.getcwd()
        try:
            os.chdir(nested)
            with patch.dict(os.environ, {}, clear=False):
                os.environ.pop('REG_BRANDS_DIR', None)
                self.assertEqual(find_brands_dir().resolve(), (self.tmp / 'BRANDS').resolve())
        finally:
            os.chdir(cwd)

    def test_never_save_inside_the_skill(self):
        from brand import SKILL
        with self.assertRaisesRegex(BrandError, 'skill'):
            save_brand(answers(), SKILL / 'BRANDS')
        self.assertFalse((SKILL / 'BRANDS').exists())

    def test_missing_brand_lists_existing_ones(self):
        self.write_brand('COPPER-KETTLE-CAFE', answers())
        with self.assertRaises(BrandError) as ctx:
            load_brand('copper-kettle-caf', self.tmp)
        self.assertIn('copper-kettle-cafe', str(ctx.exception))

    def test_save_keeps_old_lowercase_folder(self):
        self.write_brand('old-brand', answers(slug='old-brand'))
        written = save_brand(answers(slug='old-brand'), self.tmp)
        self.assertEqual(written[0].parent.name, 'old-brand')

    def test_capital_id_and_bad_ids(self):
        self.assertEqual(load_brand('COPPER-KETTLE-CAFE', EXAMPLES)['slug'], 'copper-kettle-cafe')
        with self.assertRaisesRegex(BrandError, 'lowercase'):
            load_brand('../x', self.tmp)

    def test_amounts_need_a_currency(self):
        with self.assertRaisesRegex(BrandError, 'banned_amounts'):
            validate_brand(answers(banned_amounts=['4000']), 'copper-kettle-cafe')

    def test_feed_theme_wrong_types_name_the_field(self):
        theme = {'colours': 3, 'pattern': 'soft-rotation', 'roles': {'L': '#F3EBDD', 'D': '#3B2A20', 'A': '#C2673F'}}
        for change in ({'colours': [3]}, {'pattern': ['x']}, {'roles': ['L']}):
            with self.subTest(change=change):
                with self.assertRaisesRegex(BrandError, 'feed_theme'):
                    validate_brand(answers(feed_theme=dict(theme, **change)), 'copper-kettle-cafe')

    def test_utf16_brand_file_loads(self):
        folder = self.tmp / 'COPPER-KETTLE-CAFE'
        folder.mkdir()
        (folder / 'brand.json').write_text(json.dumps(answers()), encoding='utf-16')
        self.assertEqual(load_brand('copper-kettle-cafe', self.tmp)['name'], 'Copper Kettle Cafe')
        (folder / 'brand.json').write_bytes(b'\xff\xfe\x00\xd8')
        with self.assertRaisesRegex(BrandError, 'brand.json'):
            load_brand('copper-kettle-cafe', self.tmp)

if __name__ == '__main__':
    unittest.main()
