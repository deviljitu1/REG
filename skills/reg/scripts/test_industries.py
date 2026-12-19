import json
from pathlib import Path
import shutil
import tempfile
import unittest

from brand import apply_starter_rules, load_brand, save_brand, style_options, validate_brand
from prepare_plan import SKILL

INDUSTRIES = json.loads((SKILL / 'references/industries/industries.json').read_text(encoding='utf-8'))
CATALOGUE = [s['id'] for s in json.loads((SKILL / 'references/styles.json').read_text(encoding='utf-8'))['styles']]


def answers(industry, **changes):
    data = {'slug': 'iron-yard', 'name': 'Iron Yard', 'industry': industry, 'one_liner': 'Strength gym.',
            'audience': 'Lifters nearby', 'goal': 'Trial sign-ups', 'cta': 'Book a free session'}
    data.update(changes)
    return data


class IndustryTests(unittest.TestCase):
    def test_shortlists_exist_in_catalogue(self):
        for industry, guide in INDUSTRIES['industries'].items():
            for style_id in guide['style_shortlist']:
                with self.subTest(industry=industry, style=style_id):
                    self.assertIn(style_id, CATALOGUE)

    def test_v1_industries(self):
        self.assertEqual(set(INDUSTRIES['industries']), {'saas', 'cafe', 'gym'})
        for industry, guide in INDUSTRIES['industries'].items():
            with self.subTest(industry=industry):
                for key in ('name', 'look', 'post_types', 'carousel_ideas', 'cautions', 'style_shortlist'):
                    self.assertTrue(guide[key], key)
                rules = guide['starter_rules']
                self.assertEqual(set(rules), {'never_claim', 'banned_words', 'prices_policy', 'name_on_art', 'art_bans'})
                validate_brand(answers(industry, **rules), 'iron-yard')
                self.assertTrue((SKILL / f'references/industries/{industry}.md').is_file())

    def test_style_options_order(self):
        brand = validate_brand(answers('cafe', house_styles=['jumbo-type', 'riso-photo-doodle', 'not-a-style']), 'iron-yard')
        options = style_options(brand, CATALOGUE, INDUSTRIES)
        shortlist = INDUSTRIES['industries']['cafe']['style_shortlist']
        self.assertEqual(options[:2], ['jumbo-type', 'riso-photo-doodle'])
        self.assertEqual(options[2:2 + len(shortlist) - 1], [s for s in shortlist if s != 'riso-photo-doodle'])
        self.assertEqual(len(options), len(set(options)))
        self.assertEqual(set(options), set(CATALOGUE))

    def test_other_industry_has_no_shortlist(self):
        brand = validate_brand(answers('other', house_styles=['jumbo-type']), 'iron-yard')
        options = style_options(brand, CATALOGUE, INDUSTRIES)
        self.assertEqual(options, ['jumbo-type'] + [s for s in CATALOGUE if s != 'jumbo-type'])

    def test_starter_rules_merge(self):
        merged = apply_starter_rules(answers('gym', never_claim=['best gym in Pune'], name_on_art=False), INDUSTRIES)
        self.assertIn('best gym in Pune', merged['never_claim'])
        self.assertIn('guaranteed results', merged['never_claim'])
        self.assertFalse(merged['name_on_art'])
        self.assertEqual(merged['starter_rules_applied'], 'gym')
        self.assertEqual(merged['never_claim'].count('best gym in Pune'), 1)
        other = answers('other', never_claim=['x'])
        self.assertEqual(apply_starter_rules(other, INDUSTRIES), other)

    def test_save_applies_starter_rules_once(self):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        save_brand(answers('gym'), root)
        brand = load_brand('iron-yard', root)
        self.assertIn('guaranteed results', brand['never_claim'])
        self.assertEqual(brand['starter_rules_applied'], 'gym')
        trimmed = {k: v for k, v in brand.items() if not k.startswith('_')}
        trimmed['never_claim'] = ['cure']
        save_brand(trimmed, root)
        self.assertEqual(load_brand('iron-yard', root)['never_claim'], ['cure'],
                         'a rule the owner removed must not come back on the next save')


if __name__ == '__main__':
    unittest.main()
