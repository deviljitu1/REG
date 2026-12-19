import json
from pathlib import Path
import shutil
import tempfile
import unittest

from brand import load_brand
from post_folders import approve_post, new_post


class PostFolderTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        folder = self.root / 'TEST-BRAND'
        folder.mkdir()
        (folder / 'brand.json').write_text(json.dumps({
            'slug': 'test-brand', 'name': 'Test Brand', 'industry': 'other', 'one_liner': 'Test.',
            'audience': 'Testers', 'goal': 'Testing', 'cta': 'Try it'}), encoding='utf-8')
        self.brand = load_brand('test-brand', self.root)

    def test_new_post_no_date_and_suffix(self):
        first = new_post(self.brand, 'Usage rights carousel')
        self.assertEqual(first, self.brand['_dir'] / 'Building/usage-rights-carousel')
        self.assertTrue(first.is_dir())
        self.assertEqual(new_post(self.brand, 'Usage rights carousel').name, 'usage-rights-carousel-2')
        (self.brand['_dir'] / 'Output/menu-post').mkdir(parents=True)
        self.assertEqual(new_post(self.brand, 'Menu post').name, 'menu-post-2')

    def test_approve_copies_newest_versions(self):
        post = new_post(self.brand, 'Menu post')
        (post / 'slide-01-v1.png').write_bytes(b'one')
        (post / 'slide-01-v2.png').write_bytes(b'two')
        (post / 'slide-01-v10.png').write_bytes(b'ten')
        (post / 'slide-02.png').write_bytes(b'plain')
        (post / 'caption.txt').write_text('Caption', encoding='utf-8')
        (post / 'plan.json').write_text('{}', encoding='utf-8')
        out = approve_post(self.brand, 'menu-post')
        self.assertEqual(out, self.brand['_dir'] / 'Output/menu-post')
        self.assertEqual((out / 'slide-01.png').read_bytes(), b'ten')
        self.assertEqual((out / 'slide-02.png').read_bytes(), b'plain')
        self.assertEqual((out / 'caption.txt').read_text(encoding='utf-8'), 'Caption')
        self.assertEqual(sorted(p.name for p in out.iterdir()), ['caption.txt', 'slide-01.png', 'slide-02.png'])

    def test_approve_refuses_existing_output_and_empty(self):
        post = new_post(self.brand, 'Empty post')
        with self.assertRaisesRegex(ValueError, 'no slides'):
            approve_post(self.brand, 'empty-post')
        (post / 'slide-01-v1.png').write_bytes(b'one')
        approve_post(self.brand, 'empty-post')
        with self.assertRaisesRegex(ValueError, 'already'):
            approve_post(self.brand, 'empty-post')
        with self.assertRaisesRegex(ValueError, 'No post'):
            approve_post(self.brand, 'missing-post')
        with self.assertRaises(ValueError):
            approve_post(self.brand, '../escape')


    def test_broken_plan_approves_nothing(self):
        post = new_post(self.brand, 'Broken plan')
        (post / 'slide-01-v1.png').write_bytes(b'one')
        (post / 'plan.json').write_text('{broken', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'plan.json'):
            approve_post(self.brand, 'broken-plan')
        self.assertFalse((self.brand['_dir'] / 'Output/broken-plan').exists())

if __name__ == '__main__':
    unittest.main()
