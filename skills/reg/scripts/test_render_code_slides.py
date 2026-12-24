import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_code_slides as rcs  # noqa: E402
from brand import load_brand  # noqa: E402
from feed_preview import load_patterns  # noqa: E402
from feed_theme import next_role, read_log  # noqa: E402

SKILL = Path(__file__).resolve().parents[1]
REPO = SKILL.parents[1]
EXAMPLES = REPO / 'examples' / 'BRANDS'


def cafe() -> dict:
    return load_brand('copper-kettle-cafe', EXAMPLES)


def tallybird() -> dict:
    return load_brand('tallybird', EXAMPLES)


def brief(style='minimal-creator-editorial', bg='#F3EBDD', roles=('cover', 'content', 'close'), brand='copper-kettle-cafe', **extra):
    slides = [{'role': r, 'headline': f'Plain headline {i}', 'body': 'Short support line.', 'background': bg,
               'image_description': f'object {i}'} for i, r in enumerate(roles, 1)]
    return {'brand': brand, 'style_id': style, 'format': 'carousel', 'slides': slides, 'caption': 'A caption.', **extra}


class RegistryTests(unittest.TestCase):
    def test_every_registry_style_has_template_and_reference(self):
        templates = rcs.template_ids()
        for sid, style in rcs.load_registry().items():
            with self.subTest(style=sid):
                self.assertIn(sid, templates, f'{sid} missing from TEMPLATES in RegSlide.tsx')
                self.assertTrue((SKILL / 'code-styles' / style['template']).is_file())
                self.assertTrue((SKILL / style['reference_file']).is_file(), 'reference_file is relative to the skill folder')

    def test_code_styles_hold_no_brand_colours(self):
        # The accent comes from the brand (props.accent); templates hard-code only neutral colours.
        for path in (SKILL / 'code-styles').rglob('*.ts*'):
            for hex_colour in re.findall(r'#[0-9a-fA-F]{6}\b', path.read_text(encoding='utf-8')):
                with self.subTest(file=path.name, colour=hex_colour):
                    self.assertLess(rcs._saturation(hex_colour), 0.25)

    def test_codex_and_claude_libraries_stay_separate(self):
        codex = json.loads((SKILL / 'references' / 'styles.json').read_text(encoding='utf-8'))['styles']
        self.assertFalse(any('template' in s for s in codex))


