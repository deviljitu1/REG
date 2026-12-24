"""REG code route: render a brief's slides with code (the Claude library).

Used when the agent has no built-in ImageGen (Claude), or when the owner picks the code route
while having both. Reads the same brief.json as prepare_plan.py (with brief.brand), runs the
brand's copy, claim, colour, canvas and feed checks, and renders exact text with a coded style
from code-styles/registry.json through the bundled Remotion renderer (<skill>/renderer).

Slides are saved next to the brief as slide-01-v1.png, slide-01-v2.png ... (the names
post_folders.py approve expects), with sheet-vN.png and a code-route plan.json.

Pictures: a slide uses <brief folder>/cutouts/slide-NN.png when that transparent PNG exists
(made by an agent with ImageGen). --request-cutouts writes cutouts-request.md listing them.

  python <skill>/scripts/render_code_slides.py BRANDS/<SLUG>/Building/<post>/brief.json
  python <skill>/scripts/render_code_slides.py BRANDS/<SLUG>/Building/<post>/brief.json --request-cutouts
"""

import argparse
import base64
import colorsys
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brand import BrandError, find_brands_dir, load_brand, read_json, utf8_output  # noqa: E402
from copy_lint import lint_caption, lint_slide, normalize_amount  # noqa: E402
from post_folders import fit_photo  # noqa: E402
from prepare_plan import VALID_SLIDE_ROLES, _feed_check, _is_clean_photo, _photo_file, _resolve_canvas, validate_slide_count  # noqa: E402

SKILL = Path(__file__).resolve().parents[1]
RENDERER = SKILL / 'renderer'
CODE_STYLES = SKILL / 'code-styles'
REGISTRY = CODE_STYLES / 'registry.json'
SLIDE_FILE = re.compile(r'^slide-\d{2}-v(\d+)\.png$', re.IGNORECASE)
HEX = re.compile(r'#[0-9a-fA-F]{6}')


def _lum(hex_colour: str) -> float:
    n = int(hex_colour[1:], 16)
    ch = [((n >> s) & 255) / 255 for s in (16, 8, 0)]
    ch = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in ch]
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]


