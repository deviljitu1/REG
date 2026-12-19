"""Check ordered PNGs against a REG plan. Visual review completes acceptance."""
import argparse
import json
from pathlib import Path

from PIL import Image


def check(plan, folder):
    canvas = plan['requested_canvas']
    expected = (canvas['width'], canvas['height'])
    issues = []
    names = {f"slide-{slide['slide']:02}.png" for slide in plan['slides']}
    for name in sorted(names.symmetric_difference(p.name for p in folder.glob('slide-*.png'))):
        issues.append(f'Missing or unexpected slide: {name}')
    for name in sorted(names):
        path = folder / name
        if path.is_file():
            try:
                with Image.open(path) as image:
                    image.load()
                    if image.format != 'PNG' or image.size != expected:
                        issues.append(f'{name}: expected PNG {expected}, found {image.format} {image.size}')
            except OSError as error:
                issues.append(f'{name}: {error}')
    return issues


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    issues = check(json.loads(args.plan.read_text(encoding='utf-8-sig')), args.folder)
    if issues:
        raise SystemExit('Preview only\n' + '\n'.join(issues))
    print('File checks passed. Inspect each slide against the approved copy and visual brief.')
