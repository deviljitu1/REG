#!/usr/bin/env python
"""Photo check: assemble key artwork/photos and scene stills with large index badges for owner review before video render.

Usage:
  python photo_check.py <out.png> "<Title>" --pictures a.png b.png ... --scenes s1.png s2.png ...

Pictures are numbered P1, P2 ... and scenes 1, 2 ... so feedback can reference exact frame numbers.
"""

import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for f in (
        'C:/Windows/Fonts/arialbd.ttf',
        'C:/Windows/Fonts/arial.ttf',
        'arialbd.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
        'DejaVuSans-Bold.ttf',
    ):
        if Path(f).is_file() or '/' not in f:
            try:
                return ImageFont.truetype(f, size)
            except OSError:
                continue
    return ImageFont.load_default()


def build_photo_check(
    out_path: Path,
    title: str,
    pictures: list[str] | None = None,
    scenes: list[str] | None = None,
    scene_aspect: float = 16 / 9,
) -> Path:
    pics = list(pictures or [])
    scns = list(scenes or [])
    W, G = 2400, 24
    rows: list[tuple] = []
    y = 130

    def block(label: str, files: list[str], cols: int, ratio: float, tag: str) -> None:
        nonlocal y
        if not files:
            return
        rows.append((label, None, 40, y))
        y += 80
        w = (W - G * (cols + 1)) // cols
        h = int(w * ratio)
        for i, fpath in enumerate(files):
            rows.append((f'{tag}{i + 1}', fpath, G + i % cols * (w + G), y + i // cols * (h + G), w, h))
        y += -(-len(files) // cols) * (h + G) + 30

    block('Pictures', pics, 4, 0.85, 'P')
    block('Scenes, in order', scns, 6, scene_aspect, '')

    S = Image.new('RGB', (W, max(y, 240)), '#f4f4f2')
    d = ImageDraw.Draw(S)
    d.text((40, 36), title, font=_load_font(64), fill='#111111')
    badge_font = _load_font(54)
    hdr_font = _load_font(46)

    for r in rows:
        if r[1] is None:
            d.text((r[2], r[3]), r[0], font=hdr_font, fill='#111111')
            continue
        n, fpath, x, yy, w, h = r
        with Image.open(fpath) as opened:
            im = opened.convert('RGBA')
        im.thumbnail((w, h), Image.Resampling.LANCZOS)
        d.rectangle((x, yy, x + w, yy + h), fill='#dddcd8')
        S.paste(im, (x + (w - im.width) // 2, yy + (h - im.height) // 2), im)
        tw = int(d.textlength(n, font=badge_font))
        d.rectangle((x, yy, x + tw + 32, yy + 74), fill='#111111')
        d.text((x + 16, yy + 6), n, font=badge_font, fill='white')

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    S.save(out_path)
    print(f'{out_path} {S.size} {len(pics)} pictures, {len(scns)} scenes')
    return out_path


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('out', type=Path)
    ap.add_argument('title')
    ap.add_argument('--pictures', nargs='*', default=[])
    ap.add_argument('--scenes', nargs='*', default=[])
    ap.add_argument('--scene-ratio', type=float, default=16 / 9, help='Height/width ratio for scene cells (default 16/9 = vertical 9:16)')
    a = ap.parse_args()
    build_photo_check(a.out, a.title, a.pictures, a.scenes, scene_aspect=a.scene_ratio)


if __name__ == '__main__':
    main()
