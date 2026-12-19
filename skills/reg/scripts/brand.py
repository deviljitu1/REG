"""Load, check and save REG brand profiles.

Each brand lives in BRANDS/<SLUG>/ (the id in capital letters) with
brand.json, CLIENT.md and the folders Brand, Strategy, Research, Building
and Output. brand.json is what REG checks every post against.
"""

import argparse
import copy
import json
import os
from pathlib import Path
import re
from string import Template

SKILL = Path(__file__).resolve().parents[1]
TEMPLATES = SKILL / 'references/templates'
INDUSTRIES_PATH = SKILL / 'references/industries/industries.json'
FEED_PATTERNS_PATH = SKILL / 'references/feed-patterns.json'
FEED_ROLES = {2: {'L', 'A'}, 3: {'L', 'D', 'A'}, 4: {'L', 'D', 'A', 'S'}}

BRAND_SUBFOLDERS = ('Brand', 'Strategy', 'Research', 'Building', 'Output')
NOTE_FILES = ('audience', 'brand-voice', 'offer-and-claims', 'rejected-and-preferences')
STALE_WATCH = ('Strategy/offer-and-claims.md', 'Strategy/rejected-and-preferences.md')
TOP_LEVEL_OK = {'brand.json', 'CLIENT.md', 'README.md', 'client.json', *BRAND_SUBFOLDERS}
IMAGE_SUFFIXES = {'.png', '.jpg', '.jpeg', '.webp', '.heic', '.gif'}

INDUSTRIES = ('saas', 'cafe', 'gym', 'other')
PRICES_POLICIES = ('owner_supplied_only', 'never', 'any')
REQUIRED = ('slug', 'name', 'industry', 'one_liner', 'audience', 'goal', 'cta')
LIST_FIELDS = ('markets', 'tone', 'fonts', 'house_styles', 'pillars', 'never_claim', 'banned_words',
               'allow_words', 'banned_amounts', 'aliases', 'art_bans', 'unconfirmed', 'preferences')
HEX = re.compile(r'#[0-9A-Fa-f]{6}')
DEFAULTS = {
    'markets': [], 'tone': [], 'fonts': [], 'logo_path': None,
    'palette': {'primary': None, 'accents': [], 'avoid_full_canvas': [], 'never_use': []},
    'default_canvas': {'width': 1080, 'height': 1350},
    'house_styles': [], 'pillars': [], 'never_claim': [], 'banned_words': [], 'allow_words': [],
    'prices_policy': 'owner_supplied_only', 'banned_amounts': [], 'name_on_art': True, 'aliases': [],
    'art_bans': [], 'facts': [], 'unconfirmed': [], 'preferences': [],
}


class BrandError(ValueError):
    """A brand profile is missing or invalid."""


def slugify(name: str) -> str:
    """'Copper Kettle Cafe' -> 'copper-kettle-cafe'; keeps Unicode letters."""
    return re.sub(r'[\W_]+', '-', name.strip().lower()).strip('-')


def brand_folder_name(slug: str) -> str:
    return slug.upper()


def find_brands_dir(explicit: Path | None = None) -> Path:
    if explicit is not None:
        return Path(explicit)
    env = os.environ.get('REG_BRANDS_DIR')
    if env:
        return Path(env)
    upper, lower = Path.cwd() / 'BRANDS', Path.cwd() / 'brands'
    names = {p.name for p in Path.cwd().iterdir()} if Path.cwd().is_dir() else set()
    if 'BRANDS' not in names and 'brands' in names:
        return lower
    return upper


def brand_dir(slug: str, brands_dir: Path) -> Path:
    """The brand's folder as named on disk: BRANDS/<SLUG>, or an older lowercase folder."""
    brands_dir = Path(brands_dir)
    wanted = brand_folder_name(slug)
    if brands_dir.is_dir():
        names = [p.name for p in brands_dir.iterdir() if p.is_dir()]
        for name in (wanted, slug):
            if name in names:
                return brands_dir / name
        for name in names:
            if name.lower() == slug.lower():
                return brands_dir / name
    return brands_dir / wanted


def _check_list(data: dict, key: str, where: str = '') -> None:
    value = data.get(key)
    if not isinstance(value, list) or any(not isinstance(v, str) for v in value):
        raise BrandError(f'{where}{key} must be a list of text values.')


