"""Character movement: joints stay connected, hands arrive, and nothing jumps or moves like a robot."""

import math
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from PIL import Image

SCRIPTS = Path(__file__).resolve().parent
REPO = SCRIPTS.parents[2]
RIG = REPO / 'skills/reg/code-styles/rig.ts'
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import reels
from reels import render_reel, validate_reel_brief

MOVES = [{'hand': 'right', 'at': 0.3, 'to': [800, 1000]}, {'hand': 'left', 'at': 0.5, 'action': 'wave'},
         {'hand': 'right', 'at': 0.6, 'action': 'rest'}]


def node_reads_typescript() -> bool:
    node = shutil.which('node')
    if not node:
        return False
    major, minor = map(int, subprocess.run([node, '--version'], capture_output=True, text=True).stdout.strip('v\n ').split('.')[:2])
    return (major, minor) >= (23, 6) or major == 22 and minor >= 18


def pose_frames(moves, seconds=3.0):
    """Every frame's pose from the real rig, at 30 fps."""
    code = (f'import {{ poseAt }} from {json.dumps(RIG.as_uri())};'
            f'const c = {json.dumps({"x": 540, "y": 1180, "scale": 1, "moves": moves})};'
            f'console.log(JSON.stringify(Array.from({{length: {int(seconds * 30)}}}, (_, f) => poseAt(c, f / 30))));')
    out = subprocess.run(['node', '--input-type=module', '-e', code], capture_output=True, text=True)
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


def distance(a, b):
    return ((a['x'] - b['x']) ** 2 + (a['y'] - b['y']) ** 2) ** 0.5


