"""Render a 3-column Instagram profile grid preview from real scheduled post covers."""

import argparse
from pathlib import Path
import re
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps

SKILL = Path(__file__).resolve().parents[1]
REG_SCRIPTS = SKILL.parent / 'reg/scripts'
if not REG_SCRIPTS.is_dir():
    sys.exit(f'Install the reg skill next to content-calendar: {REG_SCRIPTS} was not found.')
if str(REG_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(REG_SCRIPTS))

from brand import BrandError, find_brands_dir, load_brand, utf8_output
from calendar_slots import schedule_entries
from content_calendar import pick_schedule

TILE_W, TILE_H, GAP = 324, 432, 8  # 3:4, how the profile grid crops posts (same as REG's feed previews)
FOOTER_H = 34
PADDING = 20
COVER = re.compile(r'^(?:slide-01|cover)(?:-v(\d+))?\.(png|jpe?g)$', re.IGNORECASE)
CLOCK = re.compile(r'\d{1,2}:\d{2}(?:\s*[AP]M)?', re.IGNORECASE)


def _find_post_cover(brand_dir: Path, slug: str) -> Path | None:
    """The newest slide-01 image in Output/<slug>/, else Building/<slug>/ (v10 is newer than v9)."""
    for area in ('Output', 'Building'):
        folder = brand_dir / area / slug
        if not folder.is_dir():
            continue
        found = [(m.group(2).lower() == 'png', int(m.group(1) or 0), p)
                 for p in folder.iterdir() if p.is_file() and (m := COVER.match(p.name))]
        if found:
            return max(found)[2]
    return None


def text_on(background: str) -> tuple[int, int, int]:
    """Near-black or white, whichever reads better on this #RRGGBB tile."""
    channels = [int(background[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return (255, 255, 255) if 1.05 / (luminance + 0.05) > (luminance + 0.05) / 0.05 else (0, 0, 0)


def tile_caption(entry: dict, slot: int) -> str:
    """'Mon 01-04 • 11:30 AM • Carousel • D' (the time without its planning note)."""
    day = entry.get('scheduled_date') or entry.get('date') or ''
    when = f"{(entry.get('weekday') or '')[:3]} {day[5:]}".strip() or f'Slot {slot}'
    clock = CLOCK.search(entry.get('scheduled_time_ist') or entry.get('suggested_time') or '')
    fmt = (entry.get('format') or '').lower()
    if entry.get('visual_type') == 'original-photo':
        label = 'Photo Carousel' if fmt == 'carousel' else 'Photo'
    else:
        label = fmt.capitalize()
    role = entry.get('effective_feed_role') or entry.get('feed_role') or ''
    parts = [when, clock.group().strip() if clock else 'time to confirm', label, role]
    return ' • '.join(p for p in parts if p)


def _draw_format_badge(canvas: Image.Image, x: int, y: int, fmt: str) -> None:
    """Draw a subtle top-right Instagram-style badge on carousel and reel tiles."""
    if fmt not in ('carousel', 'reel'):
        return
    overlay = canvas.convert('RGBA')
    d = ImageDraw.Draw(overlay)
    bx, by, bs = x + TILE_W - 36, y + 10, 26
    d.rounded_rectangle([bx, by, bx + bs, by + bs], radius=7, fill=(18, 18, 18, 165))
    if fmt == 'carousel':
        d.rounded_rectangle([bx + 8, by + 5, bx + 20, by + 17], radius=2, outline=(255, 255, 255, 220), width=2)
        d.rounded_rectangle([bx + 5, by + 9, bx + 17, by + 21], radius=2, fill=(18, 18, 18, 220), outline=(255, 255, 255, 245), width=2)
    else:
        d.polygon([(bx + 9, by + 6), (bx + 9, by + 20), (bx + 20, by + 13)], fill=(255, 255, 255, 245))
    canvas.paste(Image.alpha_composite(overlay, Image.new('RGBA', overlay.size, (0, 0, 0, 0))).convert('RGB'))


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
            draw.text((x + 16, y + TILE_H // 2 - 8), 'Cover pending', fill=text_on(bg_hex), font=label_font)

        _draw_format_badge(canvas, x, y, (entry.get('format') or '').lower())
        draw.text((x + 2, y + TILE_H + 6), tile_caption(entry, idx + 1), fill=(65, 65, 65), font=label_font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=92)
    return out_path


def _resolve_schedule(brand: dict, schedule_arg: Path | None) -> list[dict]:
    return schedule_entries(pick_schedule(brand, schedule_arg)[1])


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
        posts = _resolve_schedule(brand, args.schedule)
        out_path = args.out or (brand['_dir'] / 'Brand/feed/grid-preview.jpg')
        written = render_grid_preview(brand, posts, out_path, newest_first=not args.chronological)
    except ValueError as error:
        parser.exit(2, f'{error}\n')
    print(f'Wrote {written} ({len(posts)} tiles)')


if __name__ == '__main__':
    main()
