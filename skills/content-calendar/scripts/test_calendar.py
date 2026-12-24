from datetime import date
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parent
SKILL = SCRIPTS.parent
REPO = SKILL.parents[1]
EXAMPLES = REPO / 'examples/BRANDS'

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
if str(REPO / 'skills/reg/scripts') not in sys.path:
    sys.path.insert(0, str(REPO / 'skills/reg/scripts'))

from brand import load_brand
from content_calendar import build_schedule, format_markdown, grid_choices_for, schedule_status, write_schedule_files
from grid_preview import render_grid_preview


class ContentCalendarTests(unittest.TestCase):
    def test_weekly_schedule_projects_feed_roles_and_pillars(self):
        brand = load_brand('copper-kettle-cafe', EXAMPLES)
        sched = build_schedule(brand, 'weekly', start=date(2026, 12, 21))
        self.assertEqual(sched['cadence'], 'weekly')
        self.assertEqual(sched['total_posts'], 5)
        self.assertEqual(len(sched['entries']), 5)
        self.assertEqual(sched['entries'][0]['date'], '2026-12-21')
        self.assertEqual(sched['entries'][-1]['date'], '2026-12-27')
        self.assertEqual([e['format'] for e in sched['entries'][:4]], ['carousel', 'single', 'carousel', 'single'])
        self.assertIn('cafe', sched['timing_research_focus'].lower())
        self.assertEqual(sched['frequency_guide']['weekly_posts'], 5)
        self.assertTrue(all(e.get('suggested_time') for e in sched['entries']))
        self.assertEqual(sched['format_mix'], {'carousel': 3, 'single': 2})
        self.assertGreater(sched['format_mix']['single'], 0)
        self.assertGreater(sched['format_mix']['carousel'], 0)

    def test_monthly_and_daily_schedules(self):
        brand = load_brand('tallybird', EXAMPLES)
        monthly = build_schedule(brand, 'monthly', start=date(2026, 12, 1))
        self.assertEqual(monthly['total_posts'], 12)
        self.assertEqual(monthly['start_date'], '2026-12-01')
        self.assertEqual(monthly['end_date'], '2026-12-28')

        daily = build_schedule(brand, 'daily', start=date(2026, 12, 20))
        self.assertEqual(daily['total_posts'], 1)
        self.assertEqual(len(daily['entries']), 1)

    def test_frequency_cli_and_custom_profile_override(self):
        cafe_freq = subprocess.run(
            [sys.executable, str(SCRIPTS / 'content_calendar.py'), 'frequency', 'copper-kettle-cafe', '--brands-dir', str(EXAMPLES), '--json'],
            capture_output=True, text=True, encoding='utf-8',
        )
        self.assertEqual(cafe_freq.returncode, 0, cafe_freq.stderr)
        cafe_payload = json.loads(cafe_freq.stdout)
        self.assertEqual((cafe_payload['weekly_posts'], cafe_payload['monthly_posts']), (5, 20))

        saas = dict(load_brand('tallybird', EXAMPLES))
        saas_wk = build_schedule(saas, 'weekly', start=date(2026, 12, 21))
        self.assertEqual(saas_wk['total_posts'], 3)
        saas['posting_frequency'] = {'weekly_posts': 4, 'monthly_posts': 15}
        saas_custom = build_schedule(saas, 'weekly', start=date(2026, 12, 21))
        self.assertEqual(saas_custom['frequency_guide']['source'], 'brand-profile')
        self.assertEqual(saas_custom['total_posts'], 4)

    def test_avoid_full_canvas_accent_switches_recommendation_to_text_role(self):
        brand = load_brand('copper-kettle-cafe', EXAMPLES)
        brand = dict(brand)
        brand['palette'] = dict(brand['palette'], avoid_full_canvas=['#C2673F'])
        brand['feed_theme'] = {
            'platform': 'instagram',
            'colours': 4,
            'pattern': 'soft-rotation',
            'roles': {'L': '#F3EBDD', 'D': '#3B2A20', 'A': '#C2673F', 'S': '#A8B59A'},
            'accent_max_per_3': 1,
        }
        sched = build_schedule(brand, 'weekly', start=date(2026, 12, 21), posts=7, visual_mix='graphic-only')
        accent_slots = [e for e in sched['entries'] if e['feed_role'] == 'A']
        self.assertTrue(accent_slots)
        for slot in accent_slots:
            self.assertTrue(slot['avoid_full_canvas'])
            self.assertTrue(slot['feed_override'])
            self.assertEqual(slot['effective_feed_role'], 'T')
            self.assertEqual(slot['recommended_background'], '#F3EBDD')

    def test_visual_mix_defaults_and_original_photo_role(self):
        cafe = dict(load_brand('copper-kettle-cafe', EXAMPLES))
        cafe['feed_theme'] = {
            'platform': 'instagram',
            'colours': 3,
            'pattern': 'soft-rotation',
            'roles': {'L': '#F3EBDD', 'D': '#3B2A20', 'A': '#C2673F'},
            'accent_max_per_3': 1,
        }
        saas = load_brand('tallybird', EXAMPLES)
        cafe_sched = build_schedule(cafe, 'weekly', start=date(2026, 12, 21))
        saas_sched = build_schedule(saas, 'monthly', start=date(2026, 12, 21))
        self.assertEqual(cafe_sched['visual_mix_mode'], 'alternating')
        self.assertEqual(saas_sched['visual_mix_mode'], 'graphic-led')
        self.assertEqual([e['visual_type'] for e in cafe_sched['entries'][:4]],
                         ['graphic', 'original-photo', 'original-photo', 'graphic'])
        self.assertEqual([e['visual_type'] for e in saas_sched['entries'][:4]],
                         ['graphic', 'graphic', 'graphic', 'original-photo'])
        photo_single = cafe_sched['entries'][1]
        photo_carousel = cafe_sched['entries'][2]
        self.assertEqual(photo_single['effective_feed_role'], 'I')
        self.assertTrue(photo_single['feed_override'])
        self.assertEqual((photo_carousel['format'], photo_carousel['visual_type'], photo_carousel['effective_feed_role']),
                         ('carousel', 'original-photo', 'I'))
        self.assertIn('creative_freedom', cafe_sched['entries'][0])
        from grid_preview import tile_caption
        self.assertIn('Photo • I', tile_caption(photo_single, 2))
        self.assertIn('Photo Carousel • I', tile_caption(photo_carousel, 3))

    def test_cli_cadence_and_markdown_output(self):
        run = subprocess.run([sys.executable, str(SCRIPTS / 'content_calendar.py'), 'cadence'],
                             capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(run.returncode, 0, run.stderr)
        payload = json.loads(run.stdout)
        self.assertIn('Monthly', run.stdout)
        self.assertIn('Weekly', run.stdout)
        self.assertIn('Daily', run.stdout)
        self.assertEqual(len(payload['options']), 3)

        brand = load_brand('copper-kettle-cafe', EXAMPLES)
        md = format_markdown(build_schedule(brand, 'weekly', start=date(2026, 12, 21)))
        self.assertIn('Copper Kettle Cafe — Weekly Content Calendar', md)

    def test_calendar_skill_links_and_timing_research_present(self):
        self.assertTrue((SKILL / 'references/timing-and-date-research.md').is_file())
        self.assertTrue((SKILL / 'references/trend-and-news-research.md').is_file())
        self.assertTrue((SKILL / 'references/analytics-feedback.md').is_file())
        self.assertTrue((SKILL / 'references/templates/instagram-insights.md').is_file())
        link_re = re.compile(r'\]\(([^)\s]+)\)')
        broken = []
        for path in SKILL.rglob('*.md'):
            for target in link_re.findall(path.read_text(encoding='utf-8')):
                if re.match(r'[a-z]+:', target) or target.startswith('#'):
                    continue
                target_file = target.split('#')[0]
                if target_file and not (path.parent / target_file).exists():
                    broken.append(f'{path.relative_to(SKILL)} -> {target}')
        self.assertEqual(broken, [], '\n'.join(broken))

    def test_no_brand_data_in_content_calendar_skill(self):
        from test_repo_hygiene import brand_markers
        markers = brand_markers()
        hits = []
        for path in SKILL.rglob('*'):
            if not path.is_file() or path.name.startswith('test_') or '__pycache__' in path.parts:
                continue
            for n, line in enumerate(path.read_text(encoding='utf-8', errors='ignore').splitlines(), 1):
                if markers.search(line):
                    hits.append(f'{path.relative_to(SKILL)}:{n}: {line.strip()[:80]}')
        self.assertEqual(hits, [], '\n'.join(hits[:40]))

    def test_grid_choices_and_pattern_override(self):
        brand = load_brand('copper-kettle-cafe', EXAMPLES)
        brand = dict(brand)
        brand['feed_theme'] = {
            'platform': 'instagram',
            'colours': 3,
            'pattern': 'soft-rotation',
            'roles': {'L': '#F3EBDD', 'D': '#3B2A20', 'A': '#C2673F'},
            'accent_max_per_3': 1,
        }
        choices = grid_choices_for(brand)
        self.assertIn('Which Instagram grid pattern', choices['question'])
        self.assertEqual(choices['current_pattern'], 'soft-rotation')
        self.assertTrue(any(o['id'] == 'checkerboard' for o in choices['options']))

        checker = build_schedule(brand, 'weekly', start=date(2026, 12, 21), pattern='checkerboard')
        self.assertEqual(checker['feed_pattern'], 'checkerboard')
        self.assertEqual([e['feed_role'] for e in checker['entries'][:4]], ['L', 'D', 'L', 'D'])

    def test_write_status_and_grid_preview(self):
        with tempfile.TemporaryDirectory() as tmp:
            from PIL import Image
            brand_copy = Path(tmp) / 'COPPER-KETTLE-CAFE'
            shutil.copytree(EXAMPLES / 'COPPER-KETTLE-CAFE', brand_copy)
            brand = load_brand('copper-kettle-cafe', Path(tmp))
            sched = build_schedule(brand, 'weekly', start=date(2026, 12, 21))
            md_path, json_path = write_schedule_files(brand, sched)
            self.assertTrue(md_path.is_file())
            self.assertTrue(json_path.is_file())
            data = json.loads(json_path.read_text(encoding='utf-8'))
            data['entries'][0]['post_folder'] = 'sample-post'
            json_path.write_text(json.dumps(data), encoding='utf-8')
            post_dir = brand_copy / 'Building/sample-post'
            post_dir.mkdir(parents=True)
            Image.new('RGB', (1080, 1350), (22, 76, 62)).save(post_dir / 'slide-01-v1.png')
            Image.new('RGB', (1080, 1350), (22, 76, 62)).save(post_dir / 'slide-01-v2.png')
            stat = schedule_status(brand, json_path)
            self.assertEqual(stat['posts'][0]['pngs'], 1)
            self.assertEqual(stat['posts'][0]['state'], 'partial-artwork')
            grid_out = render_grid_preview(brand, data['entries'], brand_copy / 'Brand/feed/grid-preview.jpg')
            self.assertTrue(grid_out.is_file())
            with Image.open(grid_out) as im:
                self.assertEqual(im.format, 'JPEG')

        content_rhythm = build_schedule(brand, 'weekly', start=date(2026, 12, 21), pattern='content-rhythm')
        self.assertTrue(all(e['recommended_background'] for e in content_rhythm['entries']))

    def test_include_reels_mix_and_cover_preview(self):
        with tempfile.TemporaryDirectory() as tmp:
            import shutil
            from PIL import Image
            brand_copy = Path(tmp) / 'COPPER-KETTLE-CAFE'
            shutil.copytree(EXAMPLES / 'COPPER-KETTLE-CAFE', brand_copy)
            brand = load_brand('copper-kettle-cafe', Path(tmp))
            sched = build_schedule(brand, 'weekly', start=date(2026, 12, 21), include_reels=True)
            self.assertEqual([e['format'] for e in sched['entries'][:3]], ['carousel', 'single', 'reel'])
            self.assertGreater(sched['format_mix']['reel'], 0)
            self.assertIn('reel_research_focus', sched)
            self.assertFalse(sched['local_footage_detected'])
            reel_slots = [e for e in sched['entries'] if e['format'] == 'reel']
            self.assertTrue(all(e.get('video_style') and e.get('reel_mode') for e in reel_slots))
            self.assertIn('Reel research focus', format_markdown(sched))

            # With local video clips present, cafe defaults to clean-footage-cut + footage-edit on first Reel
            raw_dir = brand_copy / 'Research/media/raw-footages'
            raw_dir.mkdir(parents=True, exist_ok=True)
            (raw_dir / 'pour.mp4').write_bytes(b'ftyp')
            sched_vid = build_schedule(brand, 'weekly', start=date(2026, 12, 21), include_reels=True)
            self.assertTrue(sched_vid['local_footage_detected'])
            first_reel = next(e for e in sched_vid['entries'] if e['format'] == 'reel')
            self.assertEqual(first_reel['video_style'], 'clean-footage-cut')
            self.assertEqual(first_reel['reel_mode'], 'footage-edit')
            self.assertEqual(first_reel['visual_type'], 'original-footage')

            saas_sched = build_schedule(load_brand('tallybird', EXAMPLES), 'weekly', start=date(2026, 12, 21), include_reels=True)
            saas_reel = next(e for e in saas_sched['entries'] if e['format'] == 'reel')
            self.assertEqual(saas_reel['video_style'], 'blur-whip-essay')
            self.assertEqual(saas_reel['reel_mode'], 'code-motion')

            sched['entries'][2]['post_folder'] = 'sample-reel'
            reel_dir = brand_copy / 'Building/sample-reel'
            reel_dir.mkdir(parents=True)
            Image.new('RGB', (1080, 1350), (22, 76, 62)).save(reel_dir / 'cover-v1.png')
            grid_out = render_grid_preview(brand, sched['entries'], brand_copy / 'Brand/feed/reel-grid.jpg')
            self.assertTrue(grid_out.is_file())


class WholeWeekTests(unittest.TestCase):
    """Plan a week, start every post and prepare it, the way SKILL.md describes."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.brands = Path(tmp.name) / 'BRANDS'
        roles = {'copper-kettle-cafe': {'L': '#F3EBDD', 'D': '#3B2A20', 'A': '#C2673F'},
                 'tallybird': {'L': '#F7F5F0', 'D': '#1B1F2A', 'A': '#FF6B2C'}}
        for slug, hexes in roles.items():
            folder = self.brands / slug.upper()
            shutil.copytree(EXAMPLES / slug.upper(), folder)
            profile = json.loads((folder / 'brand.json').read_text(encoding='utf-8'))
            profile['feed_theme'] = {'platform': 'instagram', 'colours': 3, 'pattern': 'soft-rotation',
                                     'roles': hexes, 'accent_max_per_3': 1}
            (folder / 'brand.json').write_text(json.dumps(profile), encoding='utf-8')

    def cli(self, *args, script=None):
        return subprocess.run([sys.executable, str(script or SCRIPTS / 'content_calendar.py'), *args,
                               '--brands-dir', str(self.brands)], capture_output=True, text=True, encoding='utf-8')

    def write_week(self, slug='copper-kettle-cafe', *extra):
        return self.cli('schedule', slug, '--cadence', 'weekly', '--start', '2027-01-04', '--write', *extra)

    def test_every_post_of_a_week_can_be_prepared_before_any_is_approved(self):
        from prepare_plan import prepare
        for slug in ('copper-kettle-cafe', 'tallybird'):
            self.assertEqual(self.write_week(slug).returncode, 0)
            brand = load_brand(slug, self.brands)
            initial = json.loads((brand['_dir'] / 'Strategy/weekly-schedule-2027-01-04.json').read_text(encoding='utf-8'))
            for slot in range(1, initial['total_posts'] + 1):
                run = self.cli('new-post', slug, str(slot), f'Plain topic {slot}')
                self.assertEqual(run.returncode, 0, run.stderr)
            schedule = json.loads((brand['_dir'] / 'Strategy/weekly-schedule-2027-01-04.json').read_text(encoding='utf-8'))
            for e in schedule['entries']:
                with self.subTest(brand=slug, slot=e['slot']):
                    self.assertEqual(e['post_folder'], f"plain-topic-{e['slot']}")
                    folder = brand['_dir'] / 'Building' / e['post_folder']
                    plan = prepare({'brand': slug, 'style_id': e['suggested_style'], 'feed_role': e['effective_feed_role'],
                                    'slides': [{'headline': 'A plain line', 'background': e['recommended_background'],
                                                'image_description': 'A plain object.'}]},
                                   base_dir=folder, brands_dir=self.brands)
                    self.assertEqual(plan['feed_role'], e['effective_feed_role'])

    def test_new_post_links_status_preview_and_markdown(self):
        from PIL import Image
        self.write_week()
        brand = load_brand('copper-kettle-cafe', self.brands)
        self.cli('new-post', 'copper-kettle-cafe', '2', 'Winter soup menu')
        rows = schedule_status(brand)['posts']
        self.assertEqual((rows[1]['post_folder'], rows[1]['state']), ('winter-soup-menu', 'needs-brief'))
        md = (brand['_dir'] / 'Strategy/weekly-content-calendar-2027-01-04.md').read_text(encoding='utf-8')
        self.assertIn('`Building/winter-soup-menu/`', md)
        folder = brand['_dir'] / 'Building/winter-soup-menu'
        (folder / 'brief.json').write_text('{}', encoding='utf-8')
        self.assertEqual(schedule_status(brand)['posts'][1]['state'], 'brief-ready')
        Image.new('RGB', (1080, 1350), (10, 200, 10)).save(folder / 'slide-01-v1.png')
        self.assertEqual(schedule_status(brand)['posts'][1]['state'], 'artwork-ready')
        run = self.cli('copper-kettle-cafe', script=SCRIPTS / 'grid_preview.py')
        self.assertEqual(run.returncode, 0, run.stderr)
        with Image.open(brand['_dir'] / 'Brand/feed/grid-preview.jpg') as im:
            # Slot 2 of 5, newest first: row 0 = (5,4,3), row 1 = (2,1) -> left tile of second row.
            pixel = im.convert('RGB').getpixel((180, 680))
        assert isinstance(pixel, tuple)
        r, g, b = pixel[:3]
        self.assertTrue(g > 150 and r < 60 and b < 60, (r, g, b))

    def test_new_post_keeps_notes_and_refuses_a_used_or_missing_slot(self):
        self.write_week()
        md = self.brands / 'COPPER-KETTLE-CAFE/Strategy/weekly-content-calendar-2027-01-04.md'
        md.write_text(md.read_text(encoding='utf-8') + '\n## Day notes\nOwner wants soup on Tuesday.\n', encoding='utf-8')
        self.assertEqual(self.cli('new-post', 'copper-kettle-cafe', '2', 'Soup').returncode, 0)
        self.assertIn('Owner wants soup on Tuesday.', md.read_text(encoding='utf-8'))
        again = self.cli('new-post', 'copper-kettle-cafe', '2', 'Other')
        self.assertEqual(again.returncode, 2)
        self.assertIn('soup', again.stderr)
        self.assertFalse((self.brands / 'COPPER-KETTLE-CAFE/Building/other').exists())
        missing = self.cli('new-post', 'copper-kettle-cafe', '9', 'Other')
        self.assertEqual(missing.returncode, 2)
        self.assertIn('slot 9', missing.stderr)

    def test_write_never_replaces_a_saved_calendar_silently(self):
        self.write_week()
        self.cli('new-post', 'copper-kettle-cafe', '1', 'Soup')
        path = self.brands / 'COPPER-KETTLE-CAFE/Strategy/weekly-schedule-2027-01-04.json'
        before = path.read_text(encoding='utf-8')
        run = self.write_week()
        self.assertEqual(run.returncode, 2)
        self.assertIn('--replace', run.stderr)
        self.assertEqual(path.read_text(encoding='utf-8'), before)
        self.assertEqual(self.write_week('copper-kettle-cafe', '--replace').returncode, 0)
        self.assertNotEqual(path.read_text(encoding='utf-8'), before)

    def test_status_and_preview_open_the_newest_plan(self):
        self.write_week()
        self.cli('schedule', 'copper-kettle-cafe', '--cadence', 'monthly', '--start', '2027-02-01', '--write')
        self.assertIn('monthly-schedule-2027-02-01.json', self.cli('status', 'copper-kettle-cafe').stdout)
        self.assertIn('(20 tiles)', self.cli('copper-kettle-cafe', script=SCRIPTS / 'grid_preview.py').stdout)

    def test_installed_side_by_side_works_from_any_workspace(self):
        root = Path(self.brands).parent / 'agent-skills'
        ignore = shutil.ignore_patterns('node_modules', '__pycache__', 'assets')
        for name in ('reg', 'content-calendar'):
            shutil.copytree(REPO / 'skills' / name, root / name, ignore=ignore)
        run = self.cli('grids', 'copper-kettle-cafe', script=root / 'content-calendar/scripts/content_calendar.py')
        self.assertEqual(run.returncode, 0, run.stderr)
        shutil.rmtree(root / 'reg')
        run = self.cli('grids', 'copper-kettle-cafe', script=root / 'content-calendar/scripts/content_calendar.py')
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('Install the reg skill next to content-calendar', run.stderr)

    def test_docs_match_an_installed_skill(self):
        for path in [*SKILL.rglob('*.md'), *SKILL.rglob('*.yaml')]:
            with self.subTest(file=path.name):
                self.assertNotRegex(path.read_text(encoding='utf-8'), r'python skills/|`skills/')
        readme = (REPO / 'README.md').read_text(encoding='utf-8')
        for host in ('.codex', '.claude'):
            self.assertIn(f'$HOME/{host}/skills/content-calendar', readme)
        reg = (REPO / 'skills/reg/SKILL.md').read_text(encoding='utf-8')
        self.assertIn('Never ask it for a single post', reg)
        self.assertNotIn('Artwork comes only from the built-in image generator', reg)
        self.assertNotIn('if not specified', (REPO / 'skills/reg/agents/openai.yaml').read_text(encoding='utf-8'))

    def test_photo_slot_goes_from_calendar_to_approval(self):
        from PIL import Image
        from post_folders import approve_post, crop_photo
        from prepare_plan import prepare
        brand = load_brand('tallybird', self.brands)
        write_schedule_files(brand, build_schedule(brand, 'weekly', start=date(2027, 1, 4), visual_mix='alternating'))
        out = subprocess.run([sys.executable, str(SCRIPTS / 'content_calendar.py'), 'new-post', 'tallybird', '2', 'Desk photo',
                              '--brands-dir', str(self.brands)], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn('feed_role: I', out.stdout)
        self.assertIn('crop-photo', out.stdout)

        source = brand['_dir'] / 'Research/media/desk.jpg'
        source.parent.mkdir(parents=True, exist_ok=True)
        Image.new('RGB', (1600, 1200), (90, 120, 140)).save(source)
        post = brand['_dir'] / 'Building/desk-photo'
        slide = {'original_photo': True, 'image_source': 'Research/media/desk.jpg'}
        brief = {'brand': 'tallybird', 'feed_role': 'I', 'slides': [slide]}
        plan = prepare(brief, base_dir=post, brands_dir=self.brands)
        self.assertEqual(plan['style_id'], 'original-photo')
        self.assertNotIn('ImageGen', json.dumps(plan))
        self.assertIn('crop-photo tallybird desk-photo', plan['slides'][0]['command'])
        with self.assertRaisesRegex(ValueError, 'missing.jpg'):
            prepare({**brief, 'slides': [{**slide, 'image_source': 'Research/media/missing.jpg'}]}, base_dir=post, brands_dir=self.brands)

        (post / 'plan.json').write_text(json.dumps(plan), encoding='utf-8')
        crop_photo(brand, 'desk-photo', Path(slide['image_source']))
        self.assertTrue((approve_post(brand, 'desk-photo') / 'slide-01.png').is_file())
        log = json.loads((brand['_dir'] / 'Output/feed-log.json').read_text(encoding='utf-8'))
        self.assertEqual((log[-1]['role'], log[-1]['style_id']), ('I', 'original-photo'))

    def test_photo_slide_in_a_carousel_is_cropped_not_generated(self):
        from PIL import Image
        from prepare_plan import prepare
        brand = load_brand('copper-kettle-cafe', self.brands)
        source = brand['_dir'] / 'Research/media/cup.jpg'
        source.parent.mkdir(parents=True, exist_ok=True)
        Image.new('RGB', (1600, 1200), (90, 60, 40)).save(source)
        entry = build_schedule(brand, 'weekly', start=date(2027, 1, 4))['entries'][0]
        plan = prepare({'brand': 'copper-kettle-cafe', 'style_id': entry['suggested_style'], 'feed_role': entry['effective_feed_role'],
                        'feed_override': True, 'slides': [
            {'original_photo': True, 'image_source': 'Research/media/cup.jpg', 'background': entry['recommended_background'] or '#F3EBDD'},
            {'headline': 'Slow brewed each morning', 'background': '#F3EBDD', 'image_description': 'A kettle on a wooden counter.'},
        ]}, brands_dir=self.brands)
        self.assertEqual([s['tool'] for s in plan['slides']], ['post_folders.py crop-photo', 'built-in ImageGen'])

    def test_every_topic_gets_both_formats_and_styles_vary(self):
        for slug in ('tallybird', 'copper-kettle-cafe'):
            entries = build_schedule(load_brand(slug, self.brands), 'monthly', start=date(2027, 1, 4))['entries']
            formats = {}
            for e in entries:
                formats.setdefault(e['pillar'], set()).add(e['format'])
            self.assertEqual(set(map(frozenset, formats.values())), {frozenset({'carousel', 'single'})}, formats)
            self.assertEqual([e['format'] for e in entries[:4]], ['carousel', 'single', 'carousel', 'single'])
        tally = build_schedule(load_brand('tallybird', self.brands), 'monthly', start=date(2027, 1, 4))['entries']
        for fmt in ('carousel', 'single'):
            self.assertEqual(len({e['suggested_style'] for e in tally if e['format'] == fmt}), 2)

    def test_next_week_carries_on_from_the_last_saved_week(self):
        brand = load_brand('tallybird', self.brands)
        first = build_schedule(brand, 'weekly', start=date(2027, 1, 4))
        write_schedule_files(brand, first)
        second = build_schedule(brand, 'weekly', start=date(2027, 1, 11))
        month = build_schedule(load_brand('tallybird', EXAMPLES), 'monthly', start=date(2027, 1, 4))
        key = lambda es: [(e['pillar'], e['format']) for e in es]
        combined = first['entries'] + second['entries']
        self.assertEqual(key(combined), key(month['entries'])[:len(combined)])
        # Planning the same week again gives the same plan.
        self.assertEqual(key(build_schedule(brand, 'weekly', start=date(2027, 1, 4))['entries']), key(first['entries']))

    def test_code_style_can_be_rendered_for_each_format(self):
        import render_code_slides as rcs
        registry = rcs.load_registry()
        for slug in ('tallybird', 'copper-kettle-cafe'):
            sched = build_schedule(load_brand(slug, self.brands), 'monthly', start=date(2027, 1, 4))
            for e in sched['entries']:
                self.assertIn(e['code_style'], registry)
                if e['format'] == 'carousel':
                    self.assertIn('content', registry[e['code_style']]['roles'])
            self.assertIn('jumbo-type', {e['code_style'] for e in sched['entries'] if e['format'] == 'single'})
            self.assertIn('| Style (code) |', format_markdown(sched))

    def test_impossible_numbers_are_refused(self):
        for args, message in ((('--posts', '0'), 'at least 1 post'), (('--posts', '-2'), 'at least 1 post'),
                              (('--days', '-3'), 'between 1 and 366'), (('--days', '0'), 'between 1 and 366'),
                              (('--posts', '40'), '3 posts a day')):
            with self.subTest(args=args):
                run = self.cli('schedule', 'tallybird', '--cadence', 'weekly', '--start', '2027-01-04', *args)
                self.assertEqual(run.returncode, 2)
                self.assertIn(message, run.stderr)

    def test_several_posts_a_day_stay_in_time_order(self):
        brand = load_brand('copper-kettle-cafe', self.brands)
        sched = build_schedule(brand, 'weekly', start=date(2027, 1, 4), posts=10)
        entries = sched['entries']
        self.assertEqual([e['date'] for e in entries], sorted(e['date'] for e in entries))
        self.assertEqual((entries[0]['date'], entries[-1]['date']), ('2027-01-04', '2027-01-10'))
        self.assertEqual([e['slot'] for e in entries], list(range(1, 11)))
        self.assertEqual(sched['format_mix'], {'carousel': 5, 'single': 5})
        for a, b in zip(entries, entries[1:]):
            if a['date'] == b['date']:
                self.assertEqual((a['format'], b['format']), ('carousel', 'single'))   # morning, then evening
        three = build_schedule(brand, 'daily', start=date(2027, 1, 4), posts=3)['entries']
        self.assertEqual(len({e['suggested_time'] for e in three}), 3)


class GridPreviewTests(unittest.TestCase):
    def test_label_reads_on_dark_and_light_tiles(self):
        from grid_preview import text_on
        for tile in ('#3B2A20', '#C2673F', '#F3EBDD', '#1B1F2A', '#FFFFFF', '#808080'):
            with self.subTest(tile=tile):
                self.assertGreaterEqual(contrast(text_on(tile), tile), 4.5)

    def test_caption_shows_the_whole_time(self):
        from grid_preview import tile_caption
        entry: dict[str, str | None] = {
            'date': '2027-01-04', 'weekday': 'Monday', 'format': 'carousel', 'feed_role': 'D',
            'suggested_time': '11:30 AM (pre-lunch swipe; verify local hours/market)',
        }
        self.assertEqual(tile_caption(entry, 1), 'Mon 01-04 • 11:30 AM • Carousel • D')
        entry.update({'suggested_time': 'Verify audience peak window in Research/', 'format': 'single', 'feed_role': None})
        self.assertEqual(tile_caption(entry, 1), 'Mon 01-04 • time to confirm • Single')
        entry['suggested_time'] = '8:15 PM IST'
        self.assertIn('8:15 PM', tile_caption(entry, 1))

    def test_newest_cover_wins_and_tiles_match_the_profile_grid(self):
        from PIL import Image
        import grid_preview
        self.assertEqual(grid_preview.TILE_W * 4, grid_preview.TILE_H * 3)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'Building/soup'
            folder.mkdir(parents=True)
            for v in (1, 2, 9, 10):
                Image.new('RGB', (8, 10)).save(folder / f'slide-01-v{v}.png')
            cover = grid_preview._find_post_cover(Path(tmp), 'soup')
            assert cover is not None
            self.assertEqual(cover.name, 'slide-01-v10.png')


def contrast(rgb, hex_colour):
    def lum(channels):
        c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in (x / 255 for x in channels)]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    a, b = sorted((lum(rgb), lum(bytes.fromhex(hex_colour[1:]))), reverse=True)
    return (a + 0.05) / (b + 0.05)


if __name__ == '__main__':
    unittest.main()
