"""Prepare built-in ImageGen prompts from a REG artwork brief.

Every brief names a brand (brief.brand); its BRANDS/<SLUG>/brand.json supplies
the copy rules, palette, art rules and default canvas. Supports saved styles
(shared references/styles.json or the brand's Brand/styles.json), registered
style specs, and explicitly requested original designs. No artwork or network calls.
"""

import argparse
import json
from pathlib import Path
import re

from brand import BrandError, find_brands_dir, load_brand, read_json, stale_notes, utf8_output
from calendar_slots import slot_for_post
from copy_lint import lint_caption, lint_slide, normalize_amount
from feed_preview import load_patterns
from feed_theme import COLOUR_ROLES, next_role, read_log

SKILL = Path(__file__).resolve().parents[1]
REPO = SKILL.parents[1]
VALID_IMAGE_POLICIES = {'required', 'conditional', 'optional', 'none'}
VALID_TASTE_MODES = {'reg-default', 'clean-room-external'}
VALID_SLIDE_ROLES = {'cover', 'second-cover', 'content', 'proof', 'utility', 'close'}


def _contains_todo(value) -> bool:
    if isinstance(value, str):
        return 'TODO:' in value
    if isinstance(value, list):
        return any(_contains_todo(item) for item in value)
    if isinstance(value, dict):
        return any(_contains_todo(v) for v in value.values())
    return False


def _resolve_reference_path(raw_path: str, base_dir: Path | None = None) -> Path:
    candidate = Path(raw_path)
    if candidate.is_absolute():
        return candidate
    if base_dir is not None:
        from_base = base_dir / candidate
        if from_base.is_file():
            return from_base
    # A copied skill must not depend on its old repository location or cwd.
    normalized = candidate.as_posix()
    if normalized.startswith('skills/reg/'):
        return SKILL / normalized.removeprefix('skills/reg/')
    from_skill = SKILL / candidate
    if from_skill.is_file():
        return from_skill
    return REPO / candidate


