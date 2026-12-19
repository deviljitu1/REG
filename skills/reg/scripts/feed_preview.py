"""Render Instagram feed pattern previews as SVG layout diagrams.

These are schematic previews for choosing a feed pattern, not post artwork.
Shown during brand setup, re-coloured with the brand's own palette.
A feed theme has 2, 3 or 4 colours, never more; roles fold onto the
theme's colours using colour_folds in feed-patterns.json.
"""

import argparse
import json
from pathlib import Path
from xml.sax.saxutils import escape

SKILL = Path(__file__).resolve().parents[1]
PATTERNS_PATH = SKILL / 'references/feed-patterns.json'
DEFAULT_OUT = SKILL / 'assets/feed-patterns'

TILE_W, TILE_H, GAP = 120, 160, 4
GRID_W = TILE_W * 3 + GAP * 2
GRID_H = TILE_H * 3 + GAP * 2
FRAME_ROTATION = 'LDSA'


def load_patterns(path: Path = PATTERNS_PATH) -> dict:
    return json.loads(path.read_text(encoding='utf-8'))


def _luminance(hex_colour: str) -> float:
    r, g, b = (int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _ink_hex(fill: str, palette: dict) -> str:
    """Theme colour that contrasts most with a fill, so marks never add a new colour."""
    colours = sorted(set(palette.values()), key=_luminance)
    return colours[-1] if _luminance(fill) < 0.5 else colours[0]


def _ink(role: str, palette: dict) -> str:
    return _ink_hex(palette[role], palette)


def palette_for(palette: dict, colours: int = 4) -> dict:
    """Map every role to one of the theme's 2-4 colours using colour_folds."""
    data = load_patterns()
    if colours not in (2, 3, 4):
        raise ValueError(f'A feed theme uses 2, 3 or 4 colours, not {colours}.')
    base = dict(data['preview_palette'])
    base.update({k: v for k, v in palette.items() if v and k in base})
    fold = data['colour_folds'][str(colours)]
    return {role: base[target] for role, target in fold.items()}


def patterns_for(colours: int = 4) -> list[dict]:
    """Patterns that work with this many theme colours."""
    if colours not in (2, 3, 4):
        raise ValueError(f'A feed theme uses 2, 3 or 4 colours, not {colours}.')
    return [p for p in load_patterns()['patterns'] if p['min_colours'] <= colours]


def _puzzle(palette: dict, x0: int, y0: int) -> list[str]:
    """One picture across all 9 tiles, with the grid gaps drawn over it."""
    cx, cy = x0 + GRID_W * 0.62, y0 + GRID_H * 0.42
    parts = [
        f'<rect x="{x0}" y="{y0}" width="{GRID_W}" height="{GRID_H}" fill="{palette["S"]}"/>',
        f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{GRID_W * 0.22:.0f}" fill="{palette["A"]}"/>',
        f'<rect x="{x0}" y="{y0 + GRID_H * 0.68:.0f}" width="{GRID_W}" height="{GRID_H * 0.32:.0f}" fill="{palette["D"]}"/>',
        f'<rect x="{x0 + 18}" y="{y0 + 30}" width="{GRID_W * 0.5:.0f}" height="12" rx="3" fill="{_ink("S", palette)}" opacity="0.6"/>',
    ]
    for n in (1, 2):
        parts.append(f'<rect x="{x0 + n * (TILE_W + GAP) - GAP}" y="{y0}" width="{GAP}" height="{GRID_H}" fill="#FFFFFF"/>')
        parts.append(f'<rect x="{x0}" y="{y0 + n * (TILE_H + GAP) - GAP}" width="{GRID_W}" height="{GAP}" fill="#FFFFFF"/>')
    return parts


def _photo(palette: dict, x: int, y: int) -> list[str]:
    """Photo post: a simple landscape mark (sun and hill) on the secondary colour."""
    return [
        f'<rect x="{x}" y="{y}" width="{TILE_W}" height="{TILE_H}" fill="{palette["S"]}"/>',
        f'<circle cx="{x + TILE_W * 0.7:.0f}" cy="{y + TILE_H * 0.32:.0f}" r="14" fill="{palette["L"]}"/>',
        f'<path d="M{x} {y + TILE_H} L{x + TILE_W * 0.38:.0f} {y + TILE_H * 0.55:.0f} L{x + TILE_W * 0.62:.0f} {y + TILE_H * 0.78:.0f} '
        f'L{x + TILE_W * 0.8:.0f} {y + TILE_H * 0.62:.0f} L{x + TILE_W} {y + TILE_H * 0.85:.0f} L{x + TILE_W} {y + TILE_H} Z" fill="{_ink("S", palette)}"/>',
    ]


def layout_for(pattern: dict, colours: int = 4) -> str:
    """The pattern's 9-post layout for this many theme colours."""
    return pattern.get('layouts_by_colours', {}).get(str(colours), pattern['layout'])


def _grid(pattern: dict, palette: dict, x0: int, y0: int, colours: int = 4) -> list[str]:
    layout = layout_for(pattern, colours)
    if set(layout) == {'Z'}:
        return _puzzle(palette, x0, y0)
    parts = []
    for i, role in enumerate(layout):
        col, row = i % 3, i // 3
        x = x0 + col * (TILE_W + GAP)
        y = y0 + row * (TILE_H + GAP)
        if role == 'P':
            parts.append(f'<rect x="{x}" y="{y}" width="{TILE_W}" height="{TILE_H}" fill="{palette["A"]}"/>')
            parts.append(f'<rect x="{x}" y="{y + TILE_H * 0.7:.0f}" width="{TILE_W}" height="{TILE_H * 0.3:.0f}" fill="{palette["D"]}"/>')
            if col == 0:
                parts.append(f'<rect x="{x + 16}" y="{y + 24}" width="{TILE_W * 2}" height="8" rx="2" fill="{_ink("A", palette)}" opacity="0.6"/>')
            continue
        if role == 'F':
            inner = FRAME_ROTATION[i % len(FRAME_ROTATION)]
            parts.append(f'<rect x="{x}" y="{y}" width="{TILE_W}" height="{TILE_H}" fill="{palette["L"]}"/>')
            parts.append(f'<rect x="{x + 11}" y="{y + 11}" width="{TILE_W - 22}" height="{TILE_H - 22}" rx="2" fill="{palette[inner]}"/>')
            ink = _ink(inner, palette)
            parts.append(f'<rect x="{x + 22}" y="{y + 26}" width="{TILE_W * 0.5:.0f}" height="6" rx="2" fill="{ink}" opacity="0.55"/>')
            continue
        if role == 'H':
            band = 'ASD'[(i + i // 3) % 3]
            parts.append(f'<rect x="{x}" y="{y}" width="{TILE_W}" height="{TILE_H}" fill="{palette["L"]}"/>')
            parts.append(f'<rect x="{x}" y="{y + TILE_H * 0.6:.0f}" width="{TILE_W}" height="{TILE_H * 0.4:.0f}" fill="{palette[band]}"/>')
            ink = _ink('L', palette)
            parts.append(f'<rect x="{x + 17}" y="{y + 26}" width="{TILE_W * 0.52:.0f}" height="7" rx="2" fill="{ink}" opacity="0.55"/>')
            parts.append(f'<rect x="{x + 17}" y="{y + 40}" width="{TILE_W * 0.34:.0f}" height="5" rx="2" fill="{ink}" opacity="0.4"/>')
            continue
        if role == 'T':
            parts.append(f'<rect x="{x}" y="{y}" width="{TILE_W}" height="{TILE_H}" fill="{palette["L"]}"/>')
            parts.append(f'<rect x="{x + 17}" y="{y + 30}" width="{TILE_W * 0.66:.0f}" height="12" rx="2" fill="{palette["A"]}"/>')
            parts.append(f'<rect x="{x + 17}" y="{y + 48}" width="{TILE_W * 0.44:.0f}" height="12" rx="2" fill="{palette["A"]}"/>')
            continue
        if role == 'I':
            parts.extend(_photo(palette, x, y))
            continue
        parts.append(f'<rect x="{x}" y="{y}" width="{TILE_W}" height="{TILE_H}" fill="{palette[role]}"/>')
        ink = _ink(role, palette)
        parts.append(f'<rect x="{x + 17}" y="{y + 26}" width="{TILE_W * 0.52:.0f}" height="7" rx="2" fill="{ink}" opacity="0.55"/>')
        parts.append(f'<rect x="{x + 17}" y="{y + 40}" width="{TILE_W * 0.34:.0f}" height="5" rx="2" fill="{ink}" opacity="0.4"/>')
    return parts


def render_pattern_svg(pattern: dict, palette: dict, colours: int = 4) -> str:
    """One pattern: 3x3 grid plus its name, rule and sturdiness."""
    pal = palette_for(palette, colours)
    width, height = GRID_W + 32, GRID_H + 120
    name = escape(pattern['name'])
    rule = escape(pattern['rule'])
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">',
        f'<title>{name}</title>',
        f'<desc>{escape(pattern["description"])}</desc>',
        f'<rect width="{width}" height="{height}" rx="12" fill="#FFFFFF"/>',
        *_grid(pattern, pal, 16, 16, colours),
        f'<text x="16" y="{GRID_H + 46}" font-family="Arial, sans-serif" font-size="18" font-weight="bold" fill="#1F1F1F">{name}</text>',
        f'<text x="16" y="{GRID_H + 70}" font-family="Arial, sans-serif" font-size="12" fill="#5E5E5E">Holds up if posts change: {escape(pattern["sturdiness"])}</text>',
    ]
    for n, line in enumerate(_wrap(rule, 58)):
        parts.append(f'<text x="16" y="{GRID_H + 92 + n * 16}" font-family="Arial, sans-serif" font-size="12" fill="#3D3D3D">{line}</text>')
    parts.append('</svg>')
    return '\n'.join(parts)


def _wrap(text: str, width: int) -> list[str]:
    lines, line = [], ''
    for word in text.split():
        if line and len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = f'{line} {word}'.strip()
    if line:
        lines.append(line)
    return lines[:2]


def render_overview_svg(patterns: list[dict], palette: dict, colours: int = 4) -> str:
    """All patterns on one numbered sheet, 3 per row, for choosing at setup."""
    pal = palette_for(palette, colours)
    scale = 0.5
    cell_w, cell_h = int(GRID_W * scale) + 40, int(GRID_H * scale) + 64
    cols = 3
    rows = (len(patterns) + cols - 1) // cols
    width, height = cols * cell_w + 20, rows * cell_h + 20
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">',
        f'<title>Instagram feed patterns for {colours} colours</title>',
        f'<rect width="{width}" height="{height}" fill="#FFFFFF"/>',
    ]
    for i, pattern in enumerate(patterns):
        x0 = 20 + (i % cols) * cell_w
        y0 = 20 + (i // cols) * cell_h
        parts.append(f'<g transform="translate({x0} {y0}) scale({scale})">')
        parts.extend(_grid(pattern, pal, 0, 0, colours))
        parts.append('</g>')
        label = escape(f'{i + 1}. {pattern["name"]}')
        parts.append(f'<text x="{x0}" y="{y0 + int(GRID_H * scale) + 22}" font-family="Arial, sans-serif" font-size="14" font-weight="bold" fill="#1F1F1F">{label}</text>')
        parts.append(f'<text x="{x0}" y="{y0 + int(GRID_H * scale) + 40}" font-family="Arial, sans-serif" font-size="11" fill="#5E5E5E">Holds up if posts change: {escape(pattern["sturdiness"])}</text>')
    parts.append('</svg>')
    return '\n'.join(parts)


def write_previews(out_dir: Path, palette: dict | None = None, colours: int = 4) -> list[Path]:
    """Write one SVG per pattern usable with this many colours, plus all-patterns.svg."""
    data = load_patterns()
    pal = palette or data['preview_palette']
    patterns = patterns_for(colours)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for pattern in patterns:
        path = out_dir / f'{pattern["id"]}.svg'
        path.write_text(render_pattern_svg(pattern, pal, colours) + '\n', encoding='utf-8')
        written.append(path)
    overview = out_dir / 'all-patterns.svg'
    overview.write_text(render_overview_svg(patterns, pal, colours) + '\n', encoding='utf-8')
    written.append(overview)
    return written


def _parse_palette(raw: str | None) -> dict | None:
    if not raw:
        return None
    pairs = (item.split('=', 1) for item in raw.split(','))
    return {k.strip().upper(): v.strip() for k, v in pairs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=DEFAULT_OUT)
    parser.add_argument('--palette', help='Theme colours by role, e.g. L=#F3EBDD,D=#3B2A20,A=#C2673F,S=#A8B59A')
    parser.add_argument('--colours', type=int, choices=(2, 3, 4),
                        help='Number of theme colours. Default: write 2-colours/, 3-colours/ and 4-colours/ sets.')
    parser.add_argument('--brand', help="Brand id: preview in the brand's colours into BRANDS/<SLUG>/Brand/feed/previews/")
    parser.add_argument('--brands-dir', type=Path)
    args = parser.parse_args()
    if args.brand:
        from brand import BrandError, find_brands_dir, load_brand
        from feed_theme import palette_roles
        try:
            brand = load_brand(args.brand, find_brands_dir(args.brands_dir))
        except BrandError as error:
            parser.exit(2, f'{error}\n')
        colours = args.colours or (brand.get('feed_theme') or {}).get('colours', 3)
        out = brand['_dir'] / 'Brand/feed/previews'
        written = write_previews(out, palette_roles(brand, colours), colours)
        print(f'Wrote {len(written)} feed pattern previews for {colours} colours to {out}')
        return
    palette = _parse_palette(args.palette)
    counts = [args.colours] if args.colours else [2, 3, 4]
    for n in counts:
        out = args.out if args.colours else args.out / f'{n}-colours'
        written = write_previews(out, palette, n)
        print(f'Wrote {len(written)} feed pattern previews for {n} colours to {out}')


if __name__ == '__main__':
    main()