def _check_hexes(values: list, key: str) -> None:
    for value in values:
        if not isinstance(value, str) or not HEX.fullmatch(value):
            raise BrandError(f'palette.{key} needs six-digit hex colours like #1A2B3C, not {value!r}.')


def validate_brand(data: dict, slug: str) -> dict:
    """Return a copy of a brand profile with defaults filled, or raise BrandError naming the field."""
    if not isinstance(data, dict):
        raise BrandError('brand.json must hold one JSON object.')
    brand = copy.deepcopy(DEFAULTS)
    palette = data.get('palette', {})
    if not isinstance(palette, dict):
        raise BrandError('palette must be an object.')
    brand.update({k: copy.deepcopy(v) for k, v in data.items() if k != 'palette'})
    brand['palette'].update(copy.deepcopy(palette))

    for key in REQUIRED:
        if not isinstance(brand.get(key), str) or not brand[key].strip():
            raise BrandError(f'{key} is required in brand.json (non-empty text).')
    if brand['slug'] != slug:
        raise BrandError(f'slug {brand["slug"]!r} does not match the brand folder for {slug!r}.')
    if slugify(brand['slug']) != brand['slug']:
        raise BrandError(f'slug must be lowercase with dashes, e.g. {slugify(brand["slug"])!r}.')
    if brand['industry'] not in INDUSTRIES:
        raise BrandError(f'industry must be one of {", ".join(INDUSTRIES)}.')
    if brand['prices_policy'] not in PRICES_POLICIES:
        raise BrandError(f'prices_policy must be one of {", ".join(PRICES_POLICIES)}.')
    if not isinstance(brand['name_on_art'], bool):
        raise BrandError('name_on_art must be true or false.')
    for key in LIST_FIELDS:
        _check_list(brand, key)
    pal = brand['palette']
    if pal['primary'] is not None:
        _check_hexes([pal['primary']], 'primary')
    for key in ('accents', 'avoid_full_canvas', 'never_use'):
        if not isinstance(pal.get(key), list):
            raise BrandError(f'palette.{key} must be a list of hex colours.')
        _check_hexes(pal[key], key)
    canvas = brand['default_canvas']
    if not isinstance(canvas, dict) or any(
            not isinstance(canvas.get(k), int) or isinstance(canvas.get(k), bool) or not 1 <= canvas[k] <= 8192
            for k in ('width', 'height')):
        raise BrandError('default_canvas needs integer width and height (1-8192).')
    if not isinstance(brand['facts'], list):
        raise BrandError('facts must be a list.')
    for n, fact in enumerate(brand['facts'], 1):
        if (not isinstance(fact, dict) or not isinstance(fact.get('text'), str) or not fact['text'].strip()
                or not isinstance(fact.get('confirmed'), bool)):
            raise BrandError(f'facts item {n} needs text and confirmed true/false.')
    if brand['logo_path'] is not None and not isinstance(brand['logo_path'], str):
        raise BrandError('logo_path must be text or null.')
    if brand.get('feed_theme') is not None:
        _check_feed_theme(brand['feed_theme'])
    return brand


def _check_feed_theme(theme) -> None:
    if not isinstance(theme, dict):
        raise BrandError('feed_theme must be an object.')
    colours = theme.get('colours')
    if colours not in FEED_ROLES or isinstance(colours, bool):
        raise BrandError('feed_theme.colours must be 2, 3 or 4 (never more than 4).')
    patterns = {p['id']: p for p in json.loads(FEED_PATTERNS_PATH.read_text(encoding='utf-8'))['patterns']}
    pattern = patterns.get(theme.get('pattern'))
    if pattern is None:
        raise BrandError(f'feed_theme.pattern must be one of: {", ".join(patterns)}.')
    if pattern['min_colours'] > colours:
        raise BrandError(f'feed_theme pattern {pattern["id"]} needs at least {pattern["min_colours"]} colours.')
    roles = theme.get('roles')
    if not isinstance(roles, dict) or set(roles) != FEED_ROLES[colours]:
        raise BrandError(f'feed_theme.roles for {colours} colours must be exactly {", ".join(sorted(FEED_ROLES[colours]))}.')
    for role, value in roles.items():
        if not isinstance(value, str) or not HEX.fullmatch(value):
            raise BrandError(f'feed_theme.roles.{role} needs a hex colour like #1A2B3C.')
    if len({v.upper() for v in roles.values()}) != len(roles):
        raise BrandError('feed_theme.roles must use a different colour for each role.')
    cap = theme.get('accent_max_per_3', 1)
    if not isinstance(cap, int) or isinstance(cap, bool) or not 0 <= cap <= 3:
        raise BrandError('feed_theme.accent_max_per_3 must be 0-3.')
    if theme.get('platform', 'instagram') != 'instagram':
        raise BrandError('feed_theme.platform must be instagram (the only platform in v1).')