def ink_for(bg: str) -> str:
    """Same rule as inkFor() in code-styles/types.ts."""
    return '#111111' if _lum(bg) > 0.18 else '#FFF8EC'


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _saturation(hex_colour: str) -> float:
    r, g, b = (int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return colorsys.rgb_to_hsv(r, g, b)[1]


def accent_for(brand: dict, background: str) -> str:
    """The brand colour for small marks (dashes, underlines): its boldest colour that shows on this background."""
    palette = brand.get('palette', {})
    banned = {c.upper() for c in palette.get('never_use', [])}
    colours = [c for c in [*palette.get('accents', []), palette.get('primary')]
               if isinstance(c, str) and HEX.fullmatch(c) and c.upper() not in banned]
    for colour in sorted(colours, key=_saturation, reverse=True):
        if contrast(colour, background) >= 1.5:
            return colour
    return ink_for(background)


def load_registry() -> dict:
    return {s['id']: s for s in read_json(REGISTRY)['styles']}


def template_ids() -> set[str]:
    """Style ids listed in TEMPLATES in RegSlide.tsx (what the renderer can actually draw)."""
    source = (CODE_STYLES / 'RegSlide.tsx').read_text(encoding='utf-8')
    block = re.search(r'TEMPLATES[^{]*\{(.*?)\};', source, re.S)
    return set(re.findall(r'"([a-z0-9-]+)"\s*:', block.group(1))) if block else set()


def check_brief(brief: dict, registry: dict, brand: dict, post_dir: Path | None = None) -> dict:
    """Validate a code-route brief for its brand; returns style, slides, dims, accent and feed role.

    post_dir is the post's Building/ folder, so a post in a content calendar gets the calendar's feed role.
    """
    if not isinstance(brief, dict):
        raise ValueError('Brief must be an object.')
    if str(brief.get('brand', '')).lower() != brand['slug']:
        raise ValueError(f'brief.brand is {brief.get("brand")!r} but this render is for brand {brand["slug"]!r}.')
    style_id = brief.get('style_id')
    if style_id not in registry:
        raise ValueError(f'style_id "{style_id}" is not in the code library (Claude). Code styles: {sorted(registry)}. '
                         'Other saved styles need built-in ImageGen (prepare_plan.py).')
    style = registry[style_id]
    if style.get('status') != 'ready' or style_id not in template_ids() or not (CODE_STYLES / style['template']).is_file():
        raise ValueError(f'{style_id}: its code template is not ready.')
    amounts = brief.get('owner_supplied_amounts', [])
    if not isinstance(amounts, list) or any(not isinstance(a, str) or not normalize_amount(a) for a in amounts):
        raise ValueError('owner_supplied_amounts must be a list of amounts with a currency, e.g. ₹180 or $12.')
    _, dims = _resolve_canvas(brief, brand)
    slides = brief.get('slides')
    validate_slide_count(slides, brief.get('more_slides_requested', False))
    caption_errors = lint_caption(brief.get('caption', '') or '', brand, amounts)
    if caption_errors:
        raise ValueError('Caption: ' + ' '.join(caption_errors))
    out = []
    for n, raw in enumerate(slides, 1):
        if not isinstance(raw, dict):
            raise ValueError(f'Slide {n} must be an object.')
        role = raw.get('role') or ('cover' if n == 1 else 'close' if n == len(slides) else 'content')
        if role not in VALID_SLIDE_ROLES:
            raise ValueError(f'Slide {n}: unknown role {role}.')
        photo = _photo_file(brand, raw, n) if _is_clean_photo(brief, raw) else None
        if role not in style['roles'] and not photo:
            raise ValueError(f'Slide {n}: {style_id} has no layout for role "{role}" (has {style["roles"]}).')
        headline, body = str(raw.get('headline', '') or ''), str(raw.get('body', '') or '')
        bg = raw.get('background') or style['default_background']
        if not isinstance(bg, str) or not HEX.fullmatch(bg):
            raise ValueError(f'Slide {n}: background must be a six-digit hex like #FAF6EF.')
        if contrast(bg, ink_for(bg)) < 4.5:
            raise ValueError(f'Slide {n}: background {bg} is too mid-tone for readable text; use a lighter or darker colour '
                             f'(suggested: {style["suggested_backgrounds"]}).')
        errors = lint_slide(headline, body, bg, brand, amounts)
        if errors:
            raise ValueError(f'Slide {n}: ' + ' '.join(errors))
        if len(headline.split()) > style['max_headline_words']:
            raise ValueError(f'Slide {n}: headline has {len(headline.split())} words; {style_id} allows {style["max_headline_words"]}.')
        if len(body.split()) > style['max_body_words']:
            raise ValueError(f'Slide {n}: body has {len(body.split())} words; {style_id} allows {style["max_body_words"]}.')
        out.append({'role': role, 'headline': headline, 'body': body, 'background': bg,
                    'accent': accent_for(brand, bg), 'image_description': str(raw.get('image_description', '') or ''),
                    **({'photo': str(photo)} if photo else {})})
    feed_role, feed_hex, _ = _feed_check(brief, brand, out[0]['background'], post_dir)
    return {'style': style, 'slides': out, 'dims': dims, 'accent': out[0]['accent'],
            'feed_role': feed_role, 'feed_hex': feed_hex}


def next_version(folder: Path) -> int:
    """One more than the highest slide-NN-vN.png version in the folder."""
    versions = [int(m.group(1)) for p in folder.glob('slide-*.png') if (m := SLIDE_FILE.match(p.name))]
    return max(versions, default=0) + 1


def write_code_plan(folder: Path, checked: dict, brief: dict) -> Path:
    """plan.json for a code-route post (approve reads feed_role, feed_hex and style_id from it)."""
    path = folder / 'plan.json'
    if path.is_file():
        try:
            route = json.loads(path.read_text(encoding='utf-8-sig')).get('route')
        except (json.JSONDecodeError, UnicodeDecodeError, AttributeError):
            route = None
        if route != 'code':
            raise ValueError(f'{path} is an ImageGen plan (prepare_plan.py). Use one route per post folder, '
                             'or start a new post for the code route.')
    plan = {'route': 'code', 'brand': brief['brand'], 'style_id': brief['style_id'],
            'feed_role': checked['feed_role'], 'feed_hex': checked['feed_hex'],
            'dims': list(checked['dims']), 'slides': checked['slides']}
    path.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return path


def write_cutout_request(brief_path: Path, slides: list[dict], style: dict) -> Path:
    piece = brief_path.parent
    lines = [f'# Cutout request: {piece.name}', '',
             'For an agent with built-in ImageGen (Codex). Make one transparent PNG per row, isolated object only:',
             'no text, no logos, no hands or faces, soft natural shadow, colours that suit '
             f'{style["name"]} and the brand palette. Square, at least 800 x 800. Save to the path in the row, '
             'then tell Claude to re-render.', '',
             '| File | Object |', '|---|---|']
    for n, s in enumerate(slides, 1):
        if s['image_description'].strip():
            lines.append(f'| cutouts/slide-{n:02}.png | {s["image_description"].strip()} |')
    path = piece / 'cutouts-request.md'
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return path


def require_renderer(renderer: Path = RENDERER) -> None:
    if not (renderer / 'node_modules').is_dir():
        raise RuntimeError(f'The code renderer is not installed. Run once (Node 20+): cd "{renderer}" && npm install')


def render(brief_path: Path, brands_dir: Path | None = None) -> list[Path]:
    """Check the brief for its brand and render slide-NN-vN.png next to it."""
    brief = read_json(brief_path)
    if not isinstance(brief, dict) or not brief.get('brand'):
        raise ValueError('Name the brand (brief.brand). Run brand setup first if it has no profile.')
    brand = load_brand(str(brief['brand']), find_brands_dir(brands_dir))
    folder = brief_path.resolve().parent
    checked = check_brief(brief, load_registry(), brand, folder)
    require_renderer()
    version = next_version(folder)
    width, height = checked['dims']
    cut_dir = folder / 'cutouts'
    takes_pictures = not checked['style']['pictures'].startswith('none')
    job, outs = [], []
    for n, s in enumerate(checked['slides'], 1):
        target = folder / f'slide-{n:02}-v{version}.png'
        outs.append(target)
        if s.get('photo'):
            fit_photo(Path(s['photo']), (width, height), target)
            continue
        props = {'styleId': brief['style_id'], 'width': width, 'height': height, 'index': n,
                 'total': len(checked['slides']), 'accent': s['accent'],
                 'slide': {k: s[k] for k in ('role', 'headline', 'body', 'background')}}
        cut = cut_dir / f'slide-{n:02}.png'
        if cut.is_file() and takes_pictures:
            props['cutout'] = 'data:image/png;base64,' + base64.b64encode(cut.read_bytes()).decode()
        job.append({'props': props, 'out': str(target)})
    with tempfile.TemporaryDirectory() as tmp:
        job_file = Path(tmp) / 'job.json'
        job_file.write_text(json.dumps({'slides': job}), encoding='utf-8')
        node = shutil.which('node') or 'node'
        subprocess.run([node, str(RENDERER / 'render-stills.mjs'), str(job_file)], cwd=RENDERER, check=True)
    write_code_plan(folder, checked, brief)
    contact_sheet(outs, folder / f'sheet-v{version}.png')
    return outs


def contact_sheet(paths: list[Path], out: Path) -> Path:
    from PIL import Image
    thumbs = [Image.open(p).convert('RGB') for p in paths]
    tw = 432
    th = round(thumbs[0].height * tw / thumbs[0].width)
    gap = 24
    sheet = Image.new('RGB', (gap + len(thumbs) * (tw + gap), th + 2 * gap), '#DDDDDD')
    for i, im in enumerate(thumbs):
        sheet.paste(im.resize((tw, th), Image.LANCZOS), (gap + i * (tw + gap), gap))
    sheet.save(out)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('brief', type=Path)
    parser.add_argument('--request-cutouts', action='store_true', help='Write cutouts-request.md for an ImageGen agent')
    parser.add_argument('--brands-dir', type=Path, help='The BRANDS folder (default: REG_BRANDS_DIR, else the nearest BRANDS/)')
    args = parser.parse_args()
    utf8_output()
    try:
        if args.request_cutouts:
            brief = read_json(args.brief)
            brand = load_brand(str(brief.get('brand', '')), find_brands_dir(args.brands_dir))
            checked = check_brief(brief, load_registry(), brand, args.brief.resolve().parent)
            print(f'Wrote {write_cutout_request(args.brief, checked["slides"], checked["style"])}. Nothing rendered, nothing sent.')
            return
        outs = render(args.brief, args.brands_dir)
    except (ValueError, KeyError, TypeError, BrandError, RuntimeError) as error:
        parser.error(str(error))
    except subprocess.CalledProcessError as error:
        parser.error(f'The renderer failed (exit {error.returncode}); its output is above.')
    print(f'Rendered {len(outs)} slides ({outs[0].name} ...) with code style. Nothing posted or sent.')


if __name__ == '__main__':
    main()
