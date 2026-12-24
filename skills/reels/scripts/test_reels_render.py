"""Render checks: look at real frames and durations, not just whether files exist."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from PIL import Image, ImageDraw

SCRIPTS = Path(__file__).resolve().parent
REPO = SCRIPTS.parents[2]
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from reels import _cover_frame, _render_grid_cover, load_brand, probe_media, render_reel

GREEN = {'source': 'Research/media/green.mp4', 'start': 0, 'duration': 0.6}


class RenderFrameTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.brand_dir = self.root / 'COPPER-KETTLE-CAFE'
        shutil.copytree(REPO / 'examples/BRANDS/COPPER-KETTLE-CAFE', self.brand_dir)
        self.media = self.brand_dir / 'Research/media'
        self.media.mkdir(parents=True, exist_ok=True)
        self.post = self.brand_dir / 'Building/frames'
        self.post.mkdir(parents=True)
        self.clip('green.mp4', 'color=c=0x00FF00:s=360x640:d=1:r=30')

    def clip(self, name, source):
        subprocess.run(['ffmpeg', '-y', '-f', 'lavfi', '-i', source, '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                        str(self.media / name)], check=True, capture_output=True)

    def render(self, clips, **extra):
        brief = {'brand': 'copper-kettle-cafe', 'mode': 'footage-edit', 'feed_role': 'L', 'feed_override': True,
                 'show_logo_outro': False, 'cover': {'headline': 'Warm pour at noon', 'background': '#F3EBDD'},
                 'clips': clips, **extra}
        path = self.post / 'reel-brief.json'
        path.write_text(json.dumps(brief), encoding='utf-8')
        return render_reel(path, brands_dir=self.root)

    def frame(self, video, at):
        out = self.root / f'frame-{at}.png'
        subprocess.run(['ffmpeg', '-y', '-ss', str(at), '-i', video, '-frames:v', '1', str(out)], check=True, capture_output=True)
        with Image.open(out) as im:
            return im.convert('RGB')

    def assertGreen(self, pixel):
        self.assertTrue(pixel[1] > 200 and pixel[0] < 60 and pixel[2] < 60, f'expected footage green, got {pixel}')

    def assertCleanCover(self, res):
        # The whole picture area under the cover headline is footage, with no caption on it.
        with Image.open(res['cover']) as im:
            picture = im.convert('RGB').crop((130, 420, 950, 1270))
        red, green, blue = picture.getextrema()
        self.assertTrue(red[1] < 60 and green[0] > 200 and blue[1] < 60, f'caption or other marks on the cover: {red, green, blue}')

    def test_cover_leaves_out_the_clip_caption(self):
        self.assertCleanCover(self.render([{**GREEN, 'headline': 'Warm pour at noon', 'text_position': 'center'}]))

    def test_text_scene_gives_a_headline_cover(self):
        brand = load_brand('copper-kettle-cafe', self.root)
        brief = {'cover': {'headline': 'Warm pour at noon', 'background': '#F3EBDD'}, 'clips': [{'duration': 1, 'headline': 'Slow roast'}]}
        self.assertIsNone(_cover_frame(brand, brief, self.root))
        out = self.root / 'cover.png'
        _render_grid_cover(brand, brief, None, out)
        with Image.open(out) as im:
            box = im.convert('L').point(lambda v: 255 if v < 128 else 0).getbbox()
        self.assertAlmostEqual((box[1] + box[3]) / 2, 675, delta=40)

    def test_photo_keeps_its_shape_and_its_slot(self):
        photo = Image.new('RGB', (1200, 1200), (0, 0, 255))
        ImageDraw.Draw(photo).ellipse([400, 400, 800, 800], fill=(255, 255, 0))
        photo.save(self.media / 'photo.png')
        res = self.render([{'source': 'Research/media/photo.png', 'duration': 0.6}, GREEN])
        still = self.frame(res['video'], 0.2)
        box = still.getchannel('R').point(lambda v: 255 if v > 128 else 0).getbbox()
        width, height = box[2] - box[0], box[3] - box[1]
        self.assertAlmostEqual(width / height, 1.0, delta=0.03)
        self.assertGreen(self.frame(res['video'], 0.9).getpixel((540, 960)))
        self.assertAlmostEqual(probe_media(Path(res['video']))['duration'], 1.2, delta=0.1)

    def test_hybrid_shows_footage_from_the_clip_start(self):
        # Red for 1 s, then green. At 24 fps and up to its very end, the clip has fewer frames than the 30 fps reel needs.
        self.clip('red-green.mp4', 'color=c=0xFF0000:s=360x640:d=1:r=24[a];color=c=0x00FF00:s=360x640:d=1:r=24[b];[a][b]concat')
        res = self.render([{'source': 'Research/media/red-green.mp4', 'start': 1.42, 'duration': 0.6,
                            'headline': 'Warm pour at noon'}], mode='hybrid')
        still = self.frame(res['video'], 0.3)
        self.assertGreen(still.getpixel((540, 1700)))
        self.assertAlmostEqual(res['duration'], 0.6, delta=0.1)
        self.assertCleanCover(res)


if __name__ == '__main__':
    unittest.main()