def ensure_layout(brand_folder: Path) -> list[Path]:
    """Create any missing brand subfolders; returns those created."""
    created = []
    for sub in (*BRAND_SUBFOLDERS, 'Brand/style-library'):
        path = Path(brand_folder) / sub
        if not path.is_dir():
            path.mkdir(parents=True)
            created.append(path)
    return created


def load_brand(slug: str, brands_dir: Path) -> dict:
    folder = brand_dir(slug, brands_dir)
    path = folder / 'brand.json'
    if not path.is_file():
        raise BrandError(f'No brand profile at {path}. Run brand setup (references/brand-setup.md) first.')
    try:
        data = json.loads(path.read_text(encoding='utf-8-sig'))
    except json.JSONDecodeError as error:
        raise BrandError(f'{path} is not valid JSON (line {error.lineno}): fix brand.json or rerun brand setup.') from None
    brand = validate_brand(data, slug)
    ensure_layout(folder)
    brand['_dir'] = folder
    return brand


def confirmed_facts(brand: dict) -> list[str]:
    return [f['text'] for f in brand.get('facts', []) if f.get('confirmed') is True]


def stale_notes(brand: dict) -> list[str]:
    folder = brand['_dir']
    profile_time = (folder / 'brand.json').stat().st_mtime
    return [name for name in STALE_WATCH
            if (folder / name).is_file() and (folder / name).stat().st_mtime > profile_time]


def layout_report(brand_folder: Path) -> list[str]:
    """Stray top-level files and where each belongs. Reports only; never moves anything."""
    report = []
    for entry in sorted(Path(brand_folder).iterdir()):
        if entry.name in TOP_LEVEL_OK or entry.name.startswith('.'):
            continue
        if entry.suffix.lower() in IMAGE_SUFFIXES:
            home = 'Building/'
        elif entry.suffix.lower() == '.md':
            home = 'Strategy/ (brand notes) or Research/ (research and sources)'
        else:
            home = 'Building/ (post work) or Research/ (reference material)'
        report.append(f'{entry.name} is outside the brand folders; move it to {home}')
    return report


def missing_report(brand: dict) -> list[str]:
    report = []
    if not brand['palette'].get('primary'):
        report.append('palette.primary is empty')
    for key in ('tone', 'house_styles'):
        if not brand.get(key):
            report.append(f'{key} is empty')
    report += [f'{name} still needs confirming' for name in brand.get('unconfirmed', [])]
    report += [f'Fact not confirmed yet: {f["text"]}' for f in brand.get('facts', []) if not f.get('confirmed')]
    return report


def _bullets(items) -> str:
    items = [str(i) for i in items if str(i).strip()]
    return '\n'.join(f'- {i}' for i in items) if items else '- (none yet)'


def _template_values(brand: dict) -> dict:
    pal = brand['palette']
    colours = [c for c in [pal.get('primary'), *pal.get('accents', [])] if c]
    pending = [f['text'] for f in brand['facts'] if not f['confirmed']] + list(brand['unconfirmed'])
    prefs = [p if isinstance(p, str) else json.dumps(p, ensure_ascii=False) for p in brand['preferences']]
    return {
        'name': brand['name'], 'one_liner': brand['one_liner'], 'industry': brand['industry'],
        'audience': brand['audience'], 'markets': ', '.join(brand['markets']) or 'not set',
        'goal': brand['goal'], 'cta': brand['cta'], 'tone': ', '.join(brand['tone']) or 'not set',
        'palette': ', '.join(colours) or 'not decided',
        'confirmed_facts': _bullets(confirmed_facts(brand)), 'still_to_confirm': _bullets(pending),
        'never_claim': _bullets(brand['never_claim']), 'banned_words': ', '.join(brand['banned_words']) or 'none',
        'prices_policy': brand['prices_policy'], 'banned_amounts': ', '.join(brand['banned_amounts']) or 'none',
        'preferences': _bullets(prefs),
    }


