"""Validate REG's dual-mode prompt planner, reference analyzer, catalogue promoter, and examples."""

import json
import os
import time
import copy
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from analyze_reference import analyze_image, compare_images, scaffold_style_spec
from catalogue_style import promote_style
from prepare_plan import REPO, SKILL, prepare as _prepare, validate_slide_count

BRANDS = REPO / 'examples/BRANDS'
EXAMPLE_BRANDS = REPO / 'examples/BRANDS'


def prepare(brief, base_dir=None, brands_dir=None):
    """Tests use the fictional SaaS brand Tallybird (examples/BRANDS) unless a brief names another brand."""
    brief = dict(brief)
    brief.setdefault('brand', 'tallybird')
    return _prepare(brief, base_dir, brands_dir or BRANDS)

SAMPLE_REF = REPO / 'skills/reg/assets/design-references/02_editorial-cutout.png'
SCRIPTS_DIR = SKILL / 'scripts'


class PlanTests(unittest.TestCase):
    def original_brief(self):
        brief = self.brief()
        brief.pop('style_id')
        brief.update({
            'original_design_requested': True,
            'original_design': {
                'name': 'Original creator education direction',
                'image_policy': 'required',
                'composition': 'Clear upper heading with one lower object-led visual.',
                'prompt_dna': 'Quiet blue paper, strong readable type and an original photographic object.',
                'do_not_copy': 'No brand marks, screenshot wording, source credits or fabricated metrics.',
            },
        })
        return brief

    def test_original_design_requires_explicit_choice_and_no_saved_selector(self):
        brief = self.original_brief()
        for invalid in (None, False, 'yes'):
            candidate = copy.deepcopy(brief)
            if invalid is None:
                candidate.pop('original_design_requested')
            else:
                candidate['original_design_requested'] = invalid
            with self.assertRaises(ValueError):
                prepare(candidate)
        brief['style_id'] = 'editorial-cutout'
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            prepare(brief)
        candidate = self.brief()
        candidate['original_design_requested'] = True
        with self.assertRaisesRegex(ValueError, 'explicit user choice'):
            prepare(candidate)

    def test_original_design_has_no_fictional_reference_and_binds_carousel_cover(self):
        brief = self.original_brief()
        result = prepare(brief)
        self.assertEqual(result['style_origin'], 'original')
        self.assertTrue(result['original_design_requested'])
        self.assertEqual(result['slides'][0]['referenced_image_paths'], [])
        self.assertNotIn('attached reference', result['slides'][0]['prompt'])
        self.assertNotIn('REG catalogue design only', result['slides'][0]['prompt'])
        brief['slides'].append({**brief['slides'][0], 'image_description': 'A different original contract-page object.'})
        brief['approved_cover_path'] = str(SAMPLE_REF)
        result = prepare(brief)
        self.assertEqual(result['slides'][0]['referenced_image_paths'], [])
        self.assertEqual(result['slides'][1]['referenced_image_paths'], [str(SAMPLE_REF)])
        self.assertIn('approved cover', result['slides'][1]['prompt'])
        brief['original_design']['source'] = {'reference_file': str(SAMPLE_REF)}
        with self.assertRaisesRegex(ValueError, 'must not claim'):
            prepare(brief)

    def test_original_design_keeps_claims_sources_ratio_and_slide_count_checks(self):
        changes = [
            {'taste_mode': 'clean-room-external'},
            {'canvas': {'width': 1080, 'height': 1080}},
            {'slides': [{'headline': 'Fraud detection', 'background': '#FFFFFF', 'image_description': 'Original object.'}]},
            {'slides': [{'headline': 'Creator education', 'body': 'Source: FTC', 'background': '#FFFFFF', 'image_description': 'Original object.'}]},
            {'slides': [{'headline': 'Creator education', 'background': '#FF6B2C', 'image_description': 'Original object.'}]},
            {'slides': [{'headline': 'Creator education', 'background': '#FFFFFF', 'image_description': f'Original object {i}.'} for i in range(6)]},
        ]
        for change in changes:
            with self.subTest(change=change):
                brief = self.original_brief() | change
                with self.assertRaises(ValueError):
                    prepare(brief)

    def test_copied_skill_resolves_all_bundled_styles_without_private_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            installed = Path(tmp) / 'installed-elsewhere'
            shutil.copytree(SKILL, installed, ignore=shutil.ignore_patterns('__pycache__', 'node_modules'))
            styles = json.loads((installed / 'references/styles.json').read_text(encoding='utf-8'))['styles']
            with patch('prepare_plan.SKILL', installed), patch('prepare_plan.REPO', Path(tmp) / 'absent-repo'):
                for style in styles:
                    brief = self.brief(style['id'])
                    if style['image_policy'] == 'none':
                        brief['slides'][0].pop('image_description')
                    plan = prepare(brief)
                    reference = Path(plan['slides'][0]['referenced_image_paths'][0])
                    self.assertTrue(reference.is_relative_to(installed))
                    self.assertTrue(reference.is_file())

    def brief(self, style='editorial-cutout'):
        return {
            'style_id': style,
            'canvas': {'width': 1080, 'height': 1350},
            'slides': [{
                'headline': 'Internal check',
                'background': '#FEFEFE',
                'image_description': 'A distinct original creator microphone cutout.',
            }],
        }

    def custom_spec(self, reference_file='skills/reg/assets/design-references/02_editorial-cutout.png'):
        return {
            'id': 'editorial-cutout',
            'name': 'Custom Poster Style',
            'origin': 'reverse-engineered',
            'source': {
                'reference_file': reference_file,
                'inspection_status': 'visually inspected and measured',
            },
            'image_policy': 'required',
            'composition': 'Upper-left headline over clean negative space with bottom-right cutout.',
            'typography': {
                'headline_anatomy': 'Heavy geometric grotesk, tight leading.',
                'supporting_copy': 'Small neutral sans.',
                'font_identity_verified': False,
            },
            'palette': {
                'background_role': 'Off-white quiet paper field',
                'text_role': 'Near-black ink',
                'examples': ['#FEFEFE', '#1E1E1E'],
            },
            'prompt_dna': 'Crisp editorial contrast with bold sans headline and one isolated cutout.',
            'do_not_copy': 'No source seated person, book, headline or browser arrow.',
        }

    def test_real_reference_is_bound_and_no_artwork_claimed(self):
        result = prepare(self.brief())
        self.assertEqual(result['style_origin'], 'reg-house')
        self.assertTrue(result['slides'][0]['referenced_image_paths'][0].endswith('02_editorial-cutout.png'))
        self.assertIn('no artwork generated', result['status'])

    def test_all_catalogued_styles_and_schema_stay_in_sync(self):
        styles = json.loads((SKILL / 'references/styles.json').read_text(encoding='utf-8'))['styles']
        schema = json.loads((SKILL / 'references/brief-schema.json').read_text(encoding='utf-8'))
        schema_ids = set(schema['properties']['style_id']['enum'])
        self.assertEqual({s['id'] for s in styles}, schema_ids)

        for style in styles:
            self.assertTrue((REPO / style['reference_file']).is_file(), style['reference_file'])
            brief = self.brief(style['id'])
            if style['image_policy'] == 'none':
                brief['slides'][0].pop('image_description')
            result = prepare(brief)
            self.assertEqual(result['style_id'], style['id'])

    def test_example_files_validate_end_to_end(self):
        house_brief = json.loads((SKILL / 'references/examples/house-brief.example.json').read_text(encoding='utf-8'))
        house_plan = prepare(house_brief, brands_dir=EXAMPLE_BRANDS)
        self.assertEqual(len(house_plan['slides']), 2)

        spec_path = SKILL / 'references/examples/reverse-engineered-spec.example.json'
        registered_spec = json.loads(spec_path.read_text(encoding='utf-8'))
        registered_spec['id'] = 'editorial-cutout'
        rev_plan = prepare({
            'style_spec': registered_spec,
            'taste_mode': 'clean-room-external',
            'canvas': {'width': 1080, 'height': 1350},
            'slides': [{
                'headline': 'Example output check',
                'background': '#FEFEFE',
                'image_description': 'Overhead camera lens cutout on clean paper field.',
            }],
        })
        self.assertEqual(rev_plan['style_origin'], 'reverse-engineered')

    def test_required_image_cannot_be_silently_omitted(self):
        brief = self.brief()
        brief['slides'][0].pop('image_description')
        with self.assertRaises(ValueError):
            prepare(brief)

    def test_type_only_does_not_force_an_image(self):
        brief = self.brief('jumbo-type')
        brief['slides'][0].pop('image_description')
        result = prepare(brief)
        self.assertIn('Type-only.', result['slides'][0]['prompt'])

    def test_duplicate_slide_imagery_is_flagged(self):
        brief = self.brief()
        brief['slides'].append(dict(brief['slides'][0]))
        with self.assertRaises(ValueError):
            prepare(brief)

    def test_carousel_uses_role_panels_and_binds_approved_cover(self):
        brief = self.brief('red-white-explainer')
        brief['format'] = 'carousel'
        brief['approved_cover_path'] = str(SAMPLE_REF)
        brief['slides'].extend([
            {'headline': 'A second entry point', 'background': '#FFFFFF',
             'image_description': 'A different original contract-page object.'},
            {'headline': 'A useful comparison', 'background': '#FFFFFF', 'role': 'utility',
             'image_description': 'Two distinct object groups arranged for comparison.'},
            {'headline': 'Keep this reference', 'background': '#FFFFFF',
             'image_description': 'One original closed notebook at a new angle.'},
        ])
        result = prepare(brief)
        self.assertEqual(result['format'], 'carousel')
        self.assertEqual([s['role'] for s in result['slides']], ['cover', 'second-cover', 'utility', 'close'])
        self.assertEqual(len(result['slides'][0]['referenced_image_paths']), 1)
        for slide in result['slides'][1:]:
            self.assertEqual(slide['referenced_image_paths'][-1], str(SAMPLE_REF))
        self.assertIn('row 2, column 2', result['slides'][2]['prompt'])
        self.assertIn('ONE full-canvas slide', result['slides'][2]['prompt'])
        self.assertIn('Red/white alternation', result['slides'][2]['prompt'])
        self.assertIn('approved cover', result['slides'][2]['prompt'])

    def test_carousel_validates_format_role_and_cover_file(self):
        brief = self.brief()
        brief['format'] = 'carousel'
        with self.assertRaisesRegex(ValueError, 'at least two'):
            prepare(brief)
        brief['slides'].append({**brief['slides'][0], 'image_description': 'A different original object.'})
        brief['format'] = 'single'
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            prepare(brief)
        brief['format'] = 'carousel'
        brief['slides'][1]['role'] = 'unseen-role'
        with self.assertRaisesRegex(ValueError, 'unknown carousel role'):
            prepare(brief)
        brief['slides'][1]['role'] = 'close'
        brief['approved_cover_path'] = 'private-references/no-such-approved-cover.png'
        with self.assertRaisesRegex(ValueError, 'Approved cover image missing'):
            prepare(brief)

    def test_more_than_five_slides_needs_explicit_request(self):
        brief = self.brief()
        brief['slides'] = [
            {**brief['slides'][0], 'image_description': f'Original content-related object number {i}.'}
            for i in range(6)
        ]
        with self.assertRaisesRegex(ValueError, 'explicit user request'):
            prepare(brief)
        brief['more_slides_requested'] = True
        self.assertEqual(len(prepare(brief)['slides']), 6)
        brief['more_slides_requested'] = 'yes'
        with self.assertRaisesRegex(ValueError, 'must be a boolean'):
            prepare(brief)

    def test_content_only_count_gate_needs_no_design_reference(self):
        for count in (4, 5):
            validate_slide_count([{'headline': 'Draft content'} for _ in range(count)])
        with self.assertRaisesRegex(ValueError, 'including content-only drafts'):
            validate_slide_count([{'headline': 'Draft content'} for _ in range(7)])
        validate_slide_count([{'headline': 'Draft content'} for _ in range(7)], True)

    def test_board_without_panel_selection_is_rejected(self):
        spec = self.custom_spec()
        spec['reference_scope'] = 'style-board'
        brief = self.brief()
        brief.pop('style_id')
        brief['style_spec'] = spec
        with patch('prepare_plan._resolve_style', return_value=(spec, SAMPLE_REF, 'reg-house')):
            with self.assertRaisesRegex(ValueError, 'choose reference_panel'):
                prepare(brief)
            brief['slides'][0]['reference_panel'] = 'row 1, column 1: single object-led panel'
            result = prepare(brief)
        self.assertIn('row 1, column 1', result['slides'][0]['prompt'])

    def test_catalogued_specs_retain_full_visual_system(self):
        styles = json.loads((SKILL / 'references/styles.json').read_text(encoding='utf-8'))['styles']
        for style in styles:
            if 'style_spec_file' not in style:
                continue
            spec = json.loads((REPO / style['style_spec_file']).read_text(encoding='utf-8'))
            self.assertEqual(style['typography'], spec['typography'])
            self.assertEqual(style['output_palette'], spec['output_palette'])
            if style.get('reference_scope') == 'style-board':
                self.assertEqual(style['reference_panels'], spec['reference_panels'])
                self.assertEqual(style['carousel_system'], spec['carousel_system'])

    def test_unknown_style_and_wrong_canvas_rejected(self):
        with self.assertRaises(ValueError):
            prepare(self.brief('unknown'))
        brief = self.brief()
        brief['canvas']['width'] = 0
        with self.assertRaises(ValueError):
            prepare(brief)

    def test_reverse_engineered_inline_spec_and_external_mode(self):
        brief = {
            'style_spec': self.custom_spec(),
            'taste_mode': 'clean-room-external',
            'canvas': {'width': 1080, 'height': 1350},
            'slides': [{
                'headline': 'Tallybird Creator Workflow',
                'background': '#FEFEFE',
                'image_description': 'Overhead mechanical keyboard cutout on quiet paper.',
            }],
        }
        with self.assertRaisesRegex(ValueError, 'name_on_art'):
            prepare(brief)
        brief['slides'][0]['headline'] = 'Creator workflow'
        brief['caption'] = 'Tallybird pays automatically'
        with self.assertRaisesRegex(ValueError, 'Caption'):
            prepare(brief)
        brief['caption'] = 'Tallybird drafts reminders for your approval.'
        result = prepare(brief)
        self.assertEqual(result['style_id'], 'editorial-cutout')
        self.assertEqual(result['style_origin'], 'reverse-engineered')
        self.assertEqual(result['taste_mode'], 'clean-room-external')
        self.assertIn('External style-match mode', result['slides'][0]['prompt'])

    def test_reverse_engineered_spec_path_and_todo_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec_path = Path(tmp) / 'spec.json'
            spec = self.custom_spec()
            spec['prompt_dna'] = 'TODO: fill after visual inspection'
            spec_path.write_text(json.dumps(spec), encoding='utf-8')
            brief = {
                'style_spec_path': str(spec_path),
                'canvas': {'width': 1080, 'height': 1350},
                'slides': [{
                    'headline': 'Ship faster',
                    'background': '#FEFEFE',
                    'image_description': 'Studio lens cutout on white field.',
                }],
            }
            with self.assertRaises(ValueError):
                prepare(brief)

            spec['prompt_dna'] = 'Crisp editorial cutout with sharp directional shadow.'
            spec_path.write_text(json.dumps(spec), encoding='utf-8')
            result = prepare(brief)
            self.assertEqual(result['style_id'], 'editorial-cutout')

    def test_unregistered_design_or_replaced_reference_is_rejected(self):
        spec = self.custom_spec()
        spec['id'] = 'fresh-unregistered-direction'
        brief = self.brief()
        brief.pop('style_id')
        brief['style_spec'] = spec
        with self.assertRaisesRegex(ValueError, 'catalogued styles only'):
            prepare(brief)
        spec['id'] = 'editorial-cutout'
        spec['source']['reference_file'] = 'skills/reg/assets/design-references/05_jumbo-type.png'
        with self.assertRaisesRegex(ValueError, 'does not match'):
            prepare(brief)

    def test_registered_spec_cannot_replace_the_canonical_design_recipe(self):
        spec = self.custom_spec()
        spec['prompt_dna'] = 'Invent a completely different unrelated design.'
        brief = self.brief()
        brief.pop('style_id')
        brief['style_spec'] = spec
        result = prepare(brief)
        self.assertNotIn(spec['prompt_dna'], result['slides'][0]['prompt'])
        self.assertIn('REG catalogue design only', result['slides'][0]['prompt'])

    def test_multiple_style_selectors_rejected(self):
        brief = self.brief()
        brief['style_spec'] = self.custom_spec()
        with self.assertRaises(ValueError):
            prepare(brief)

    def test_reg_default_blocks_brand_name_on_art_text(self):
        brief = self.brief()
        brief['slides'][0]['headline'] = 'Tallybird Launch'
        with self.assertRaises(ValueError):
            prepare(brief)

    def test_canvas_defaults_to_4_5_and_blocks_unrequested_ratio(self):
        brief = self.brief()
        brief.pop('canvas')
        result = prepare(brief)
        self.assertEqual(result['requested_canvas'], {'width': 1080, 'height': 1350})
        self.assertIn('4:5 portrait (REG default)', result['slides'][0]['prompt'])

        square_brief = self.brief()
        square_brief['canvas'] = {'width': 1080, 'height': 1080}
        with self.assertRaises(ValueError):
            prepare(square_brief)

        square_brief['custom_size_requested'] = True
        allowed = prepare(square_brief)
        self.assertEqual(allowed['requested_canvas'], {'width': 1080, 'height': 1080})
        self.assertIn('explicitly requested custom size', allowed['slides'][0]['prompt'])

    def test_brand_lint_enforces_copy_and_restrained_brand_backgrounds(self):
        # Banned AI slop word
        bad_slop = self.brief()
        bad_slop['slides'][0]['headline'] = 'Unlock more brand deals'
        with self.assertRaises(ValueError):
            prepare(bad_slop)

        # Em-dash banned
        bad_dash = self.brief()
        bad_dash['slides'][0]['body'] = 'Net-60 — paid in March.'
        with self.assertRaises(ValueError):
            prepare(bad_dash)

        # Forbidden claim
        bad_claim = self.brief()
        bad_claim['slides'][0]['body'] = 'Includes automatic fraud detection.'
        with self.assertRaises(ValueError):
            prepare(bad_claim)

        # Subscription price banned
        bad_price = self.brief()
        bad_price['slides'][0]['body'] = 'Starts at ₹4,000/month.'
        with self.assertRaises(ValueError):
            prepare(bad_price)

        # Saturated orange is not a full-canvas field, for either content type.
        non_product = self.brief()
        non_product['slides'][0]['background'] = '#FF6B2C'
        with self.assertRaises(ValueError):
            prepare(non_product)

        product_post = self.brief()
        product_post['is_product_post'] = True
        product_post['pillar'] = 'tallybird-build'
        product_post['slides'][0]['background'] = '#FF6B2C'
        with self.assertRaises(ValueError):
            prepare(product_post)
        product_post['slides'][0]['background'] = '#F2D5C3'
        result = prepare(product_post)
        self.assertTrue(result['is_product_post'])
        self.assertIn('restrained accents or tints', result['slides'][0]['prompt'])
        self.assertIn('sample data', result['slides'][0]['prompt'])
        non_product['slides'][0]['background'] = '#F2D5C3'
        result = prepare(non_product)
        self.assertIn('Never use #FF6B2C as a full-canvas background', result['slides'][0]['prompt'])

    def test_brief_without_brand_rejected(self):
        brief = self.brief()
        with self.assertRaisesRegex(ValueError, 'brief.brand'):
            _prepare(brief, brands_dir=BRANDS)
        brief['brand'] = 'no-such-brand'
        with self.assertRaisesRegex(ValueError, 'brand setup'):
            _prepare(brief, brands_dir=BRANDS)

    def test_saas_rules_come_from_profile(self):
        brand_only = [
            {'headline': 'Includes fraud detection'},
            {'body': 'Starts at ₹4,000/month.'},
            {'headline': 'Tallybird launch'},
            {'background': '#FF6B2C'},
            {'background': '#F5D547'},
        ]
        universal = [{'headline': 'Unlock more deals'}, {'body': 'Net-60 — paid in March.'}]
        for change in brand_only + universal:
            with self.subTest(change=change):
                brief = self.brief()
                brief['slides'][0].update(change)
                with self.assertRaises(ValueError):
                    prepare(brief)
                cafe = dict(brief, brand='copper-kettle-cafe')
                if change in universal:
                    with self.assertRaises(ValueError):
                        prepare(cafe, brands_dir=EXAMPLE_BRANDS)
                elif 'body' in change:
                    with self.assertRaisesRegex(ValueError, 'owner_supplied_only'):
                        prepare(cafe, brands_dir=EXAMPLE_BRANDS)
                else:
                    self.assertEqual(prepare(cafe, brands_dir=EXAMPLE_BRANDS)['brand'], 'copper-kettle-cafe')

    def test_guardrails_follow_brand(self):
        saas = prepare(self.brief())['slides'][0]['prompt']
        self.assertIn('#FF6B2C', saas)
        self.assertIn('faces', saas)
        self.assertIn('Do not show the brand name', saas)
        cafe = prepare(dict(self.brief(), brand='copper-kettle-cafe'), brands_dir=EXAMPLE_BRANDS)['slides'][0]['prompt']
        self.assertNotIn('#FF6B2C', cafe)
        self.assertNotIn('Tallybird', cafe)
        self.assertIn('#C2673F', cafe)

    def make_brand(self, root: Path, **changes) -> Path:
        folder = root / 'TEST-BRAND'
        data = {'slug': 'test-brand', 'name': 'Test Brand', 'industry': 'other', 'one_liner': 'Test.',
                'audience': 'Testers', 'goal': 'Testing', 'cta': 'Try it'}
        data.update(changes)
        (folder / 'Brand/style-library').mkdir(parents=True)
        (folder / 'brand.json').write_text(json.dumps(data), encoding='utf-8')
        return folder

    def test_brand_catalogue_merge_and_clash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = self.make_brand(root)
            shutil.copy(SAMPLE_REF, folder / 'Brand/style-library/own.png')
            entry = {'id': 'test-brand-own', 'name': 'Own style', 'reference_file': 'Brand/style-library/own.png',
                     'image_policy': 'required', 'composition': 'Top headline, lower object.',
                     'prompt_dna': 'Clean paper with one object.', 'do_not_copy': 'No source text.'}
            styles_path = folder / 'Brand/styles.json'
            styles_path.write_text(json.dumps({'styles': [entry]}), encoding='utf-8')
            brief = dict(self.brief('test-brand-own'), brand='test-brand')
            plan = prepare(brief, brands_dir=root)
            self.assertTrue(plan['slides'][0]['referenced_image_paths'][0].endswith('own.png'))

            shutil.copy(SAMPLE_REF, folder / 'outside.png')
            styles_path.write_text(json.dumps({'styles': [dict(entry, reference_file='outside.png')]}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'style-library'):
                prepare(brief, brands_dir=root)

            styles_path.write_text(json.dumps({'styles': [dict(entry, id='editorial-cutout')]}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'editorial-cutout'):
                prepare(dict(self.brief(), brand='test-brand'), brands_dir=root)

    def brand_spec(self, folder: Path, style_id='test-brand-cutout') -> Path:
        shutil.copy(SAMPLE_REF, folder / 'Brand/style-library/cutout.png')
        spec = self.custom_spec(reference_file='cutout.png')
        spec['id'] = style_id
        spec_path = folder / 'Brand/style-library/cutout.spec.json'
        spec_path.write_text(json.dumps(spec), encoding='utf-8')
        return spec_path

    def test_promote_into_brand_catalogue(self):
        from brand import load_brand
        shared = (SKILL / 'references/styles.json').read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = self.make_brand(root)
            brand = load_brand('test-brand', root)
            entry = promote_style(self.brand_spec(folder), brand=brand)
            self.assertEqual(entry['reference_file'], 'Brand/style-library/cutout.png')
            saved = json.loads((folder / 'Brand/styles.json').read_text(encoding='utf-8'))
            self.assertEqual([s['id'] for s in saved['styles']], ['test-brand-cutout'])
            plan = prepare(dict(self.brief('test-brand-cutout'), brand='test-brand'), brands_dir=root)
            self.assertTrue(plan['slides'][0]['referenced_image_paths'][0].endswith('cutout.png'))
            with self.assertRaisesRegex(ValueError, 'already'):
                promote_style(self.brand_spec(folder), brand=brand)
            outside = folder / 'Research'
            outside.mkdir(exist_ok=True)
            spec = self.custom_spec(reference_file=str(SAMPLE_REF))
            spec['id'] = 'test-brand-outside'
            (outside / 'outside.spec.json').write_text(json.dumps(spec), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'style-library'):
                promote_style(outside / 'outside.spec.json', brand=brand)
        self.assertEqual((SKILL / 'references/styles.json').read_bytes(), shared)

    def test_brand_promote_rejects_shared_id(self):
        from brand import load_brand
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = self.make_brand(root)
            with self.assertRaisesRegex(ValueError, 'editorial-cutout'):
                promote_style(self.brand_spec(folder, 'editorial-cutout'), brand=load_brand('test-brand', root))
            self.assertFalse((folder / 'Brand/styles.json').exists())

    def test_brand_default_canvas(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_brand(root, default_canvas={'width': 1080, 'height': 1080})
            brief = dict(self.brief(), brand='test-brand')
            brief.pop('canvas')
            plan = prepare(brief, brands_dir=root)
            self.assertEqual(plan['requested_canvas'], {'width': 1080, 'height': 1080})
            self.assertIn("brand's default size", plan['slides'][0]['prompt'])
            brief['canvas'] = {'width': 1080, 'height': 1350}
            with self.assertRaises(ValueError):
                prepare(brief, brands_dir=root)

    def test_stale_notes_reported_in_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = self.make_brand(root)
            (folder / 'Strategy').mkdir()
            (folder / 'Strategy/rejected-and-preferences.md').write_text('no yellow', encoding='utf-8')
            old = time.time() - 100
            os.utime(folder / 'brand.json', (old, old))
            plan = prepare(dict(self.brief(), brand='test-brand'), brands_dir=root)
            self.assertEqual(len(plan['brand_notes_warnings']), 1)
            self.assertIn('rejected-and-preferences', plan['brand_notes_warnings'][0])
            os.utime(folder / 'brand.json')
            self.assertEqual(prepare(dict(self.brief(), brand='test-brand'), brands_dir=root)['brand_notes_warnings'], [])

    def test_source_attribution_stays_off_artwork_in_both_modes(self):
        for mode in ('reg-default', 'clean-room-external'):
            for footer in ('Source: FTC', 'Sources: research report', 'References: report link', 'From: research report', 'Not legal advice', 'Not legal or tax advice', 'Not tax advice'):
                brief = self.brief()
                brief['taste_mode'] = mode
                brief['slides'][0]['body'] = footer
                with self.assertRaisesRegex(ValueError, 'never on artwork'):
                    prepare(brief)
        brief = self.brief()
        result = prepare(brief)
        self.assertIn('No legal or tax disclaimers, source or reference names', result['slides'][0]['prompt'])


class AnalyzerAndCatalogueTests(unittest.TestCase):
    def test_analyze_and_compare_synthetic_images(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref_path = Path(tmp) / 'ref.png'
            gen_path = Path(tmp) / 'gen.png'
            Image.new('RGB', (100, 125), (254, 254, 254)).save(ref_path)
            Image.new('RGB', (200, 250), (250, 250, 250)).save(gen_path)

            analysis = analyze_image(ref_path)
            self.assertEqual(analysis['dimensions'], [100, 125])
            self.assertEqual(analysis['aspect_ratio']['exact_ratio'], '4:5')
            self.assertEqual(analysis['luminance']['field_tone'], 'light')
            self.assertEqual(len(analysis['spatial_grid_3x3']), 9)

            diff = compare_images(ref_path, gen_path)
            self.assertTrue(diff['comparison']['aspect_ratio_match'])
            self.assertEqual(diff['comparison']['aspect_ratio_delta'], 0.0)

    def test_scaffold_and_cli_prepare_round_trip(self):
        self.assertTrue(SAMPLE_REF.is_file())
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            spec_path = tmp_dir / 'scaffold.json'
            subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / 'analyze_reference.py'),
                    str(SAMPLE_REF),
                    '--scaffold', str(spec_path),
                    '--id', 'editorial-cutout',
                    '--name', 'CLI Style',
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            spec = json.loads(spec_path.read_text(encoding='utf-8'))
            self.assertEqual(spec['observed_evidence']['dimensions'], [622, 745])
            self.assertIn('TODO:', spec['prompt_dna'])

            # Complete all TODO fields, then run prepare_plan.py via CLI.
            spec['observed_evidence']['visual_hierarchy'] = 'Top-left headline, lower-right cutout.'
            spec['observed_evidence']['medium_and_texture'] = 'Matte white paper with crisp photo cutout.'
            spec['image_kinds'] = ['isolated object cutout']
            spec['composition'] = 'Upper-left title with diagonal lower-right object.'
            spec['typography']['headline_anatomy'] = 'Heavy geometric sans.'
            spec['typography']['supporting_copy'] = 'Light grey sans.'
            spec['palette']['text_role'] = 'Near-black ink'
            spec['palette']['accent_role'] = 'Single warm-red accent'
            spec['prompt_dna'] = 'Minimalist editorial layout with bold sans headline and cutout.'
            spec['do_not_copy'] = 'No source person, book, headline or browser arrow.'
            spec_path.write_text(json.dumps(spec, indent=2), encoding='utf-8')

            brief_path = tmp_dir / 'brief.json'
            prompts_path = tmp_dir / 'prompts.json'
            brief_path.write_text(json.dumps({
                'brand': 'tallybird',
                'style_spec_path': 'scaffold.json',
                'canvas': {'width': 1080, 'height': 1350},
                'slides': [{
                    'headline': 'Clean CLI test',
                    'background': '#FEFEFE',
                    'image_description': 'Isolated studio headphones cutout.',
                }],
            }), encoding='utf-8')
            subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / 'prepare_plan.py'), str(brief_path), '--out', str(prompts_path),
                 '--brands-dir', str(BRANDS)],
                check=True,
                capture_output=True,
                text=True,
            )
            prompts = json.loads(prompts_path.read_text(encoding='utf-8'))
            self.assertEqual(prompts['style_id'], 'editorial-cutout')
            self.assertEqual(prompts['style_origin'], 'reverse-engineered')

    def test_promote_style_into_catalogue_and_reject_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            styles_copy = tmp_dir / 'styles.json'
            sources_copy = tmp_dir / 'sources.json'
            schema_copy = tmp_dir / 'brief-schema.json'
            styles_copy.write_text((SKILL / 'references/styles.json').read_text(encoding='utf-8'), encoding='utf-8')
            sources_copy.write_text((SKILL / 'references/sources.json').read_text(encoding='utf-8'), encoding='utf-8')
            schema_copy.write_text((SKILL / 'references/brief-schema.json').read_text(encoding='utf-8'), encoding='utf-8')

            spec_path = SKILL / 'references/examples/reverse-engineered-spec.example.json'
            entry = promote_style(spec_path, styles_path=styles_copy, sources_path=sources_copy, schema_path=schema_copy)
            self.assertEqual(entry['id'], 'example-reverse-engineered-style')

            updated_styles = json.loads(styles_copy.read_text(encoding='utf-8'))
            original_count = len(json.loads((SKILL / 'references/styles.json').read_text(encoding='utf-8'))['styles'])
            self.assertEqual(len(updated_styles['styles']), original_count + 1)
            updated_schema = json.loads(schema_copy.read_text(encoding='utf-8'))
            self.assertIn('example-reverse-engineered-style', updated_schema['properties']['style_id']['enum'])

            with self.assertRaises(ValueError):
                promote_style(spec_path, styles_path=styles_copy, sources_path=sources_copy, schema_path=schema_copy)

    def test_brand_creative_freedom_original_photo_and_crop_photo(self):
        from brand import load_brand
        from post_folders import crop_photo, new_post

        brief = {
            'style_id': 'editorial-cutout',
            'canvas': {'width': 1080, 'height': 1350},
            'slides': [{
                'headline': 'Internal check',
                'background': '#FEFEFE',
                'image_description': 'A distinct original creator microphone cutout.',
            }],
        }
        plan = prepare(brief)
        self.assertIn('brand-adapted', plan['slides'][0]['prompt'])
        self.assertIn('freedom to adapt composition', plan['slides'][0]['prompt'])

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / 'COPPER-KETTLE-CAFE'
            shutil.copytree(BRANDS / 'COPPER-KETTLE-CAFE', folder)
            brand = load_brand('copper-kettle-cafe', root)
            src = folder / 'Research/media/sample-dish.jpg'
            src.parent.mkdir(parents=True, exist_ok=True)
            Image.new('RGB', (1600, 900), (140, 90, 50)).save(src)
            post = new_post(brand, 'Clean Dish Photo')
            cropped_v1 = crop_photo(brand, post.name, Path('Research/media/sample-dish.jpg'))
            self.assertEqual(cropped_v1.name, 'slide-01-v1.png')
            with Image.open(cropped_v1) as im:
                self.assertEqual(im.size, (1080, 1350))
            photo_plan = prepare({
                'brand': 'copper-kettle-cafe',
                'style_id': 'editorial-cutout',
                'slides': [{
                    'original_photo': True,
                    'image_source': 'Research/media/sample-dish.jpg',
                    'headline': '',
                    'background': '#F3EBDD',
                }],
            }, base_dir=post, brands_dir=root)
            self.assertEqual(len(photo_plan['slides']), 1)


if __name__ == '__main__':
    unittest.main()
