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
SAMPLE_BRAND = 'copper-kettle-cafe'  # the documented sample brand the skill's own examples may name
EXAMPLES = REPO / 'examples/BRANDS'


def brand_markers() -> re.Pattern:
    """Names, aliases and brand colours of every brand here (local BRANDS/ and examples), so none leaks into the skill."""
    terms = set()
    for root in (REPO / 'BRANDS', EXAMPLES):
        for path in sorted(root.glob('*/brand.json')) if root.is_dir() else []:
            data = json.loads(path.read_text(encoding='utf-8-sig'))
            if data.get('slug') == SAMPLE_BRAND:
                continue
            palette = data.get('palette', {})
            terms |= {data.get('slug', ''), data.get('name', ''), *data.get('aliases', []),
                      *palette.get('accents', []), *palette.get('avoid_full_canvas', []), *palette.get('never_use', [])}
    terms = {t for t in terms if isinstance(t, str) and len(t) >= 4}
    return re.compile('|'.join(re.escape(t) for t in sorted(terms)) or r'(?!)', re.IGNORECASE)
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
        markers = brand_markers()
        for path in skill_files():
            if path.suffix.lower() in BINARY or path.name == 'package-lock.json':
                continue
            # Tests use the example brands as fixtures.
            if path.name.startswith('test_'):
                continue
            for n, line in enumerate(path.read_text(encoding='utf-8', errors='ignore').splitlines(), 1):
                if markers.search(line):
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
        self.assertEqual(brief['brand'], 'tallybird')
        plan = prepare(brief, base_dir=folder, brands_dir=EXAMPLES)
        self.assertEqual(check(plan, folder), [])
        with tempfile.TemporaryDirectory() as tmp:
            plan_path = Path(tmp) / 'plan.json'
            plan_path.write_text(json.dumps(plan, ensure_ascii=False) + '\n', encoding='utf-8')
            run = subprocess.run([sys.executable, str(SKILL / 'scripts/check_export.py'), str(plan_path), str(folder)],
                                 capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(run.returncode, 0, run.stderr)

    def test_example_brands_valid_and_fictional(self):
        for slug in ('tallybird', SAMPLE_BRAND):
            with self.subTest(brand=slug):
                brand = load_brand(slug, EXAMPLES)
                self.assertIn('Fictional', brand['one_liner'])
                self.assertTrue((brand['_dir'] / 'CLIENT.md').is_file())
        self.assertEqual(load_brand('tallybird', EXAMPLES)['industry'], 'saas')

    def test_no_owner_brands_in_git(self):
        tracked = subprocess.run(['git', 'ls-files', 'BRANDS', 'docs/superpowers'], cwd=REPO,
                                 capture_output=True, text=True).stdout.split()
        self.assertEqual(tracked, [], 'Owner brand folders and planning notes stay local (see .gitignore).')

    def test_markdown_links_resolve(self):
        files = [REPO / 'README.md', REPO / 'CONTEXT.md', *skill_files('.md'), *EXAMPLES.rglob('*.md'),
                 *(REPO / 'examples').glob('*/README.md')]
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


    def test_saas_claim_variants_and_starters(self):
        from copy_lint import lint_copy
        from brand import apply_starter_rules, load_industries
        brand = load_brand('tallybird', EXAMPLES)
        for text in ('It detects fraud fast', 'We stop fraud early', 'It can pay automatically', 'Invoices auto-pays'):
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