def _render(template_name: str, values: dict) -> str:
    text = (TEMPLATES / f'{template_name}.md').read_text(encoding='utf-8')
    return Template(text).safe_substitute(values)


def load_industries() -> dict:
    return json.loads(INDUSTRIES_PATH.read_text(encoding='utf-8'))


def apply_starter_rules(data: dict, industries: dict) -> dict:
    """Add the industry's starter rules to setup answers, once per brand.

    Lists are unioned; prices_policy and name_on_art are filled only when the
    answers left them unset. A brand that already has starter_rules_applied
    is returned unchanged, so rules the owner removed never come back.
    """
    guide = industries.get('industries', {}).get(data.get('industry'))
    if not guide or data.get('starter_rules_applied'):
        return data
    merged = copy.deepcopy(data)
    rules = guide['starter_rules']
    for key in ('never_claim', 'banned_words', 'art_bans'):
        current = list(merged.get(key) or [])
        merged[key] = current + [r for r in rules.get(key, []) if r.lower() not in {c.lower() for c in current}]
    for key in ('prices_policy', 'name_on_art'):
        if merged.get(key) is None and key in rules:
            merged[key] = rules[key]
    merged['starter_rules_applied'] = data['industry']
    return merged


def style_options(brand: dict, catalogue_ids: list[str], industries: dict) -> list[str]:
    """Style ids to offer, in order: brand house styles, industry shortlist, the rest."""
    known = set(catalogue_ids)
    guide = industries.get('industries', {}).get(brand.get('industry'), {})
    ordered = []
    for style_id in [*brand.get('house_styles', []), *guide.get('style_shortlist', []), *catalogue_ids]:
        if style_id in known and style_id not in ordered:
            ordered.append(style_id)
    return ordered


def save_brand(data: dict, brands_dir: Path) -> list[Path]:
    """Apply starter rules, validate and save a brand; writes notes from templates only where missing."""
    slug = data.get('slug') or slugify(data.get('name', ''))
    data = apply_starter_rules(dict(data, slug=slug), load_industries())
    brand = validate_brand(data, slug)
    folder = Path(brands_dir) / brand_folder_name(slug)
    folder.mkdir(parents=True, exist_ok=True)
    ensure_layout(folder)
    written = []
    clean = {k: v for k, v in brand.items() if not k.startswith('_')}
    (folder / 'brand.json').write_text(json.dumps(clean, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    written.append(folder / 'brand.json')
    values = _template_values(brand)
    targets = [('CLIENT', folder / 'CLIENT.md')] + [(n, folder / 'Strategy' / f'{n}.md') for n in NOTE_FILES]
    for template_name, path in targets:
        if not path.exists():
            path.write_text(_render(template_name, values), encoding='utf-8')
            written.append(path)
    return written


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('show', 'save', 'check', 'styles'))
    parser.add_argument('target', help='brand id (show, check, styles) or answers JSON file (save)')
    parser.add_argument('--brands-dir', type=Path)
    args = parser.parse_args()
    brands_dir = find_brands_dir(args.brands_dir)
    try:
        if args.command == 'save':
            raw = json.loads(Path(args.target).read_text(encoding='utf-8-sig'))
            for path in save_brand(raw, brands_dir):
                print(f'Wrote {path}')
            return
        brand = load_brand(args.target, brands_dir)
    except (BrandError, json.JSONDecodeError, OSError) as error:
        parser.exit(2, f'{error}\n')
    if args.command == 'styles':
        catalogue = json.loads((SKILL / 'references/styles.json').read_text(encoding='utf-8'))['styles']
        ids = [s['id'] for s in catalogue]
        own = brand['_dir'] / 'Brand/styles.json'
        if own.is_file():
            ids += [s['id'] for s in json.loads(own.read_text(encoding='utf-8-sig')).get('styles', [])]
        print('\n'.join(style_options(brand, ids, load_industries())))
        return
    if args.command == 'show':
        print(json.dumps({k: v for k, v in brand.items() if not k.startswith('_')}, ensure_ascii=False, indent=2))
        return
    report = layout_report(brand['_dir']) + missing_report(brand)
    print('\n'.join(report) if report else 'Folder is organised and profile complete.')


if __name__ == '__main__':
    main()
