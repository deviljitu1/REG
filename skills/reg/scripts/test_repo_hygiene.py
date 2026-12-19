import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from brand import load_brand
from check_export import check
from prepare_plan import REPO, SKILL, prepare

BINARY = {'.png', '.jpg', '.jpeg', '.heic', '.webp', '.gif', '.pyc'}
LINK = re.compile(r'\]\(([^)\s]+)\)')
BRAND_DATA = re.compile(r'dealdock|deal dock|#FF7A1A|#F2D5C3|manta', re.IGNORECASE)
SKIP_DIRS = {'node_modules', '__pycache__'}


def skill_files(suffix: str = '') -> list[Path]:
    """Files in the skill, without installed packages (renderer/node_modules)."""
    found = []
    for root, dirs, names in os.walk(SKILL):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        found += [Path(root) / n for n in names if n.lower().endswith(suffix)]
    return found


class RepoHygieneTests(unittest.TestCase):
    def test_no_brand_data_in_skill(self):
        hits = []
        for path in skill_files():
            if path.suffix.lower() in BINARY or path.name == 'package-lock.json':
                continue
            # Tests use the repo's DealDock brand as a fixture.
            if path.name.startswith('test_'):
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
        with tempfile.TemporaryDirectory() as tmp:
            plan_path = Path(tmp) / 'plan.json'
            plan_path.write_text(json.dumps(plan, ensure_ascii=False) + '\n', encoding='utf-8')
            run = subprocess.run([sys.executable, str(SKILL / 'scripts/check_export.py'), str(plan_path), str(folder)],
                                 capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(run.returncode, 0, run.stderr)

    def test_dealdock_brand_valid(self):
        brand = load_brand('dealdock', REPO / 'BRANDS')
        self.assertEqual(brand['industry'], 'saas')
        self.assertTrue(brand['facts'])
        self.assertTrue(all(f['confirmed'] for f in brand['facts']))
        for name in ('Strategy/offer-and-claims.md', 'Strategy/audience.md', 'CLIENT.md'):
            self.assertTrue((brand['_dir'] / name).is_file(), name)

    def test_markdown_links_resolve(self):
        # BRANDS/DEALDOCK/Research/ holds verbatim copies of the app's own docs, whose
        # links point into the app repository; they are archival and not checked.
        dealdock = [p for p in (REPO / 'BRANDS/DEALDOCK').rglob('*.md') if 'Research' not in p.parts]
        files = [REPO / 'README.md', REPO / 'CONTEXT.md', *skill_files('.md'), *dealdock]
        broken = []
        for path in files:
            for target in LINK.findall(path.read_text(encoding='utf-8')):
                if re.match(r'[a-z]+:', target) or target.startswith('#'):
                    continue
                target = target.split('#')[0]
                if target and not (path.parent / target).exists():
                    broken.append(f'{path.relative_to(REPO)} -> {target}')
        self.assertEqual(broken, [], '\n'.join(broken))

    def test_skill_frontmatter(self):
        text = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
        self.assertTrue(text.startswith('---\nname: reg\ndescription: '), text[:80])
        self.assertIn('for any business', text.split('---')[1])

    def test_reg_carousel_removed(self):
        self.assertFalse((REPO / 'skills/reg-carousel').exists())


    def test_dealdock_claim_variants_and_starters(self):
        from copy_lint import lint_copy
        from brand import apply_starter_rules, load_industries
        brand = load_brand('dealdock', REPO / 'BRANDS')
        for text in ('It detects scam DMs', 'We stop scam brands', 'It can send automatically', 'Replies auto-sends'):
            with self.subTest(text=text):
                self.assertTrue(lint_copy(text, brand))
        data = {k: v for k, v in brand.items() if not k.startswith('_')}
        self.assertEqual(apply_starter_rules(data, load_industries())['never_claim'], brand['never_claim'])

    def test_example_labels_go_in_captions(self):
        skill = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
        self.assertRegex(skill, r'"Example".{0,80}caption, never on (the )?artwork')
        rules = (SKILL / 'references/quality-rules.md').read_text(encoding='utf-8')
        self.assertNotIn('(Example)"', rules)
        self.assertIn('in the caption, never on the artwork', rules)

if __name__ == '__main__':
    unittest.main()
