from datetime import date
import json
from pathlib import Path
import re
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
        self.assertEqual(sched['total_posts'], 7)
        self.assertEqual(len(sched['entries']), 7)
        self.assertEqual(sched['entries'][0]['date'], '2026-12-21')
        self.assertEqual(sched['entries'][-1]['date'], '2026-12-27')
        self.assertEqual([e['format'] for e in sched['entries'][:4]], ['carousel', 'single', 'carousel', 'single'])
        self.assertIn('cafe', sched['timing_research_focus'].lower())
        self.assertTrue(all(e.get('suggested_time') for e in sched['entries']))
        self.assertEqual(sched['format_mix'], {'carousel': 4, 'single': 3})
        self.assertGreater(sched['format_mix']['single'], 0)
        self.assertGreater(sched['format_mix']['carousel'], 0)

    def test_monthly_and_daily_schedules(self):
        brand = load_brand('tallybird', EXAMPLES)
        monthly = build_schedule(brand, 'monthly', start=date(2026, 12, 1))
        self.assertEqual(monthly['total_posts'], 16)
        self.assertEqual(monthly['start_date'], '2026-12-01')
        self.assertEqual(monthly['end_date'], '2026-12-28')

        daily = build_schedule(brand, 'daily', start=date(2026, 12, 20))
        self.assertEqual(daily['total_posts'], 1)
        self.assertEqual(len(daily['entries']), 1)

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
        sched = build_schedule(brand, 'weekly', start=date(2026, 12, 21))
        accent_slots = [e for e in sched['entries'] if e['feed_role'] == 'A']
        self.assertTrue(accent_slots)
        for slot in accent_slots:
            self.assertTrue(slot['avoid_full_canvas'])
            self.assertTrue(slot['feed_override'])
            self.assertEqual(slot['effective_feed_role'], 'T')
            self.assertEqual(slot['recommended_background'], '#F3EBDD')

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
            import shutil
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


if __name__ == '__main__':
    unittest.main()
