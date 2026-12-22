import json
from pathlib import Path
import shutil
import tempfile
import unittest

import render_code_slides as rcs
from brand import load_brand
from calendar_slots import read_schedules, slot_for_post
from prepare_plan import REPO, prepare

EXAMPLES = REPO / 'examples/BRANDS'
ROLES = {'L': '#F3EBDD', 'D': '#3B2A20', 'A': '#C2673F'}


class CalendarSlotTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.brands = Path(tmp.name) / 'BRANDS'
        self.folder = self.brands / 'COPPER-KETTLE-CAFE'
        shutil.copytree(EXAMPLES / 'COPPER-KETTLE-CAFE', self.folder)
        profile = json.loads((self.folder / 'brand.json').read_text(encoding='utf-8'))
        profile['feed_theme'] = {'platform': 'instagram', 'colours': 3, 'pattern': 'soft-rotation',
                                 'roles': ROLES, 'accent_max_per_3': 1}
        (self.folder / 'brand.json').write_text(json.dumps(profile), encoding='utf-8')
        self.brand = load_brand('copper-kettle-cafe', self.brands)
        # With nothing approved yet, the feed theme alone says D is next; the calendar gives this post L.
        self.save('weekly-schedule-2027-01-04.json', '2027-01-04',
                  [{'slot': 2, 'post_folder': 'soup-day', 'feed_role': 'L', 'effective_feed_role': 'L'}])
        self.post = self.folder / 'Building/soup-day'
        self.post.mkdir(parents=True)

    def save(self, name, start, entries):
        (self.folder / 'Strategy').mkdir(exist_ok=True)
        path = self.folder / 'Strategy' / name
        path.write_text(json.dumps({'start_date': start, 'entries': entries}), encoding='utf-8')
        return path

    def brief(self, role, **extra):
        return {'brand': 'copper-kettle-cafe', 'style_id': 'jumbo-type', 'feed_role': role,
                'slides': [{'role': 'cover', 'headline': 'Soup is on today', 'background': ROLES[role]}], **extra}

    def test_planner_uses_the_calendar_role_for_a_calendar_post(self):
        plan = prepare(self.brief('L'), base_dir=self.post, brands_dir=self.brands)
        self.assertEqual(plan['feed_role'], 'L')
        with self.assertRaisesRegex(ValueError, 'calendar.*role L, not D'):
            prepare(self.brief('D'), base_dir=self.post, brands_dir=self.brands)
        self.assertEqual(prepare(self.brief('D', feed_override=True), base_dir=self.post, brands_dir=self.brands)['feed_role'], 'D')

    def test_posts_outside_the_calendar_still_follow_the_feed(self):
        other = self.folder / 'Building/one-off'
        other.mkdir()
        self.assertEqual(prepare(self.brief('D'), base_dir=other, brands_dir=self.brands)['feed_role'], 'D')
        with self.assertRaisesRegex(ValueError, 'next post is role D'):
            prepare(self.brief('L'), base_dir=other, brands_dir=self.brands)
        # A folder with the same name outside this brand's Building/ is not the calendar post.
        with self.assertRaisesRegex(ValueError, 'next post is role D'):
            prepare(self.brief('L'), base_dir=self.brands / 'soup-day', brands_dir=self.brands)

    def test_code_route_uses_the_calendar_role(self):
        checked = rcs.check_brief(self.brief('L'), rcs.load_registry(), self.brand, self.post)
        self.assertEqual(checked['feed_role'], 'L')

    def test_schedules_sort_by_start_date_not_file_name(self):
        self.save('monthly-schedule-2027-02-01.json', '2027-02-01', [])
        self.assertEqual([p.name for p, _ in read_schedules(self.brand)],
                         ['weekly-schedule-2027-01-04.json', 'monthly-schedule-2027-02-01.json'])
        self.assertEqual(slot_for_post(self.brand, self.post)['slot'], 2)

    def test_broken_schedule_is_named(self):
        (self.folder / 'Strategy/weekly-schedule-2027-01-11.json').write_text('{oops', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'weekly-schedule-2027-01-11.json'):
            read_schedules(self.brand)

    def test_both_routes_check_caption_exclamation_marks(self):
        brief = self.brief('L', caption='Soup is on! Come by!')
        with self.assertRaisesRegex(ValueError, 'Caption: .*exclamation'):
            prepare(brief, base_dir=self.post, brands_dir=self.brands)
        with self.assertRaisesRegex(ValueError, 'Caption: .*exclamation'):
            rcs.check_brief(brief, rcs.load_registry(), self.brand, self.post)


if __name__ == '__main__':
    unittest.main()