class CheckBriefTests(unittest.TestCase):
    def setUp(self):
        self.reg = rcs.load_registry()

    def test_accepts_ready_code_style_for_the_brand(self):
        checked = rcs.check_brief(brief(), self.reg, cafe())
        self.assertEqual(checked['style']['id'], 'minimal-creator-editorial')
        self.assertEqual(len(checked['slides']), 3)
        self.assertEqual(tuple(checked['dims']), (1080, 1350))
        self.assertEqual(checked['accent'], '#C2673F')

    def test_rejects_codex_only_style(self):
        with self.assertRaisesRegex(ValueError, 'code library'):
            rcs.check_brief(brief(style='newsprint-collage'), self.reg, cafe())

    def test_brief_brand_must_match(self):
        with self.assertRaisesRegex(ValueError, 'brand'):
            rcs.check_brief(brief(brand='tallybird'), self.reg, cafe())

    def test_any_readable_background_works(self):
        for bg in ('#0F5132', '#FFFFFF', '#3E63DD', '#EDE7F6'):
            rcs.check_brief(brief(bg=bg), self.reg, cafe())

    def test_rejects_unreadable_or_bad_backgrounds(self):
        for bg in ('#777777', 'red'):
            with self.assertRaises(ValueError, msg=bg):
                rcs.check_brief(brief(bg=bg), self.reg, cafe())

    def test_brand_palette_rules_apply(self):
        for bg in ('#FF6B2C', '#F5D547'):
            with self.assertRaisesRegex(ValueError, 'never_use|avoid_full_canvas', msg=bg):
                rcs.check_brief(brief(bg=bg, brand='tallybird'), self.reg, tallybird())

    def test_brand_claims_and_caption_rules_apply(self):
        b = brief(brand='tallybird', bg='#FAF6EF')
        b['slides'][1]['body'] = 'It detects fraud in your invoices.'
        with self.assertRaisesRegex(ValueError, 'Slide 2'):
            rcs.check_brief(b, self.reg, tallybird())
        b = brief()
        b['caption'] = 'The best coffee in town.'
        with self.assertRaisesRegex(ValueError, 'Caption'):
            rcs.check_brief(b, self.reg, cafe())

    def test_rejects_role_the_style_cannot_lay_out(self):
        with self.assertRaisesRegex(ValueError, 'no layout for role'):
            rcs.check_brief(brief(style='jumbo-type', bg='#3B2A20'), self.reg, cafe())

    def test_photo_slide_uses_the_real_photo(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(EXAMPLES / 'COPPER-KETTLE-CAFE', Path(tmp) / 'COPPER-KETTLE-CAFE')
            brand = load_brand('copper-kettle-cafe', Path(tmp))
            photo = brand['_dir'] / 'cup.jpg'
            Image.new('RGB', (1600, 900), (90, 60, 40)).save(photo)
            data = brief()
            data['slides'][0] = {'original_photo': True, 'image_source': 'cup.jpg'}
            checked = rcs.check_brief(data, self.reg, brand)
            self.assertEqual(checked['slides'][0]['photo'], str(photo))
            data['slides'][0]['image_source'] = 'missing.jpg'
            with self.assertRaisesRegex(ValueError, 'missing.jpg'):
                rcs.check_brief(data, self.reg, brand)

    def test_rejects_long_headline(self):
        b = brief()
        b['slides'][0]['headline'] = ' '.join(['word'] * 20)
        with self.assertRaisesRegex(ValueError, 'words'):
            rcs.check_brief(b, self.reg, cafe())

    def test_feed_theme_role_is_checked(self):
        brand = cafe()
        roles = {'L': '#F3EBDD', 'D': '#3B2A20', 'A': '#C2673F'}
        brand['feed_theme'] = {'pattern': load_patterns()['patterns'][0]['id'], 'colours': 3, 'roles': roles}
        with self.assertRaisesRegex(ValueError, 'feed_role'):
            rcs.check_brief(brief(), self.reg, brand)
        role = next_role(brand, read_log(brand))
        b = brief(bg=roles.get(role, '#F3EBDD'), feed_role=role)
        checked = rcs.check_brief(b, self.reg, brand)
        self.assertEqual(checked['feed_role'], role)


class AccentTests(unittest.TestCase):
    def test_accent_is_the_brands_boldest_colour(self):
        self.assertEqual(rcs.accent_for(tallybird(), '#FAF6EF'), '#FF6B2C')
        self.assertEqual(rcs.accent_for(cafe(), '#F3EBDD'), '#C2673F')

    def test_accent_never_disappears_into_the_background(self):
        self.assertNotEqual(rcs.accent_for(cafe(), '#C2673F'), '#C2673F')


class OutputTests(unittest.TestCase):
    def test_versions_follow_post_folder_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.assertEqual(rcs.next_version(folder), 1)
            (folder / 'slide-01-v1.png').write_bytes(b'x')
            (folder / 'slide-02-v3.png').write_bytes(b'x')
            self.assertEqual(rcs.next_version(folder), 4)

    def test_code_plan_never_replaces_an_imagegen_plan(self):
        checked = rcs.check_brief(brief(), rcs.load_registry(), cafe())
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            plan = rcs.write_code_plan(folder, checked, brief())
            data = json.loads(plan.read_text(encoding='utf-8'))
            self.assertEqual((data['route'], data['style_id'], data['brand']), ('code', 'minimal-creator-editorial', 'copper-kettle-cafe'))
            rcs.write_code_plan(folder, checked, brief())  # a code plan may be refreshed
            plan.write_text(json.dumps({'brand': 'copper-kettle-cafe', 'slides': []}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'ImageGen'):
                rcs.write_code_plan(folder, checked, brief())

    def test_cutout_request_lists_described_slides(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'brief.json'
            b = brief()
            path.write_text(json.dumps(b), encoding='utf-8')
            checked = rcs.check_brief(b, rcs.load_registry(), cafe())
            out = rcs.write_cutout_request(path, checked['slides'], checked['style']).read_text(encoding='utf-8')
            self.assertEqual(len(re.findall(r'cutouts/slide-\d\d\.png', out)), 3)

    def test_missing_renderer_says_how_to_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(RuntimeError, 'npm install'):
                rcs.require_renderer(Path(tmp))

    def test_templates_are_valid_briefs(self):
        reg = rcs.load_registry()
        for path in (SKILL / 'code-styles' / 'templates').glob('*.brief.json'):
            with self.subTest(template=path.name):
                b = json.loads(path.read_text(encoding='utf-8'))
                b['brand'] = 'copper-kettle-cafe'
                rcs.check_brief(b, reg, cafe())


@unittest.skipUnless(os.environ.get('REG_RENDER_TEST') and (SKILL / 'renderer' / 'node_modules').is_dir(),
                     'set REG_RENDER_TEST=1 after npm install in skills/reg/renderer to render for real')
class RenderTests(unittest.TestCase):
    def test_renders_versioned_slides_in_the_post_folder(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            brands = Path(tmp) / 'BRANDS'
            shutil.copytree(EXAMPLES / 'COPPER-KETTLE-CAFE', brands / 'COPPER-KETTLE-CAFE')
            post = brands / 'COPPER-KETTLE-CAFE' / 'Building' / 'test-post'
            post.mkdir(parents=True, exist_ok=True)
            data = brief(roles=('cover', 'close'))
            Image.new('RGB', (1600, 900), (200, 30, 30)).save(post / 'cup.png')
            data['slides'][0] = {'original_photo': True, 'image_source': 'Building/test-post/cup.png'}
            (post / 'brief.json').write_text(json.dumps(data), encoding='utf-8')
            outs = rcs.render(post / 'brief.json', brands)
            self.assertEqual([p.name for p in outs], ['slide-01-v1.png', 'slide-02-v1.png'])
            with Image.open(outs[0]) as image:
                self.assertEqual(image.size, (1080, 1350))
                self.assertEqual(image.getpixel((540, 675)), (200, 30, 30))
            self.assertTrue((post / 'plan.json').is_file())


if __name__ == '__main__':
    unittest.main()
