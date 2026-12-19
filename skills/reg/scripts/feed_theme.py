"""Instagram feed themes: which colour role the next post should take.

A brand's feed_theme (in brand.json) names a pattern from
references/feed-patterns.json, 2-4 colours and their hexes by role
(L light, D dark, A brand accent, S secondary). Approved posts are logged
in Output/feed-log.json, oldest first, so REG can keep the grid clean.
"""

import json
from pathlib import Path

from feed_preview import layout_for, load_patterns

COLOUR_ROLES = ('L', 'D', 'A', 'S', 'N')
ROLES_BY_COUNT = {2: ('L', 'A'), 3: ('L', 'D', 'A'), 4: ('L', 'D', 'A', 'S')}
ROTATION = ('L', 'D', 'S', 'A')
LOG_NAME = 'feed-log.json'


def _luminance(hex_colour: str) -> float:
    r, g, b = (int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def palette_roles(brand: dict, colours: int | None = None) -> dict:
    """Theme hexes by role: feed_theme.roles when set, else guessed from the brand palette.

    colours (2-4) picks how many roles to guess before a theme is saved; default 3.
    """
    theme = brand.get('feed_theme') or {}
    if theme.get('roles') and colours in (None, theme.get('colours')):
        return dict(theme['roles'])
    colours = colours or theme.get('colours', 3)
    palette = brand.get('palette', {})
    avoid = {c.upper() for c in palette.get('avoid_full_canvas', [])}
    preview = load_patterns()['preview_palette']
    primary = palette.get('primary')
    accents = [c for c in palette.get('accents', []) if c]
    if primary and primary.upper() not in avoid:
        accent = primary
    else:
        accent = accents[0] if accents else (primary or preview['A'])
    rest = sorted({c for c in [primary, *accents] if c and c != accent}, key=_luminance)
    roles = {'A': accent, 'L': preview['L'], 'D': preview['D'], 'S': preview['S']}
    if rest and _luminance(rest[-1]) >= 0.6:
        roles['L'] = rest.pop()
    if rest and _luminance(rest[0]) <= 0.4:
        roles['D'] = rest.pop(0)
    if rest:
        roles['S'] = rest[0]
    return {role: roles[role] for role in ROLES_BY_COUNT[colours]}


def _log_path(brand: dict) -> Path:
    return brand['_dir'] / 'Output' / LOG_NAME


def read_log(brand: dict) -> list[dict]:
    path = _log_path(brand)
    if not path.is_file():
        return []
    return json.loads(path.read_text(encoding='utf-8-sig'))


def append_log(brand: dict, entry: dict) -> None:
    log = read_log(brand) + [entry]
    path = _log_path(brand)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(log, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def _pattern(theme: dict) -> dict:
    for pattern in load_patterns()['patterns']:
        if pattern['id'] == theme['pattern']:
            return pattern
    raise ValueError(f'Unknown feed pattern {theme["pattern"]!r}.')


def _fold(role: str, colours: int) -> str:
    fold = load_patterns()['colour_folds'][str(colours)]
    return fold.get(role, role)


def next_role(brand: dict, log: list[dict]) -> str | None:
    """The role the next post should take, or None when the brand has no feed theme.

    Instagram shows the newest post top-left. A pattern's 9-letter layout is the
    grid as seen (index 0 = top-left), so posts in each cycle of nine fill it from
    the bottom-right: post k of the cycle (k = len(log) % 9) takes layout[8 - k].
    Colour roles fold onto the theme's 2-4 colours; I, F, H, P, Z and T are
    content roles and come back unchanged.

    soft-rotation instead picks a role that differs from the last post and keeps
    the brand accent (A) to at most accent_max_per_3 in any three posts in a row.
    """
    theme = brand.get('feed_theme')
    if not theme:
        return None
    colours = theme['colours']
    layout = layout_for(_pattern(theme), colours)
    planned = layout[8 - len(log) % 9]
    planned = _fold(planned, colours) if planned in COLOUR_ROLES else planned
    if theme['pattern'] != 'soft-rotation':
        return planned

    cap = theme.get('accent_max_per_3', 1)
    recent = [e.get('role') for e in log[-2:]]
    last = recent[-1] if recent else None
    options = [planned] + [_fold(r, colours) for r in ROTATION]
    for role in options:
        if role != last and not (role == 'A' and recent.count('A') + 1 > cap):
            return role
    return 'L'


def main():
    import argparse
    from brand import BrandError, find_brands_dir, load_brand, utf8_output

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('next', 'log', 'roles'))
    parser.add_argument('brand')
    parser.add_argument('--brands-dir', type=Path)
    args = parser.parse_args()
    utf8_output()
    try:
        brand = load_brand(args.brand, find_brands_dir(args.brands_dir))
    except BrandError as error:
        parser.exit(2, f'{error}\n')
    if args.command == 'log':
        print(json.dumps(read_log(brand), ensure_ascii=False, indent=2))
    elif args.command == 'roles':
        print(json.dumps(palette_roles(brand), indent=2))
    else:
        role = next_role(brand, read_log(brand))
        if role is None:
            parser.exit(1, 'This brand has no feed_theme yet: choose one at brand setup.\n')
        hex_value = brand['feed_theme']['roles'].get(role)
        print(f'{role} {hex_value}' if hex_value else role)


if __name__ == '__main__':
    main()
