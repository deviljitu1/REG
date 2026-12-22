import unittest

from brand import validate_brand
from copy_lint import find_amounts, lint_caption, lint_copy, lint_slide, normalize_amount


def tallybird(**changes):
    data = {
        'slug': 'tallybird', 'name': 'Tallybird', 'industry': 'saas', 'one_liner': 'Invoices for freelancers.',
        'audience': 'Freelancers', 'goal': 'Trial sign-ups', 'cta': 'Comment TRIAL',
        'name_on_art': False, 'aliases': ['Tally Bird'],
        'never_claim': ['fraud detection', 'auto-pay'], 'banned_amounts': ['₹4,000', '$49'],
        'palette': {'primary': '#191D1B', 'accents': ['#FF6B2C'], 'avoid_full_canvas': ['#FF6B2C'], 'never_use': ['#F5D547']},
    }
    data.update(changes)
    return validate_brand(data, data['slug'])


def cafe(**changes):
    data = {
        'slug': 'copper-kettle-cafe', 'name': 'Copper Kettle Cafe', 'industry': 'cafe', 'one_liner': 'Cafe.',
        'audience': 'Locals', 'goal': 'Visits', 'cta': 'Visit us today',
        'facts': [{'text': 'Cold brew ₹180', 'confirmed': True}, {'text': 'Latte ₹220', 'confirmed': False}],
    }
    data.update(changes)
    return validate_brand(data, data['slug'])


