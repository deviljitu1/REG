"""Render a 3-column Instagram profile grid preview from real scheduled post covers."""

import argparse
import json
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps

SKILL = Path(__file__).resolve().parents[1]
REPO = SKILL.parents[1]
REG_SCRIPTS = REPO / 'skills/reg/scripts'
if str(REG_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(REG_SCRIPTS))

from brand import BrandError, find_brands_dir, load_brand, utf8_output

TILE_W, TILE_H, GAP = 324, 405, 8  # Exact 4:5 (0.8) ratio thumbnails
FOOTER_H = 34
PADDING = 20


def _find_post_cover(brand_dir: Path, slug: str) -> Path | None:
    """Locate the newest slide-01 PNG/JPG in Output/<slug>/ or Building/<slug>/."""
    for area in ('Output', 'Building'):
        folder = brand_dir / area / slug
        if not folder.is_dir():
            continue
        direct = folder / 'slide-01.png'
        if direct.is_file():
            return direct
        versioned = sorted(folder.glob('slide-01-v*.png'))
        if versioned:
            return versioned[-1]
        jpgs = sorted(folder.glob('slide-01*.jpg'))
        if jpgs:
            return jpgs[-1]
    return None


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in (
        'C:/Windows/Fonts/arial.ttf',
        'C:/Windows/Fonts/segoeui.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
    ):
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def render_grid_preview(
    brand: dict,
    schedule_posts: list[dict],
    out_path: Path,
    newest_first: bool = True,
) -> Path:
    """Compose a 3-column Instagram grid mockup using each scheduled post's cover art."""
    if not schedule_posts:
        raise ValueError('Schedule has no posts to preview.')

    ordered = list(reversed(schedule_posts)) if newest_first else list(schedule_posts)
    cols = 3
    rows = (len(ordered) + cols - 1) // cols
    cell_h = TILE_H + FOOTER_H
    width = PADDING * 2 + cols * TILE_W + (cols - 1) * GAP
    height = PADDING * 2 + 44 + rows * cell_h + (rows - 1) * GAP

    canvas = Image.new('RGB', (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)
    title_font = _load_font(18)
    label_font = _load_font(12)

    header = f"{brand['name']} — Instagram Grid Preview ({len(ordered)} posts, newest top-left)"
    draw.text((PADDING, PADDING + 4), header, fill=(31, 31, 31), font=title_font)

    palette_roles = (brand.get('feed_theme') or {}).get('roles', {})
    y_start = PADDING + 44

    for idx, entry in enumerate(ordered):
        col, row = idx % cols, idx // cols
        x = PADDING + col * (TILE_W + GAP)
        y = y_start + row * (cell_h + GAP)
        slug = entry.get('post_folder') or entry.get('slug') or ''
        cover = _find_post_cover(brand['_dir'], slug) if slug else None

        if cover is not None:
            tile = ImageOps.exif_transpose(Image.open(cover)).convert('RGB')
            tile = ImageOps.fit(tile, (TILE_W, TILE_H), method=Image.Resampling.LANCZOS)
            canvas.paste(tile, (x, y))
        else:
            role = entry.get('effective_feed_role') or entry.get('feed_role') or 'L'
            bg_hex = entry.get('recommended_background') or palette_roles.get(role) or '#EBEBEB'
            draw.rectangle([x, y, x + TILE_W, y + TILE_H], fill=bg_hex, outline=(210, 210, 210))
            draw.text((x + 16, y + TILE_H // 2 - 8), 'Cover pending', fill=(80, 80, 80), font=label_font)

        date_str = entry.get('scheduled_date') or entry.get('date') or f'Slot {idx + 1}'
        day_str = (entry.get('weekday') or '')[:3]
        time_str = entry.get('scheduled_time_ist') or entry.get('suggested_time') or ''
        fmt_tag = (entry.get('format') or '')[:1].upper()
        role_tag = entry.get('feed_role') or ''
        meta = f"{day_str} {date_str[5:]} • {time_str.replace(' IST', '')} • {fmt_tag}/{role_tag}".strip(' •')
        draw.text((x + 2, y + TILE_H + 6), meta[:44], fill=(65, 65, 65), font=label_font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=92)
    return out_path


def _resolve_schedule(brand_dir: Path, schedule_arg: Path | None) -> list[dict]:
    if schedule_arg:
        data = json.loads(Path(schedule_arg).read_text(encoding='utf-8-sig'))
        return data.get('posts') or data.get('entries') or []
    candidates = sorted((brand_dir / 'Strategy').glob('*schedule*.json'))
    if not candidates:
        raise ValueError(f'No *schedule*.json found in {brand_dir / "Strategy"}. Run content_calendar.py schedule --write first.')
    data = json.loads(candidates[-1].read_text(encoding='utf-8-sig'))
    return data.get('posts') or data.get('entries') or []


def main():
    utf8_output()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('brand', help='Brand id, e.g. copper-kettle-cafe')
    parser.add_argument('--schedule', type=Path, help='Path to a Strategy/*schedule*.json file')
    parser.add_argument('--out', type=Path, help='Output image path (default: Brand/feed/grid-preview.jpg)')
    parser.add_argument('--chronological', action='store_true', help='Order oldest top-left instead of newest top-left')
    parser.add_argument('--brands-dir', type=Path)
    args = parser.parse_args()

    try:
        brand = load_brand(args.brand, find_brands_dir(args.brands_dir))
    except BrandError as error:
        parser.exit(2, f'{error}\n')

    try:
        posts = _resolve_schedule(brand['_dir'], args.schedule)
        out_path = args.out or (brand['_dir'] / 'Brand/feed/grid-preview.jpg')
        written = render_grid_preview(brand, posts, out_path, newest_first=not args.chronological)
    except ValueError as error:
        parser.exit(2, f'{error}\n')
    print(f'Wrote {written} ({len(posts)} tiles)')


if __name__ == '__main__':
    main()
