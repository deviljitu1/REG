import json
from pathlib import Path
import re
import unittest

from brand import load_brand
from check_export import check
from prepare_plan import REPO, SKILL, prepare

BINARY = {'.png', '.jpg', '.jpeg', '.heic', '.webp', '.gif', '.pyc'}
PENDING_REWRITE = {'SKILL.md', 'agents/openai.yaml'}
BRAND_DATA = re.compile(r'dealdock|deal dock|#FF7A1A|#F2D5C3|manta', re.IGNORECASE)


class RepoHygieneTests(unittest.TestCase):
    def test_no_brand_data_in_skill(self):
        hits = []
        for path in SKILL.rglob('*'):
            if not path.is_file() or path.suffix.lower() in BINARY or '__pycache__' in path.parts:
                continue
            # Tests use the repo's DealDock brand as a fixture; SKILL.md and the
            # agent file are rewritten for any brand in the next task.
            if path.name.startswith('test_') or path.relative_to(SKILL).as_posix() in PENDING_REWRITE:
                continue
            for n, line in enumerate(path.read_text(encoding='utf-8', errors='ignore').splitlines(), 1):
                if BRAND_DATA.search(line):
                    hits.append(f'{path.relative_to(SKILL)}:{n}: {line.strip()[:80]}')
        self.assertEqual(hits, [], '\n'.join(hits[:40]))

    def test_every_output_palette_has_two_colours(self):
        styles = json.loads((SKILL / 'references/styles.json').read_text(encoding='utf-8'))['styles']
        for style in styles:
            if 'output_palette' in style:
                with self.subTest(style=style['id']):
                    self.assertGreaterEqual(len(style['output_palette']), 2)

    def test_usage_rights_example_still_plans_and_exports(self):
        folder = REPO / 'examples/usage-rights'
        brief = json.loads((folder / 'brief.json').read_text(encoding='utf-8'))
        self.assertEqual(brief['brand'], 'dealdock')
        plan = prepare(brief, base_dir=folder, brands_dir=REPO / 'BRANDS')
        self.assertEqual(check(plan, folder), [])

    def test_dealdock_brand_valid(self):
        brand = load_brand('dealdock', REPO / 'BRANDS')
        self.assertEqual(brand['industry'], 'saas')
        self.assertTrue(brand['facts'])
        self.assertTrue(all(f['confirmed'] for f in brand['facts']))
        for name in ('Strategy/offer-and-claims.md', 'Strategy/audience.md', 'CLIENT.md'):
            self.assertTrue((brand['_dir'] / name).is_file(), name)


if __name__ == '__main__':
    unittest.main()