class CopyLintTests(unittest.TestCase):
    def test_universal_rules_apply_to_any_brand(self):
        for brand in (tallybird(), cafe()):
            self.assertTrue(lint_copy('Unlock growth', brand))
            self.assertTrue(lint_copy('A — B', brand))
            self.assertTrue(lint_copy('Your journey starts here', brand))
        self.assertEqual(lint_copy('Your journey starts here', cafe(allow_words=['journey'])), [])
        self.assertEqual(lint_copy('Fresh bakes every morning', cafe()), [])

    def test_never_claim_literal(self):
        brand = cafe(never_claim=['24/7 (beta)', 'auto-pay', '$49?'])
        errors = lint_copy('Open 24/7 (beta) for you', brand)
        self.assertTrue(errors)
        self.assertIn('never_claim', errors[0])
        self.assertTrue(lint_copy('Auto-pay invoices', brand))
        self.assertTrue(lint_copy('Only $49? Yes', brand))
        self.assertEqual(lint_copy('We reply by hand', brand), [])
        words = lint_copy('A truly organic menu', cafe(banned_words=['organic']))
        self.assertTrue(words and 'banned_words' in words[0])

    def test_brand_name_on_art(self):
        brand = tallybird()
        for text in ('TALLYBIRD helps', 'tally  bird helps', 'Tally Bird'):
            with self.subTest(text=text):
                errors = lint_slide(text, '', '#FFFFFF', brand)
                self.assertTrue(any('name_on_art' in e for e in errors), errors)
        self.assertEqual(lint_slide('Tallybird helps', '', '#FFFFFF', tallybird(name_on_art=True)), [])
        joes = cafe(name="Joe's Café", name_on_art=False)
        self.assertTrue(any('name_on_art' in e for e in lint_slide("joe's café is open", '', '#FFFFFF', joes)))
        self.assertEqual(lint_slide('Coffee is open', '', '#FFFFFF', joes), [])

    def test_amounts(self):
        self.assertEqual(normalize_amount('Rs. 1,80,000'), '₹180000')
        self.assertEqual(normalize_amount('$49.00'), '$49')
        self.assertEqual(normalize_amount('₹ 4,000'), '₹4000')
        self.assertEqual(find_amounts('Was INR 250, now ₹ 1,80,000 or $49.50'), ['₹250', '₹180000', '$49.5'])
        banned = lint_copy('Only ₹4,000/month', tallybird())
        self.assertTrue(banned and 'banned_amounts' in banned[0])
        self.assertTrue(lint_copy('Just $12', cafe(prices_policy='never')))
        self.assertTrue(lint_copy('Flat white ₹200', cafe()))
        self.assertEqual(lint_copy('Cold brew ₹180', cafe()), [])
        self.assertEqual(lint_copy('Mocha ₹250', cafe(), owner_supplied_amounts=['Rs 250']), [])
        self.assertTrue(lint_copy('Latte ₹220', cafe()), 'unconfirmed fact amounts must not count')
        self.assertEqual(lint_copy('Big tray ₹999', cafe(prices_policy='any')), [])
        self.assertTrue(lint_copy('Plan $49', tallybird(prices_policy='any')))

    def test_backgrounds(self):
        errors = lint_slide('Hello', '', '#ff6b2c', tallybird())
        self.assertTrue(any('avoid_full_canvas' in e for e in errors), errors)
        errors = lint_slide('Hello', '', '#F5D547', tallybird())
        self.assertTrue(any('never_use' in e for e in errors), errors)
        self.assertEqual(lint_slide('Hello', '', '#FF6B2C', cafe()), [])

    def test_sources_and_disclaimers_stay_off_art_for_every_brand(self):
        for brand in (tallybird(), cafe()):
            self.assertTrue(lint_slide('Hello', 'Source: a report', '#FFFFFF', brand))
            self.assertTrue(lint_slide('Hello', 'Not legal advice', '#FFFFFF', brand))


    def test_curly_apostrophes_accents_and_hyphens(self):
        import unicodedata
        joes = cafe(name="Joe's Café", name_on_art=False)
        for text in ("Joe’s Café is open", unicodedata.normalize('NFD', "Joe's Café is open")):
            with self.subTest(text=text):
                self.assertTrue(any('name_on_art' in e for e in lint_slide(text, '', '#FFFFFF', joes)))
        self.assertTrue(lint_copy('Honestly we’re #1', cafe(never_claim=["we're #1"])))
        self.assertTrue(lint_copy('In today’s market', cafe()))
        self.assertTrue(any('name_on_art' in e for e in lint_slide('Tally-Bird helps', '', '#FFFFFF', tallybird())))
    def slide(self, headline, body='', brand=None):
        return ' '.join(lint_slide(headline, body, '#FFFFFF', brand or cafe()))

    def test_no_exclamation_marks_on_slides_and_one_in_a_caption(self):
        self.assertIn('exclamation', self.slide('Fresh soup today!'))
        self.assertIn('exclamation', self.slide('Fresh soup today', 'Come early!'))
        self.assertEqual(lint_caption('Soup is on! See you at noon.', cafe()), [])
        self.assertIn('exclamation', ' '.join(lint_caption('Soup is on! See you at noon!', cafe())))
        # A name that has one in it is fine.
        self.assertEqual(self.slide('Soup day at Zing!', brand=cafe(aliases=['Zing!'])), '')
        self.assertEqual(self.slide('A Yum! moment', brand=cafe(allow_words=['Yum!'])), '')

    def test_title_case_headlines_are_caught(self):
        for headline in ('The Best Way To Warm Your Evening', 'How to Price Your First Reel',
                         'Fresh Soup Served Daily', 'Closing early? Tell People Before They Walk Over',
                         'The best way\nto Warm Your Evening Fast'):
            with self.subTest(headline=headline):
                self.assertIn('Title Case', self.slide(headline))

    def test_normal_headlines_are_not_title_case(self):
        for headline in ('The best way to warm your evening', 'One Reel. Everywhere. Forever. Same fee?',
                         'Plan\nShoot\nEdit\nPost', 'SOUP IS ON TODAY', 'Open Monday, Tuesday, Wednesday and Friday',
                         'Meet Priya Sharma from Delhi', 'Weekday Lunch Menu', 'GST, TDS, PAN and UPI explained',
                         'Copper Kettle Cafe India'):
            with self.subTest(headline=headline):
                self.assertEqual(self.slide(headline), '')
        self.assertEqual(self.slide('A plain line', 'Ask For The Winter Menu'), '')   # body text is not a headline

    def test_names_the_brand_gave_do_not_count_as_title_case(self):
        headline = 'Try Smoked Paneer Kathi Roll'
        self.assertIn('allow_words', self.slide(headline))
        self.assertEqual(self.slide(headline, brand=cafe(allow_words=['Smoked Paneer Kathi Roll'])), '')
        fact = [{'text': 'Smoked Paneer Kathi Roll is on the menu', 'confirmed': True}]
        self.assertEqual(self.slide(headline, brand=cafe(facts=fact)), '')


if __name__ == '__main__':
    unittest.main()