def _validate_style_spec(spec: dict, base_dir: Path | None = None) -> tuple[dict, Path]:
    if not isinstance(spec, dict):
        raise ValueError('style_spec must be an object.')
    for key in ('id', 'name', 'image_policy', 'composition', 'prompt_dna', 'do_not_copy'):
        val = spec.get(key)
        if not isinstance(val, str) or not val.strip():
            raise ValueError(f'style_spec requires non-empty string "{key}".')
    if spec['image_policy'] not in VALID_IMAGE_POLICIES:
        raise ValueError(f'style_spec image_policy must be one of {sorted(VALID_IMAGE_POLICIES)}.')
    source = spec.get('source')
    if not isinstance(source, dict) or not isinstance(source.get('reference_file'), str) or not source['reference_file'].strip():
        raise ValueError('style_spec requires source.reference_file.')
    typography = spec.get('typography')
    if not isinstance(typography, dict) or not isinstance(typography.get('headline_anatomy'), str) or not typography['headline_anatomy'].strip():
        raise ValueError('style_spec requires typography.headline_anatomy.')
    palette = spec.get('palette')
    if not isinstance(palette, dict) or not isinstance(palette.get('examples'), list) or len(palette['examples']) < 2:
        raise ValueError('style_spec requires palette.examples with at least two hex colors.')
    if _contains_todo(spec):
        raise ValueError('Complete all TODO placeholders in style_spec from visual inspection before preparing prompts.')
    scope = spec.get('reference_scope', 'single-image')
    if scope not in {'single-image', 'style-board', 'carousel-sequence'}:
        raise ValueError('Unknown style reference_scope.')
    for key in ('reference_panels',):
        mapping = spec.get(key, {})
        if not isinstance(mapping, dict) or any(not isinstance(v, str) or not v.strip() for v in mapping.values()):
            raise ValueError(f'{key} must map roles to non-empty panel descriptions.')
    if 'carousel_system' in spec:
        system = spec['carousel_system']
        if not isinstance(system, dict) or not isinstance(system.get('invariants'), str) or not system['invariants'].strip():
            raise ValueError('carousel_system needs non-empty invariants.')
        roles = system.get('roles')
        if not isinstance(roles, dict) or any(k not in VALID_SLIDE_ROLES or not isinstance(v, str) or not v.strip() for k, v in roles.items()):
            raise ValueError('carousel_system roles must map valid slide roles to non-empty treatments.')
    if 'output_palette' in spec:
        colors = spec['output_palette']
        if not isinstance(colors, list) or len(colors) < 2 or any(not isinstance(c, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', c) for c in colors):
            raise ValueError('output_palette needs at least two six-digit hex colors.')
    if 'adaptation_notes' in spec and not isinstance(spec['adaptation_notes'], str):
        raise ValueError('adaptation_notes must be a string.')
    ref_path = _resolve_reference_path(source['reference_file'], base_dir=base_dir)
    if not ref_path.is_file():
        raise ValueError(f'Reference image missing at {source["reference_file"]}.')
    return spec, ref_path


def load_catalogue(brand: dict | None) -> list[dict]:
    """Shared saved styles plus the brand's own Brand/styles.json, if it has one."""
    styles = json.loads((SKILL / 'references/styles.json').read_text(encoding='utf-8'))['styles']
    if not brand:
        return styles
    path = brand['_dir'] / 'Brand/styles.json'
    if not path.is_file():
        return styles
    shared_ids = {s['id'] for s in styles}
    merged = list(styles)
    data = read_json(path)
    entries = data.get('styles', []) if isinstance(data, dict) else None
    if not isinstance(entries, list):
        raise ValueError(f'{path} must hold {{"styles": [...]}}.')
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get('id'), str) or not isinstance(entry.get('reference_file'), str):
            raise ValueError(f'Every style in {path} needs an id and a reference_file.')
        if entry['id'] in shared_ids:
            raise ValueError(f'Brand style id "{entry["id"]}" clashes with a shared REG style; rename it in Brand/styles.json.')
        entry = dict(entry, catalogue='brand')
        entry['reference_file'] = str((brand['_dir'] / entry['reference_file']).resolve())
        merged.append(entry)
    return merged


def _resolve_style(brief: dict, base_dir: Path | None = None, brand: dict | None = None) -> tuple[dict, Path | None, str]:
    selectors = [k for k in ('style_id', 'style_spec', 'style_spec_path', 'original_design') if brief.get(k) is not None]
    if len(selectors) != 1:
        raise ValueError('Specify exactly one of style_id, style_spec, style_spec_path, or original_design.')
    original_requested = brief.get('original_design_requested', False)
    if not isinstance(original_requested, bool):
        raise ValueError('original_design_requested must be a boolean.')
    if original_requested != ('original_design' in selectors):
        raise ValueError('An original design requires an explicit user choice recorded as original_design_requested: true and an original_design object.')
    if 'original_design' in selectors:
        if brief.get('taste_mode', 'reg-default') != 'reg-default':
            raise ValueError('Original designs require taste_mode: reg-default.')
        design = brief['original_design']
        if not isinstance(design, dict):
            raise ValueError('original_design must be an object.')
        for key in ('name', 'composition', 'prompt_dna', 'do_not_copy'):
            if not isinstance(design.get(key), str) or not design[key].strip():
                raise ValueError(f'original_design requires non-empty string "{key}".')
        if design.get('image_policy') not in VALID_IMAGE_POLICIES or _contains_todo(design):
            raise ValueError('original_design needs a valid image_policy and completed design direction.')
        if any(key in design for key in ('source', 'reference_file', 'reference_scope', 'style_spec_file')):
            raise ValueError('An original design must not claim a saved or inspected reference.')
        return {key: design[key] for key in ('name', 'composition', 'prompt_dna', 'do_not_copy', 'image_policy')} | {'id': 'original-design'}, None, 'original'

    if 'style_id' in selectors:
        styles = load_catalogue(brand)
        style = next((s for s in styles if s['id'] == brief.get('style_id')), None)
        if not style:
            raise ValueError('Select one known REG style_id.')
        ref_path = _resolve_reference_path(style['reference_file'])
        _require_owner_reference(ref_path, brand)
        if not ref_path.is_file():
            raise ValueError('Selected REG reference missing at ' + style['reference_file'] + '. Check bundled/legacy files, then offer saved REG, explicit original design, or an owner reference; do not demand a re-upload by default.')
        return style, ref_path, 'reg-house'

    if 'style_spec_path' in selectors:
        raw_spec_path = brief['style_spec_path']
        if not isinstance(raw_spec_path, str) or not raw_spec_path.strip():
            raise ValueError('style_spec_path must be a non-empty string.')
        spec_path = _resolve_reference_path(raw_spec_path, base_dir=base_dir)
        if not spec_path.is_file():
            raise ValueError(f'style_spec_path not found: {raw_spec_path}')
        spec = json.loads(spec_path.read_text(encoding='utf-8-sig'))
        validated, ref_path = _validate_style_spec(spec, base_dir=spec_path.parent)
        return _registered_spec_style(validated, ref_path, brand)

    validated, ref_path = _validate_style_spec(brief['style_spec'], base_dir=base_dir)
    return _registered_spec_style(validated, ref_path, brand)


def _registered_spec_style(spec: dict, reference: Path, brand: dict | None = None) -> tuple[dict, Path, str]:
    """Specs may select a registered style, never bypass its canonical recipe/reference."""
    saved = next((s for s in load_catalogue(brand) if s['id'] == spec['id']), None)
    if saved is None:
        raise ValueError('Designs must use catalogued styles only (shared REG or this brand\'s Brand/styles.json). Catalogue this reference first, then select its style_id.')
    canonical_reference = _resolve_reference_path(saved['reference_file'])
    _require_owner_reference(canonical_reference, brand)
    if canonical_reference.resolve() != reference.resolve():
        raise ValueError('The style spec reference does not match its registered REG reference image.')
    return saved, canonical_reference, 'reverse-engineered'


def _require_owner_reference(reference: Path, brand: dict | None = None) -> None:
    allowed = [(SKILL / 'assets/design-references').resolve(),
               (REPO / 'private-references/designs').resolve()]
    if brand:
        allowed.append((brand['_dir'] / 'Brand/style-library').resolve())
    if not any(reference.resolve().is_relative_to(folder) for folder in allowed):
        raise ValueError('Saved references must be owner-supplied images under the bundled assets/design-references/, the brand\'s Brand/style-library/ or legacy private-references/designs/ folder. Original designs require the explicit original-design route.')


def _guardrail_lines(brand: dict, taste_mode: str, style_origin: str, is_product_post: bool) -> list[str]:
    if style_origin == 'original':
        style_line = 'Owner explicitly chose an original design for this creative. Develop the recorded design direction; do not claim a saved-template match.'
    elif style_origin == 'reverse-engineered':
        style_line = 'REG catalogue design only: use the attached registered reference and its canonical visual grammar; do not invent a new unrelated direction.'
    else:
        style_line = (
            'REG catalogue design (brand-adapted): use the attached registered style medium, letterform feel, and palette restraint as a creative anchor — '
            'with freedom to adapt composition, camera angle, framing, focal scale, and asymmetry freshly to fit this brand and topic.'
        )
    lines = [
        style_line,
        'Clean-room rule: reference images, when present, supply visual grammar only. Omit source headlines, brand marks, copied credits/handles, page UI, option/page numbers, Example labels and watermarks. No invented metrics/testimonials.',
        'No legal or tax disclaimers, source or reference names, citations, attribution footers, source URLs or credits on ANY artwork. Put required disclaimers in captions and keep provenance in captions or research notes.',
    ]
    palette = brand['palette']
    colours = [c for c in [palette.get('primary'), *palette.get('accents', [])] if c]
    if colours:
        lines.append('Brand colours: ' + ', '.join(colours) + '. Use them as restrained accents or tints that suit the selected style; other coordinated colours may lead. Keep a recognisable, consistent brand tone without flooding the artwork.')
    else:
        lines.append('No brand palette is set: follow the selected style\'s own palette.')
    if palette.get('avoid_full_canvas'):
        lines.append('Never use ' + ', '.join(palette['avoid_full_canvas']) + ' as a full-canvas background field or heavy colour cast.')
    if palette.get('never_use'):
        lines.append('Never use ' + ', '.join(palette['never_use']) + ' anywhere.')
    if brand['name_on_art']:
        lines.append('The brand name may appear only where the approved copy includes it; never draw or invent a logo.')
    else:
        lines.append('Do not show the brand name, wordmark or logo anywhere on the artwork.')
    if brand['art_bans']:
        lines.append('Never show: ' + ', '.join(brand['art_bans']) + '.')
    if brand['tone']:
        lines.append('Brand tone: ' + ', '.join(brand['tone']) + '.')
    if is_product_post:
        lines.append('Product post: show product UI as sample data; disclose sample data in the caption.')
    if taste_mode != 'reg-default':
        lines.append(
            'External style-match mode: follow the reverse-engineered medium and visual grammar, adapting its palette to the brand rules and keeping output original and clean-room.'
        )
    if style_origin == 'reverse-engineered':
        lines.append(
            'Apply the attached reference image and its reverse-engineered spec traits directly rather than substituting generic defaults.'
        )
    elif style_origin != 'original':
        lines.append(
            'Use the attached reference to set medium and letterform character while flexing composition freely per brand.'
        )
    lines.append('Generate the actual artwork with built-in ImageGen; preserve prior versions when revising.')
    return lines


def _build_slide_prompt(
    brand: dict,
    style: dict,
    style_origin: str,
    taste_mode: str,
    is_product_post: bool,
    dims: list[int],
    slide: dict,
    series_notes: str,
) -> str:
    headline = slide['headline']
    body = slide.get('body', '')
    background = slide['background']
    photo = slide.get('image_description', '')
    text = {'headline': headline, 'body': body}

    default_type_note = (
        'Use the recorded original design direction with deliberate headline hierarchy and readable supporting copy.'
        if style_origin == 'original' else
        'Follow the chosen reference letterform treatment; plain readable supporting copy.'
    )
    if 'typography' in style:
        typo = style['typography']
        default_type_note = (
            f"Headline anatomy: {typo['headline_anatomy']}. "
            f"Supporting copy: {typo.get('supporting_copy', 'Plain readable secondary text.')}"
        )

    ratio = dims[0] / dims[1]
    brand_canvas = brand['default_canvas']
    if abs(ratio - DEFAULT_ASPECT_RATIO) <= ASPECT_TOLERANCE:
        ratio_label = '4:5 portrait (REG default)'
    elif abs(ratio - brand_canvas['width'] / brand_canvas['height']) <= ASPECT_TOLERANCE:
        ratio_label = "brand's default size"
    else:
        ratio_label = 'explicitly requested custom size'

    lines = [
        ('Create one original final postable social image for this brand from the owner-authorized design direction.'
         if style_origin == 'original' else
         'Create one original final postable social image using the attached reference image for VISUAL TREATMENT only.'),
        f'Requested canvas: {dims[0]}x{dims[1]} ({ratio_label}); preserve this aspect ratio. Actual native output dimensions must be verified separately.',
        f"Style ({style_origin}): {style['name']}. {style['prompt_dna']}",
        f"Composition: {style['composition']}",
        f"Do not copy: {style['do_not_copy']}",
        'Exact approved visible copy (JSON values, not the field labels): ' + json.dumps(text, ensure_ascii=False),
        f'Background: {background}. Ensure strong text contrast.',
        'Visual: ' + (photo if photo.strip() else 'Type-only. Do not add a photograph or decorative stock image.'),
        'Typography notes: ' + slide.get('typography_notes', default_type_note),
        'Layout notes: ' + slide.get('layout_notes', 'Keep all approved text visible with deliberate space.'),
        'Series notes: ' + series_notes,
        *_guardrail_lines(brand, taste_mode, style_origin, is_product_post),
    ]
    if style.get('adaptation_notes'):
        lines.append('Owner-rule adaptations: ' + style['adaptation_notes'])
    if style.get('output_palette'):
        lines.append('Permitted output palette (source measurements are evidence only): ' + ', '.join(style['output_palette']))
    panel = slide.get('reference_panel')
    if panel:
        lines.append('Reference panel: ' + panel + '. Borrow only this panel treatment; output ONE full-canvas slide, never a contact sheet, mockup board, or multi-post grid.')
    if slide.get('role'):
        role = slide['role']
        system = style.get('carousel_system', {})
        treatment = system.get('roles', {}).get(role, '')
        lines.append(f'Carousel slide role: {role}. {treatment}')
        if system.get('invariants'):
            lines.append('Carousel design constants: ' + system['invariants'])
    return '\n'.join(lines)


DEFAULT_CANVAS = {'width': 1080, 'height': 1350}
DEFAULT_ASPECT_RATIO = 4 / 5
ASPECT_TOLERANCE = 0.01


def validate_slide_count(slides: list, more_slides_requested: bool = False) -> None:
    """Shared count gate for content-only drafts and artwork briefs."""
    if not isinstance(more_slides_requested, bool):
        raise ValueError('more_slides_requested must be a boolean.')
    if not isinstance(slides, list) or not 1 <= len(slides) <= 20:
        raise ValueError('Provide 1–20 slide objects; default carousels contain 4–5 slides.')
    if len(slides) > 5 and not more_slides_requested:
        raise ValueError('More than five slides requires an explicit user request. Set more_slides_requested: true only for that request, including content-only drafts.')


def _resolve_canvas(brief: dict, brand: dict | None = None) -> tuple[dict, list[int]]:
    default = dict(brand['default_canvas']) if brand else dict(DEFAULT_CANVAS)
    raw_canvas = brief.get('canvas')
    if raw_canvas is None:
        canvas = dict(default)
    elif isinstance(raw_canvas, dict):
        canvas = dict(raw_canvas)
    else:
        raise ValueError('Canvas must be an object with integer width and height.')

    width = canvas.get('width')
    height = canvas.get('height')
    if (
        not isinstance(width, int)
        or isinstance(width, bool)
        or not isinstance(height, int)
        or isinstance(height, bool)
        or not (1 <= width <= 8192 and 1 <= height <= 8192)
    ):
        raise ValueError('Canvas needs positive integer width/height, at most 8192.')
    dims = [width, height]

    custom_requested = brief.get('custom_size_requested', False)
    if not isinstance(custom_requested, bool):
        raise ValueError('custom_size_requested must be a boolean.')

    ratio = dims[0] / dims[1]
    default_ratio = default['width'] / default['height']
    if abs(ratio - default_ratio) > ASPECT_TOLERANCE and not custom_requested:
        raise ValueError(
            f'Designs must stay at the brand default ratio ({default["width"]}x{default["height"]}; REG default 4:5, 1080x1350). '
            'Set custom_size_requested: true only when the user explicitly requests another size.'
        )
    return canvas, dims


def _is_clean_photo(brief: dict, slide) -> bool:
    """True for a slide that is the owner's real photo with no text on it."""
    return (isinstance(slide, dict) and bool(slide.get('original_photo') or brief.get('visual_type') == 'original-photo')
            and not slide.get('headline') and not slide.get('body'))


def _photo_file(brand: dict, slide: dict, number: int) -> Path:
    raw = slide.get('image_source')
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError(f'Slide {number} is an original photo: set image_source to the photo in the brand folder.')
    photo = brand['_dir'] / raw
    if not photo.is_file():
        raise ValueError(f'Slide {number}: photo not found at {photo}.')
    return photo


def _photo_slide(brand: dict, slide: dict, number: int, post_dir: Path | None) -> dict:
    """Plan entry for a clean photo: crop the real file, never generate a picture."""
    photo, raw = _photo_file(brand, slide, number), slide['image_source']
    post = Path(post_dir).name if post_dir else '<post>'
    return {
        'slide': number,
        'headline': '',
        'body': '',
        'image_source': raw,
        'role': slide.get('role'),
        'tool': 'post_folders.py crop-photo',
        'command': f'python <skill>/scripts/post_folders.py crop-photo {brand["slug"]} {post} "{raw}" --slide {number}',
        'referenced_image_paths': [str(photo)],
    }


def _feed_check(brief: dict, brand: dict, cover_background: str,
                post_dir: Path | None = None) -> tuple[str | None, str | None, str]:
    """Check the cover against the brand's Instagram feed theme; returns role, hex and a prompt line.

    A post planned in a content calendar (post_dir is its Building/ folder) takes the
    calendar's role; any other post takes the next role after the approved posts.
    """
    theme = brand.get('feed_theme')
    if not theme:
        return None, None, ''
    role = brief.get('feed_role')
    roles = theme['roles']
    content_roles = {'I', 'F', 'H', 'P', 'Z', 'T'}
    if role not in set(roles) | content_roles:
        raise ValueError(f'This brand has a feed theme: set feed_role to one of {", ".join(sorted(set(roles) | content_roles))} '
                         '(python scripts/feed_theme.py next <brand> gives the next one).')
    override = brief.get('feed_override', False)
    if not isinstance(override, bool):
        raise ValueError('feed_override must be true or false.')
    hex_value = roles.get(role)
    if role in COLOUR_ROLES and cover_background.upper() != hex_value.upper():
        raise ValueError(f'Cover background {cover_background} does not match feed role {role} ({hex_value}).')
    slot = slot_for_post(brand, post_dir) or {}
    planned = slot.get('effective_feed_role') or slot.get('feed_role')
    expected = planned or next_role(brand, read_log(brand))
    if role != expected and not override:
        source = f'The calendar ({slot["_schedule"]}) gives this post' if planned else 'The feed theme says the next post is'
        raise ValueError(f'{source} role {expected}, not {role}. '
                         'Use that role, or set feed_override: true when the owner chooses otherwise.')
    patterns = {p['id']: p for p in load_patterns()['patterns']}
    pattern = patterns.get(slot.get('_pattern')) or patterns[theme['pattern']]
    shown = f'{role} ({hex_value})' if hex_value else role
    line = (f"Feed theme: {pattern['name']}; this post's role {shown}; theme palette {', '.join(roles.values())}; "
            'keep the brand accent restrained.')
    return role, hex_value, line


def prepare(brief: dict, base_dir: Path | None = None, brands_dir: Path | None = None) -> dict:
    """Validate a REG artwork brief for its brand and build per-slide ImageGen prompts."""
    if not isinstance(brief, dict):
        raise ValueError('Brief must be an object.')
    slug = brief.get('brand')
    if not isinstance(slug, str) or not slug.strip():
        raise ValueError('Name the brand (brief.brand, the brand id from BRANDS/<SLUG>/brand.json). Run brand setup first if it has no profile.')
    brand = load_brand(slug, find_brands_dir(brands_dir))
    amounts = brief.get('owner_supplied_amounts', [])
    if not isinstance(amounts, list) or any(not isinstance(a, str) for a in amounts):
        raise ValueError('owner_supplied_amounts must be a list of text amounts.')
    for amount in amounts:
        if not normalize_amount(amount):
            raise ValueError(f'owner_supplied_amounts entry {amount!r} needs a currency, e.g. ₹180 or $12.')

    taste_mode = brief.get('taste_mode', 'reg-default')
    if taste_mode not in VALID_TASTE_MODES:
        raise ValueError(f'taste_mode must be one of {sorted(VALID_TASTE_MODES)}.')

    is_product_post = brief.get('is_product_post', False)
    if not isinstance(is_product_post, bool):
        raise ValueError('is_product_post must be a boolean.')

    pillar = brief.get('pillar')
    if pillar is not None and brand['pillars'] and pillar not in brand['pillars']:
        raise ValueError(f'pillar must be one of this brand\'s pillars: {", ".join(brand["pillars"])}.')

    slides = brief.get('slides')
    photo_only = isinstance(slides, list) and bool(slides) and all(_is_clean_photo(brief, s) for s in slides)
    if photo_only:
        # Nothing is designed, so a photo post has no style or reference.
        style, reference, style_origin = {'id': 'original-photo'}, None, 'original-photo'
    else:
        style, reference, style_origin = _resolve_style(brief, base_dir=base_dir, brand=brand)
    canvas, dims = _resolve_canvas(brief, brand)

    more_slides_requested = brief.get('more_slides_requested', False)
    validate_slide_count(slides, more_slides_requested)

    format_name = brief.get('format', 'carousel' if len(slides) > 1 else 'single')
    if format_name not in {'single', 'carousel'}:
        raise ValueError('format must be single or carousel.')
    if format_name == 'single' and len(slides) != 1:
        raise ValueError('A single post requires exactly one slide.')
    if format_name == 'carousel' and len(slides) < 2:
        raise ValueError('A carousel requires at least two slides.')
    approved_cover = None
    if brief.get('approved_cover_path') is not None:
        raw_cover = brief['approved_cover_path']
        if not isinstance(raw_cover, str) or not raw_cover.strip():
            raise ValueError('approved_cover_path must be a non-empty string.')
        approved_cover = _resolve_reference_path(raw_cover, base_dir=base_dir)
        if not approved_cover.is_file():
            raise ValueError('Approved cover image missing at ' + raw_cover)

    caption = brief.get('caption', '')
    if not isinstance(caption, str):
        raise ValueError('Caption must be text.')
    caption_errors = lint_caption(caption, brand, amounts)
    if caption_errors:
        raise ValueError('Caption: ' + ' '.join(caption_errors))

    output = []
    image_descriptions = set()
    for number, slide in enumerate(slides, 1):
        if not isinstance(slide, dict):
            raise ValueError(f'Slide {number} must be an object.')
        slide = dict(slide)
        if 'role' in slide and slide['role'] not in VALID_SLIDE_ROLES:
            raise ValueError(f'Slide {number}: unknown carousel role.')
        if format_name == 'carousel':
            slide.setdefault('role', 'cover' if number == 1 else 'close' if number == len(slides) else 'second-cover' if number == 2 else 'content')
        if _is_clean_photo(brief, slide):
            if number == 1:
                feed_role, feed_hex, _ = _feed_check(brief, brand, slide.get('background', ''), base_dir)
            output.append(_photo_slide(brand, slide, number, base_dir))
            continue
        panel = slide.get('reference_panel')
        if panel is not None and (not isinstance(panel, str) or not panel.strip()):
            raise ValueError(f'Slide {number}: reference_panel must be a non-empty string.')
        if style.get('reference_scope') == 'style-board' and not panel:
            panels = style.get('reference_panels', {})
            panel = panels.get(slide.get('role', 'cover')) or panels.get('content')
            if not panel:
                raise ValueError(f'Slide {number}: choose reference_panel from this style board.')
            slide['reference_panel'] = panel
        headline = slide.get('headline', '')
        body = slide.get('body', '')
        if not isinstance(headline, str) or not headline.strip() or not isinstance(body, str):
            raise ValueError(f'Slide {number} needs a headline and optional string body (or original_photo: true with image_source and no text).')
        background = slide.get('background', '')
        if not isinstance(background, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', background):
            raise ValueError(f'Slide {number} needs a six-digit background hex.')
        lint_errors = lint_slide(headline, body, background, brand, amounts)
        if lint_errors:
            raise ValueError(f'Slide {number}: ' + ' '.join(lint_errors))
        if number == 1:
            feed_role, feed_hex, feed_line = _feed_check(brief, brand, background, base_dir)
        photo = slide.get('image_description', '')
        if not isinstance(photo, str):
            raise ValueError('image_description must be a string.')
        if style['image_policy'] == 'required' and not photo.strip():
            raise ValueError(f'{style["id"]} needs a content-specific image description.')
        if style['image_policy'] == 'none' and photo.strip():
            raise ValueError(f'{style["id"]} is intentionally type-only; select another style for an image.')
        key = ' '.join(photo.lower().split())
        if key and key in image_descriptions:
            raise ValueError('Repeated image description: specify a distinct subject/action/composition per slide.')
        image_descriptions.add(key)

        prompt = _build_slide_prompt(
            brand=brand,
            style=style,
            style_origin=style_origin,
            taste_mode=taste_mode,
            is_product_post=is_product_post,
            dims=dims,
            slide=slide,
            series_notes=brief.get('series_notes', ''),
        )
        if number == 1 and feed_line:
            prompt += '\n' + feed_line
        references = [str(reference)] if reference is not None else []
        if approved_cover and number > 1:
            if reference is None or approved_cover.resolve() != reference.resolve():
                references.append(str(approved_cover))
            prompt += '\nThe last attached image is the approved cover: preserve its type family, spacing, texture and palette relationships; create this slide\'s distinct layout and visual rather than duplicating the cover.'
        output.append({
            'slide': number,
            'headline': headline,
            'body': body,
            'image_description': photo,
            'reference_panel': panel,
            'role': slide.get('role'),
            'tool': 'built-in ImageGen',
            'prompt': prompt,
            'referenced_image_paths': references,
            'transparent_background': False,
        })

    return {
        'brand': brand['slug'],
        'brand_notes_warnings': [f'{name} changed after brand.json: run "update brand" to fold it in.' for name in stale_notes(brand)],
        'style_id': style['id'],
        'format': format_name,
        'more_slides_requested': more_slides_requested,
        'style_origin': style_origin,
        'original_design_requested': style_origin == 'original',
        'taste_mode': taste_mode,
        'is_product_post': is_product_post,
        'feed_role': feed_role,
        'feed_hex': feed_hex,
        'requested_canvas': canvas,
        'caption': caption,
        'slides': output,
        'status': 'photo crops planned; run each command' if photo_only else 'prompts prepared; no artwork generated or delivered',
        'next': 'Run each crop command, then look at every slide.' if photo_only else 'Honor the selected design route, inspect any actual references, invoke built-in ImageGen, then verify every raster. Compare against a reference only for reference-based designs.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('brief', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--brands-dir', type=Path, help='The BRANDS folder (default: REG_BRANDS_DIR, else the nearest BRANDS/ in this folder or a parent)')
    args = parser.parse_args()
    utf8_output()
    try:
        raw_brief = read_json(args.brief)
        plan = prepare(raw_brief, base_dir=args.brief.resolve().parent, brands_dir=args.brands_dir)
    except (ValueError, TypeError) as error:
        parser.error(str(error))
    if args.out.exists():
        parser.error('Output exists; choose a new version to preserve prior prompts.')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Prepared {len(plan["slides"])} slides. No images generated, no messages sent.')


if __name__ == '__main__':
    main()