@unittest.skipUnless(node_reads_typescript(), 'needs Node 22.18+ to run rig.ts directly')
class RigTests(unittest.TestCase):
    def test_hand_arrives_and_stays_while_the_body_breathes(self):
        frames = pose_frames([{'hand': 'right', 'at': 0.3, 'to': [800, 1000]}])
        for pose in frames[60:]:
            self.assertLess(distance(pose['right']['hand'], {'x': 800, 'y': 1000}), 3)
        shoulders = [pose['right']['shoulder']['y'] for pose in frames[60:]]
        self.assertGreater(max(shoulders) - min(shoulders), 1)

    def test_reach_takes_human_time_and_slows_down_gently(self):
        frames = pose_frames([{'hand': 'right', 'at': 0.3, 'to': [800, 1000]}])
        path = [pose['right']['hand'] for pose in frames]
        speed = [distance(a, b) for a, b in zip(path, path[1:])]
        peak = speed.index(max(speed)) / 30 - 0.3
        settled = max(f for f, p in enumerate(path) if distance(p, path[-1]) > 12) / 30 - 0.3
        self.assertTrue(0.5 <= settled <= 1.0, settled)
        self.assertTrue(0.25 <= peak / settled <= 0.6, (peak, settled))
        # The hand curves: well off the straight line, on the outer side.
        start, end = path[8], path[-1]
        length = distance(start, end)
        aside = [((p['x'] - start['x']) * (start['y'] - end['y']) + (p['y'] - start['y']) * (end['x'] - start['x'])) / length for p in path[9:40]]
        self.assertGreater(max(aside), 30)

    def test_the_shoulder_leads_then_elbow_then_wrist(self):
        frames = pose_frames([{'hand': 'right', 'at': 0.3, 'action': 'wave'}])

        def halfway(joint):
            values = [p['right'][joint] for p in frames[:33]]
            total = values[-1] - values[8]
            return next(i for i, v in enumerate(values) if i > 8 and (v - values[8]) / total > 0.3)
        self.assertLess(halfway('upperAngle'), halfway('forearmAngle'))
        self.assertLessEqual(halfway('forearmAngle'), halfway('wristAngle'))

    def test_motion_stays_smooth_when_moves_interrupt_each_other(self):
        frames = pose_frames(MOVES)
        for side in ('left', 'right'):
            for joint in ('shoulder', 'elbow', 'hand'):
                path = [f[side][joint] for f in frames]
                step = [(b['x'] - a['x'], b['y'] - a['y']) for a, b in zip(path, path[1:])]
                self.assertLess(max((x * x + y * y) ** 0.5 for x, y in step), 70)
                kick = [((c[0] - d[0]) ** 2 + (c[1] - d[1]) ** 2) ** 0.5 for c, d in zip(step, step[1:])]
                self.assertLess(max(kick), 20, (side, joint))

    def test_the_hand_lands_on_every_target_the_brief_accepts(self):
        for side, out in (('left', -1), ('right', 1)):
            for step in range(12):
                for reach in (0.3, 0.95):
                    turn, far = step * math.pi / 6, reels.ARM_REACH * reach
                    target = [540 + out * reels.SHOULDER_HALF + far * math.cos(turn), 1180 + far * math.sin(turn)]
                    hand = pose_frames([{'hand': side, 'at': 0, 'to': target}], seconds=2.2)[-1][side]['hand']
                    self.assertLess(math.dist((hand['x'], hand['y']), target), 4, (side, step, reach))

    def test_a_wave_dies_down(self):
        angles = [p['left']['forearmAngle'] for p in pose_frames([{'hand': 'left', 'at': 0, 'action': 'wave'}], seconds=5)]
        early, late = angles[27:60], angles[120:]
        self.assertGreater(max(early) - min(early), 0.35)
        self.assertLess(max(late) - min(late), 0.12)

    def test_a_wave_keeps_the_elbow_low_and_relaxed(self):
        arm = pose_frames([{'hand': 'right', 'at': 0.3, 'action': 'wave'}])[42]['right']
        self.assertGreater(arm['elbow']['y'] - arm['shoulder']['y'], 80)
        self.assertLess(arm['hand']['y'], arm['shoulder']['y'] + 10)

    def test_a_pointing_finger_aims_at_the_side_it_points_to(self):
        arm = pose_frames([{'hand': 'left', 'at': 0.3, 'to': [120, 1060], 'pose': 'point'}])[55]['left']
        self.assertGreater(abs(arm['wristAngle']), 2.2)  # radians: straight left is pi, straight up is -pi/2

    def test_the_whole_body_takes_part(self):
        frames = pose_frames([{'hand': 'right', 'at': 0.5, 'to': [860, 1000]}])
        still, reached = frames[10], frames[50]
        self.assertGreater(still['right']['shoulder']['y'] - reached['right']['shoulder']['y'], 8)
        self.assertGreater(reached['chest']['x'], still['chest']['x'] + 4)
        # Eyes go to the target before the hand gets going.
        hand_start = next(i for i, f in enumerate(frames) if distance(f['right']['hand'], still['right']['hand']) > 40)
        eyes_start = next(i for i, f in enumerate(frames) if f['gaze'] > 0.5)
        self.assertLess(eyes_start, hand_start)

    def test_an_unreachable_target_keeps_the_arm_whole(self):
        pose = pose_frames([{'hand': 'right', 'at': 0, 'to': [1080, 100]}])[-1]['right']
        self.assertLess(distance(pose['shoulder'], pose['hand']), reels.ARM_REACH + 1)


class CharacterBriefTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.brand_dir = self.root / 'COPPER-KETTLE-CAFE'
        shutil.copytree(REPO / 'examples/BRANDS/COPPER-KETTLE-CAFE', self.brand_dir)
        self.post = self.brand_dir / 'Building/character'
        self.post.mkdir(parents=True)

    def brief(self, character, mode='story-short'):
        return {'brand': 'copper-kettle-cafe', 'mode': mode, 'feed_role': 'L', 'feed_override': True, 'show_logo_outro': False,
                'cover': {'headline': 'Warm pour at noon', 'background': '#F3EBDD'},
                'clips': [{'duration': 1.5, 'headline': 'Morning at the counter', 'character': character}]}

    def errors(self, character, **kw):
        return '\n'.join(validate_reel_brief(self.brief(character, **kw), base_dir=self.post, brands_dir=self.root)[2])

    def test_reach_limit_matches_the_rig(self):
        bones = dict(re.findall(r'export const (UPPER|LOWER|SHOULDER) = (\d+)', RIG.read_text(encoding='utf-8')))
        self.assertEqual(reels.ARM_REACH, int(bones['UPPER']) + int(bones['LOWER']))
        self.assertEqual(reels.SHOULDER_HALF, int(bones['SHOULDER']))

    def test_brief_accepts_moves_and_explains_mistakes(self):
        self.assertEqual(self.errors({'moves': MOVES}), '')
        for character, word in (
            ({'moves': [{'hand': 'third', 'at': 0, 'action': 'wave'}]}, 'hand'),
            ({'moves': [{'hand': 'left', 'at': 9, 'action': 'wave'}]}, 'at'),
            ({'moves': [{'hand': 'left', 'at': 0, 'action': 'fly'}]}, 'action'),
            ({'moves': [{'hand': 'right', 'at': 0, 'to': [1060, 200]}]}, 'reach'),
            ({'moves': MOVES, 'parts': {'hand': {'source': 'missing.png', 'pivot': [0, 0]}}}, 'missing.png'),
        ):
            with self.subTest(word=word):
                self.assertIn(word, self.errors(character))
        self.assertIn('footage-edit', self.errors({'moves': MOVES}, mode='footage-edit'))

    def test_brand_bans_on_people_are_respected(self):
        path = self.brand_dir / 'brand.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        for ban, blocked in (('people', True), ('hands', True), ('faces', False)):
            path.write_text(json.dumps({**data, 'art_bans': [ban]}), encoding='utf-8')
            self.assertEqual('art_bans' in self.errors({'moves': MOVES}), blocked, ban)
        brand, brief, _ = validate_reel_brief(self.brief({'moves': MOVES}), brands_dir=self.root)
        job = reels._build_remotion_job(brand, brief, self.post, self.post / 'x.mp4')
        self.assertFalse(job['props']['scenes'][0]['character']['face'])

    @unittest.skipUnless((reels.RENDERER / 'node_modules').is_dir(), 'renderer not installed')
    def test_rendered_hand_moves_to_its_target(self):
        moves = [{'hand': 'right', 'at': 0.3, 'to': [820, 960]}]
        path = self.post / 'reel-brief.json'
        path.write_text(json.dumps(self.brief({'skin': '#00FF00', 'moves': moves})), encoding='utf-8')
        video = render_reel(path, brands_dir=self.root)['video']
        # The palm starts at the wrist and the sleeve covers its first part, so look past the cuff.
        arm = pose_frames(moves, seconds=1.4)[39]['right']
        self.assertLess(math.dist((arm['hand']['x'], arm['hand']['y']), (820, 960)), 4)
        palm = (round(arm['hand']['x'] + 48 * math.cos(arm['wristAngle'])), round(arm['hand']['y'] + 48 * math.sin(arm['wristAngle'])))
        seen = []
        for at in (0.1, 1.3):
            out = self.root / 'frame.png'
            subprocess.run(['ffmpeg', '-y', '-ss', str(at), '-i', video, '-frames:v', '1', str(out)], check=True, capture_output=True)
            with Image.open(out) as im:
                # The headline must stand out from the scene colour.
                low, high = im.convert('L').crop((80, 335, 900, 420)).getextrema()
                if at > 1:
                    self.assertGreater(high - low, 80)
                r, g, b = im.convert('RGB').getpixel(palm)
            seen.append(g > 180 and r < 90 and b < 90)
        self.assertEqual(seen, [False, True])


if __name__ == '__main__':
    unittest.main()
