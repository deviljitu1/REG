"""Local zero-API 9:16 Instagram Reels toolchain: footage audit, copy/brand checks, FFmpeg/Pillow render, safe-zone check, and approval."""

import argparse
import base64
from datetime import date
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from PIL import Image, ImageDraw, ImageFont, ImageOps

SKILL = Path(__file__).resolve().parents[1]
REG_SCRIPTS = SKILL.parent / 'reg/scripts'
RENDERER = SKILL.parent / 'reg/renderer'
if not REG_SCRIPTS.is_dir():
    sys.exit(f'Install the reg skill next to reels: {REG_SCRIPTS} was not found.')
if str(REG_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(REG_SCRIPTS))

from brand import BrandError, find_brands_dir, load_brand, utf8_output
from calendar_slots import slot_for_post
from copy_lint import lint_caption, lint_slide, normalize_amount
from feed_theme import COLOUR_ROLES, append_log, next_role, read_log
from post_folders import new_post
from sound_check import check_sound

SCHEMA = json.loads((SKILL / 'references/reel-brief-schema.json').read_text(encoding='utf-8'))['properties']
MODES = SCHEMA['mode']['enum']
VIDEO_STYLES = SCHEMA['video_style']['enum']

VIDEO_EXTS = {'.mov', '.mp4', '.m4v', '.mkv', '.avi', '.webm'}
IMAGE_EXTS = {'.png', '.jpg', '.jpeg', '.webp'}
AUDIO_EXTS = {'.mp3', '.wav', '.m4a', '.aac'}
REEL_VER = re.compile(r'^reel-v(\d+)\.mp4$', re.IGNORECASE)
COVER_VER = re.compile(r'^cover-v(\d+)\.png$', re.IGNORECASE)
OUT_W, OUT_H, FPS = 1080, 1920, 30
# Instagram 9:16 safe box inside 1080x1920: keep top 14% (268), bottom 32% (615), right 12% (130) clear
SAFE_X0, SAFE_Y0, SAFE_X1, SAFE_Y1 = 72, 290, 930, 1260
# Character size, the same as UPPER + LOWER and SHOULDER in reg/code-styles/rig.ts.
ARM_REACH, SHOULDER_HALF = 370, 150
CHARACTER = {'x': 540, 'y': 1180, 'scale': 1}
CHARACTER_PARTS = ('head', 'torso', 'upperArm', 'forearm', 'hand')


def _run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=cwd)
    if proc.returncode != 0:
        raise RuntimeError(f'Command failed ({cmd[0]}): {proc.stderr.strip() or proc.stdout.strip()}')
    return proc


def probe_media(path: Path) -> dict:
    """Return compact video/audio metadata using ffprobe."""
    proc = _run([
        'ffprobe', '-v', 'quiet', '-print_format', 'json',
        '-show_format', '-show_streams', str(path),
    ])
    raw = json.loads(proc.stdout)
    fmt = raw.get('format', {})
    streams = raw.get('streams', [])
    v = next((s for s in streams if s.get('codec_type') == 'video'), None)
    a = next((s for s in streams if s.get('codec_type') == 'audio'), None)
    fps = 0.0
    if v and v.get('avg_frame_rate') and '/' in v['avg_frame_rate']:
        num, den = v['avg_frame_rate'].split('/', 1)
        if int(den or 0) > 0:
            fps = round(int(num) / int(den), 2)
    return {
        'file': path.name,
        'path': str(path),
        'duration': round(float(fmt.get('duration') or 0.0), 2),
        'width': int(v['width']) if v and v.get('width') else 0,
        'height': int(v['height']) if v and v.get('height') else 0,
        'codec': v.get('codec_name') if v else (a.get('codec_name') if a else ''),
        'fps': fps,
        'has_audio': a is not None,
        'audio_codec': a.get('codec_name') if a else None,
    }


def _load_brand_font(brand_dir: Path, size: int, prefer_sans: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    font_dir = brand_dir / 'Brand/fonts'
    if font_dir.is_dir():
        ttfs = sorted(p for p in font_dir.rglob('*.ttf') if 'italic' not in p.name.lower())
        if prefer_sans and len(ttfs) > 1:
            return ImageFont.truetype(str(ttfs[-1]), size)
        if ttfs:
            return ImageFont.truetype(str(ttfs[0]), size)
    for fallback in (
        'C:/Windows/Fonts/georgiab.ttf' if not prefer_sans else 'C:/Windows/Fonts/arial.ttf',
        'C:/Windows/Fonts/arialbd.ttf',
        'C:/Windows/Fonts/arial.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    ):
        if Path(fallback).is_file():
            return ImageFont.truetype(fallback, size)
    return ImageFont.load_default()


def _hex_rgb(hex_colour: str, alpha: int = 255) -> tuple[int, int, int, int]:
    h = hex_colour.lstrip('#')
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha


def _luminance(hex_colour: str) -> float:
    r, g, b, _ = _hex_rgb(hex_colour)
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0


def _wrap_lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont | ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    lines, cur = [], ''
    for word in text.split():
        trial = f'{cur} {word}'.strip()
        if cur and draw.textlength(trial, font=font) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def _resolve_brand_asset(brand_dir: Path, raw: str) -> Path:
    p = Path(raw)
    if p.is_absolute():
        return p
    direct = brand_dir / p
    if direct.is_file():
        return direct
    for sub in ('Research/media/raw-footages', 'Research/media/stock-footages', 'Research/media/audio', 'Research/media'):
        cand = brand_dir / sub / p
        if cand.is_file():
            return cand
    return direct


def inspect_footage(brand: dict, out_sheet: Path | None = None, out_md: Path | None = None) -> dict:
    """Audit all video and audio assets in BRANDS/<SLUG>/Research/media/ and generate a contact sheet."""
    media_root = brand['_dir'] / 'Research/media'
    videos = sorted(p for p in media_root.rglob('*') if p.is_file() and p.suffix.lower() in VIDEO_EXTS) if media_root.is_dir() else []
    audios = sorted(p for p in media_root.rglob('*') if p.is_file() and p.suffix.lower() in AUDIO_EXTS) if media_root.is_dir() else []

    video_meta = [probe_media(v) | {'rel_path': v.relative_to(brand['_dir']).as_posix()} for v in videos]
    audio_meta = [probe_media(a) | {'rel_path': a.relative_to(brand['_dir']).as_posix()} for a in audios]

    md_path = out_md or (brand['_dir'] / 'Research/footage-audit.md')
    lines = [
        f"# {brand['name']} — Local Footage & Audio Audit",
        '',
        f"- **Scanned root:** `{media_root}`",
        f"- **Videos found:** {len(video_meta)} | **Audio tracks found:** {len(audio_meta)}",
        '',
        '| File | Relative Path | Resolution | Duration (s) | FPS | Audio |',
        '|---|---|---|---|---|---|',
    ]
    for m in video_meta:
        lines.append(f"| `{m['file']}` | `{m['rel_path']}` | {m['width']}x{m['height']} | {m['duration']} | {m['fps']} | {'yes' if m['has_audio'] else 'no'} |")
    if audio_meta:
        lines += ['', '## Audio Files', '']
        for a in audio_meta:
            lines.append(f"- `{a['rel_path']}` ({a['duration']}s, `{a['codec']}`)")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')

    sheet_path = out_sheet or (brand['_dir'] / 'Research/footage-contact-sheet.jpg')
    if video_meta:
        cols = 3
        cell_w, cell_h, gap, hdr = 270, 360, 12, 34
        sheet_h = 20 + len(video_meta) * (cell_h + hdr + gap)
        sheet = Image.new('RGB', (20 + cols * (cell_w + gap), sheet_h), (24, 24, 24))
        draw = ImageDraw.Draw(sheet)
        font = _load_brand_font(brand['_dir'], 16, prefer_sans=True)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            for row_idx, meta in enumerate(video_meta):
                y0 = 16 + row_idx * (cell_h + hdr + gap)
                draw.text((16, y0), f"{meta['rel_path']} ({meta['width']}x{meta['height']}, {meta['duration']}s)", fill=(245, 245, 245), font=font)
                dur = max(meta['duration'], 0.6)
                stamps = [round(dur * frac, 2) for frac in (0.1, 0.5, 0.85)]
                for col_idx, ts in enumerate(stamps):
                    thumb = tmp_dir / f'f_{row_idx}_{col_idx}.jpg'
                    subprocess.run([
                        'ffmpeg', '-y', '-ss', str(ts), '-i', meta['path'],
                        '-frames:v', '1', '-q:v', '4', str(thumb),
                    ], capture_output=True)
                    x0 = 16 + col_idx * (cell_w + gap)
                    y_img = y0 + 26
                    if thumb.is_file():
                        im = ImageOps.exif_transpose(Image.open(thumb)).convert('RGB')
                        sheet.paste(ImageOps.fit(im, (cell_w, cell_h), Image.Resampling.LANCZOS), (x0, y_img))
                        draw.text((x0 + 6, y_img + 6), f'{ts:.1f}s', fill=(255, 230, 100), font=font)
        sheet.save(sheet_path, quality=88)

    return {'videos': video_meta, 'audios': audio_meta, 'audit_md': str(md_path), 'contact_sheet': str(sheet_path) if video_meta else None}


def _number_error(value, name: str, low: float, high: float = math.inf) -> str | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
        limit = f'from {low:g} to {high:g}' if math.isfinite(high) else f'{low:g} or more'
        return f'{name} must be a number, {limit} (seconds).'
    return None


def _planned_duration(brief: dict) -> float:
    outro = float(brief.get('outro_duration', 2.0)) if brief.get('show_logo_outro', True) else 0.0
    return sum(float(c['duration']) for c in brief['clips']) + outro


def _outro_name(brand: dict) -> str:
    return brand['name'] if brand.get('name_on_art', True) else ''


def _logo_file(brand: dict) -> Path | None:
    path = brand['_dir'] / brand['logo_path'] if brand.get('logo_path') else None
    return path if path and path.is_file() and path.suffix.lower() in IMAGE_EXTS else None


def _audio_paths(brief: dict) -> dict[str, str]:
    audio = brief.get('audio') or {}
    return {k: audio[k] for k in ('path', 'vo_path', 'music_path', 'sfx_path') if audio.get(k)}


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _is_point(value) -> bool:
    return isinstance(value, list) and len(value) == 2 and all(map(_is_number, value))


def _bans(brand: dict, words: str) -> bool:
    return any(re.search(rf'\b({words})\b', ban, re.IGNORECASE) for ban in brand.get('art_bans', []))


def _character_errors(brand: dict, clip: dict, mode: str) -> list[str]:
    who = clip['character']
    if not isinstance(who, dict) or not isinstance(who.get('moves'), list):
        return ['character needs a "moves" list.']
    errors = []
    if mode == 'footage-edit':
        errors.append('character needs an animated mode such as story-short, not footage-edit.')
    if _bans(brand, 'people|person|humans?|characters?|hands?'):
        errors.append('this brand\'s art_bans rule out a character.')
    body = {**CHARACTER, **{k: who[k] for k in CHARACTER if k in who}}
    if not all(map(_is_number, body.values())) or not 0.3 <= body['scale'] <= 2:
        return [*errors, 'character x, y and scale must be numbers, with scale from 0.3 to 2.']
    for key in ('skin', 'hair', 'shirt'):
        if key in who and not re.fullmatch(r'#[0-9A-Fa-f]{6}', str(who[key])):
            errors.append(f'character {key} must be a six-digit hex colour.')
    for n, move in enumerate(who['moves'], 1):
        name = f'character move {n}'
        if not isinstance(move, dict) or move.get('hand') not in ('left', 'right'):
            errors.append(f'{name}: hand must be left or right (as seen on screen).')
            continue
        length = clip.get('duration')
        if not _is_number(move.get('at')) or move['at'] < 0 or _is_number(length) and move['at'] >= length:
            errors.append(f'{name}: at must be a second inside the clip.')
        if move.get('pose', 'open') not in ('open', 'point', 'relaxed'):
            errors.append(f'{name}: pose must be open, point or relaxed.')
        if 'to' not in move:
            if move.get('action') not in ('wave', 'rest'):
                errors.append(f'{name}: give a "to" point, or action wave or rest.')
        elif not _is_point(move['to']):
            errors.append(f'{name}: to must be [x, y] in the 1080x1920 frame.')
        else:
            shoulder = body['x'] + (1 if move['hand'] == 'right' else -1) * SHOULDER_HALF * body['scale']
            gap, reach = math.dist(move['to'], (shoulder, body['y'])), ARM_REACH * body['scale']
            if gap > reach * 0.96:
                errors.append(f'{name}: the target is {gap:.0f}px from the shoulder but the arm can reach {reach * 0.96:.0f}px. '
                              'Move the target or the character closer.')
    parts = who.get('parts') or {}
    for key, part in parts.items():
        if key not in CHARACTER_PARTS or not isinstance(part, dict) or not _is_point(part.get('pivot')) or not _is_point(part.get('end', [0, 0])):
            errors.append(f'character part {key}: use {", ".join(CHARACTER_PARTS)}, each with source and pivot [x, y].')
        elif _resolve_brand_asset(brand['_dir'], str(part.get('source'))).suffix.lower() != '.png' \
                or not _resolve_brand_asset(brand['_dir'], str(part.get('source'))).is_file():
            errors.append(f'character part {key}: no transparent PNG at {part.get("source")}.')
    return errors


def _character_props(brand: dict, who: dict, colours: dict) -> dict:
    props = {**CHARACTER, 'skin': '#C98F65', 'hair': '#3A2A22', **colours,
             **{k: who[k] for k in (*CHARACTER, 'skin', 'hair', 'shirt', 'moves') if k in who},
             'face': bool(who.get('face', True)) and not _bans(brand, 'faces?')}
    parts = {}
    for key, part in (who.get('parts') or {}).items():
        path = _resolve_brand_asset(brand['_dir'], part['source'])
        with Image.open(path) as im:
            width, height = im.size
        parts[key] = {'src': _to_data_url(path), 'width': width, 'height': height, **{k: part[k] for k in ('pivot', 'end', 'size') if k in part}}
    return {**props, 'parts': parts}


def validate_reel_brief(brief: dict, base_dir: Path | None = None, brands_dir: Path | None = None) -> tuple[dict, dict, list[str]]:
    """Validate reel-brief.json against brand rules, REG copy lint, calendar slots, and file paths."""
    slug = brief.get('brand')
    if not isinstance(slug, str) or not slug.strip():
        raise ValueError('reel-brief.json requires "brand" slug.')
    brand = load_brand(slug, find_brands_dir(brands_dir))

    amounts = brief.get('owner_supplied_amounts', [])
    if not isinstance(amounts, list) or any(not isinstance(a, str) for a in amounts):
        raise ValueError('owner_supplied_amounts must be a list of strings.')
    for amount in amounts:
        if not normalize_amount(amount):
            raise ValueError(f'owner_supplied_amounts entry {amount!r} needs a currency, e.g. ₹99.')

    clips = brief.get('clips')
    if not isinstance(clips, list) or not clips:
        raise ValueError('reel-brief.json requires non-empty "clips" list.')

    cover = brief.get('cover')
    if not isinstance(cover, dict) or not cover.get('headline') or not cover.get('background'):
        raise ValueError('reel-brief.json requires cover.headline and cover.background.')

    palette = brand.get('palette', {})
    never_use = {c.upper() for c in palette.get('never_use', [])}
    avoid_bg = {c.upper() for c in palette.get('avoid_full_canvas', [])}
    cover_bg = str(cover['background']).upper()
    if cover_bg in never_use:
        raise ValueError(f'Cover background {cover_bg} is in brand never_use.')
    if cover_bg in avoid_bg:
        raise ValueError(f'Cover background {cover_bg} is in brand avoid_full_canvas.')

    errors = []
    bg_default = (brand.get('feed_theme') or {}).get('roles', {}).get('L') or '#F2EFEA'

    mode = brief.get('mode', 'footage-edit')
    if mode not in MODES:
        errors.append(f'mode must be one of {", ".join(MODES)}.')
    if brief.get('video_style') is not None and brief['video_style'] not in VIDEO_STYLES:
        errors.append(f'video_style must be one of {", ".join(VIDEO_STYLES)}.')
    preview = cover.get('preview_clip_index', 0)
    if isinstance(preview, bool) or not isinstance(preview, int) or not 0 <= preview < len(clips):
        errors.append(f'cover.preview_clip_index must be a whole number from 0 to {len(clips) - 1} (0 is the first clip).')
    if brief.get('show_logo_outro', True):
        if error := _number_error(brief.get('outro_duration', 2.0), 'outro_duration', 1, 5):
            errors.append(error)
        errors.extend(f'Outro: {e}' for e in lint_slide('', brand['cta'], bg_default, brand, owner_supplied_amounts=amounts))
    for idx, clip in enumerate(clips, 1):
        time_errors = [e for e in (_number_error(clip.get('duration'), f'Clip {idx}: duration', 0.4, 30),
                                   _number_error(clip.get('start', 0), f'Clip {idx}: start', 0)) if e]
        errors.extend(time_errors)
        raw_src = (clip.get('source') or '').strip()
        if raw_src:
            src = _resolve_brand_asset(brand['_dir'], raw_src)
            if not src.is_file() or src.suffix.lower() not in VIDEO_EXTS | IMAGE_EXTS:
                errors.append(f'Clip {idx}: missing or unsupported media at {raw_src}.')
            elif src.suffix.lower() in VIDEO_EXTS and not time_errors:
                try:
                    length = probe_media(src)['duration']
                except RuntimeError:
                    errors.append(f'Clip {idx}: {raw_src} cannot be read as a video.')
                else:
                    end = clip.get('start', 0) + clip['duration']
                    if end > length + 0.05:
                        errors.append(f'Clip {idx}: needs footage up to {end:.2f}s, but {raw_src} is {length:.2f}s long. Lower start or duration.')
        elif mode == 'footage-edit':
            errors.append(f'Clip {idx}: missing media source for footage-edit clip.')
        elif not (clip.get('headline') or clip.get('subtext') or clip.get('character')):
            errors.append(f'Clip {idx}: supply source media, a character or headline/subtext for {mode}.')
        if clip.get('character') is not None:
            errors.extend(f'Clip {idx}: {e}' for e in _character_errors(brand, clip, mode))
        if clip.get('headline') or clip.get('subtext'):
            errors.extend(lint_slide(
                clip.get('headline', ''), clip.get('subtext', ''), bg_default,
                brand, owner_supplied_amounts=amounts,
            ))

    errors.extend(lint_slide(
        cover.get('headline', ''), cover.get('body', ''), str(cover['background']),
        brand, owner_supplied_amounts=amounts,
    ))
    if brief.get('caption'):
        errors.extend(f'Caption: {e}' for e in lint_caption(brief['caption'], brand, owner_supplied_amounts=amounts))

    for key, raw in _audio_paths(brief).items():
        if not _resolve_brand_asset(brand['_dir'], raw).is_file():
            errors.append(f'Missing audio file ({key}): {raw}.')
    if brief.get('lut_path'):
        lpath = _resolve_brand_asset(brand['_dir'], brief['lut_path'])
        if not lpath.is_file():
            errors.append(f'Missing LUT file: {brief["lut_path"]}.')

    theme = brand.get('feed_theme')
    if theme:
        role = brief.get('feed_role')
        roles = theme['roles']
        content_roles = {'I', 'F', 'H', 'P', 'Z', 'T'}
        if role not in set(roles) | content_roles:
            errors.append(f'Brand has a feed theme; set feed_role to one of {", ".join(sorted(set(roles) | content_roles))}.')
        elif role in COLOUR_ROLES and cover_bg != roles[role].upper():
            errors.append(f'Cover background {cover_bg} does not match feed role {role} ({roles[role]}).')
        else:
            slot = slot_for_post(brand, base_dir)
            expected = (slot.get('effective_feed_role') or slot.get('feed_role')) if slot else next_role(brand, read_log(brand))
            if expected and role != expected and not brief.get('feed_override', False):
                errors.append(f'Feed theme expects role {expected}, not {role} (or set feed_override: true).')

    return brand, brief, errors


def _make_caption_overlay(brand: dict, clip: dict, out_png: Path) -> None:
    overlay = Image.new('RGBA', (OUT_W, OUT_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    headline = (clip.get('headline') or '').strip()
    subtext = (clip.get('subtext') or '').strip()
    if not headline and not subtext:
        overlay.save(out_png)
        return

    palette = brand.get('palette', {})
    bg_hex = (brand.get('feed_theme') or {}).get('roles', {}).get('D') or palette.get('primary') or '#2B2B2B'
    light_hex = (brand.get('feed_theme') or {}).get('roles', {}).get('L') or '#F2EFEA'
    accent_hex = clip.get('accent_color') or (palette.get('accents')[-1] if palette.get('accents') else light_hex)

    h_font = _load_brand_font(brand['_dir'], 58, prefer_sans=False)
    b_font = _load_brand_font(brand['_dir'], 32, prefer_sans=True)
    max_w = SAFE_X1 - SAFE_X0 - 48
    h_lines = _wrap_lines(draw, headline, h_font, max_w) if headline else []
    b_lines = _wrap_lines(draw, subtext, b_font, max_w) if subtext else []

    h_step, b_step = 68, 42
    total_h = len(h_lines) * h_step + len(b_lines) * b_step + (16 if h_lines and b_lines else 0) + 44
    pos = clip.get('text_position', 'upper')
    if pos == 'lower':
        y_box = SAFE_Y1 - total_h - 10
    elif pos == 'center':
        y_box = (SAFE_Y0 + SAFE_Y1 - total_h) // 2
    else:
        y_box = SAFE_Y0 + 18

    draw.rounded_rectangle([SAFE_X0, y_box, SAFE_X1, y_box + total_h], radius=22, fill=_hex_rgb(bg_hex, 215))
    draw.rounded_rectangle([SAFE_X0, y_box, SAFE_X0 + 10, y_box + total_h], radius=5, fill=_hex_rgb(accent_hex, 255))

    y = y_box + 22
    ink = _hex_rgb(light_hex, 255)
    for ln in h_lines:
        draw.text((SAFE_X0 + 28, y), ln, fill=ink, font=h_font)
        y += h_step
    if h_lines and b_lines:
        y += 12
    for ln in b_lines:
        draw.text((SAFE_X0 + 28, y), ln, fill=ink, font=b_font)
        y += b_step
    overlay.save(out_png)


def _make_outro_image(brand: dict, out_png: Path) -> None:
    palette = brand.get('palette', {})
    roles = (brand.get('feed_theme') or {}).get('roles', {})
    bg_hex = roles.get('D') or palette.get('primary') or '#2B2B2B'
    light_hex = roles.get('L') or '#F2EFEA'

    im = Image.new('RGB', (OUT_W, OUT_H), _hex_rgb(bg_hex)[:3])
    draw = ImageDraw.Draw(im)
    logo_file = _logo_file(brand)
    y_cursor = 480
    if logo_file:
        logo = Image.open(logo_file).convert('RGBA')
        logo.thumbnail((360, 360), Image.Resampling.LANCZOS)
        im.paste(logo, ((OUT_W - logo.width) // 2, y_cursor), logo)
        y_cursor += logo.height + 44

    font = _load_brand_font(brand['_dir'], 54, prefer_sans=False)
    sub_font = _load_brand_font(brand['_dir'], 32, prefer_sans=True)
    name = _outro_name(brand)
    nw = draw.textlength(name, font=font)
    ink = _hex_rgb(light_hex)[:3] if _luminance(bg_hex) < 0.5 else (25, 25, 25)
    if name:
        draw.text(((OUT_W - nw) // 2, y_cursor), name, fill=ink, font=font)
        y_cursor += 78
    cta = brand.get('cta') or ''
    if cta:
        for idx, line in enumerate(_wrap_lines(draw, cta, sub_font, SAFE_X1 - SAFE_X0)):
            lw = draw.textlength(line, font=sub_font)
            draw.text(((OUT_W - lw) // 2, y_cursor + idx * 44), line, fill=ink, font=sub_font)
    im.save(out_png)


def _next_version(folder: Path, pattern: re.Pattern[str], template: str) -> Path:
    nums = [int(m.group(1)) for p in folder.iterdir() if p.is_file() and (m := pattern.match(p.name))]
    return folder / template.format((max(nums) if nums else 0) + 1)


def _render_grid_cover(brand: dict, brief: dict, frame_jpg: Path | None, out_png: Path) -> None:
    cover = brief['cover']
    bg_hex = cover['background']
    roles = (brand.get('feed_theme') or {}).get('roles', {})
    light_rgb = _hex_rgb(roles.get('L') or '#F2EFEA')[:3]
    dark_rgb = _hex_rgb(roles.get('D') or '#1F1F1F')[:3]
    ink = light_rgb if _luminance(bg_hex) < 0.5 else dark_rgb
    canvas = Image.new('RGB', (1080, 1350), _hex_rgb(bg_hex)[:3])
    draw = ImageDraw.Draw(canvas)
    h_font = _load_brand_font(brand['_dir'], 64, prefer_sans=False)
    b_font = _load_brand_font(brand['_dir'], 32, prefer_sans=True)

    h_lines = _wrap_lines(draw, cover['headline'], h_font, 920)
    b_lines = _wrap_lines(draw, cover['body'], b_font, 900) if cover.get('body') else []
    # Without a picture the text is the whole cover, so it sits in the middle.
    text_h = len(h_lines) * 74 + (14 + len(b_lines) * 42 if b_lines else 0)
    y = 76 if frame_jpg else (1350 - text_h) // 2
    for ln in h_lines:
        lw = draw.textlength(ln, font=h_font)
        draw.text(((1080 - lw) // 2, y), ln, fill=ink, font=h_font)
        y += 74
    if b_lines:
        y += 14
        for ln in b_lines:
            lw = draw.textlength(ln, font=b_font)
            draw.text(((1080 - lw) // 2, y), ln, fill=ink, font=b_font)
            y += 42

    if frame_jpg and frame_jpg.is_file():
        still = ImageOps.exif_transpose(Image.open(frame_jpg)).convert('RGB')
        top = max(y + 44, 380)
        box_w, box_h = 840, 1350 - top - 70
        if box_h > 200:
            crop_still = ImageOps.fit(still, (box_w, box_h), method=Image.Resampling.LANCZOS)
            canvas.paste(crop_still, ((1080 - box_w) // 2, top))
    canvas.save(out_png, 'PNG')


def _to_data_url(path: Path) -> str:
    mime = 'image/png' if path.suffix.lower() == '.png' else 'image/jpeg'
    return f'data:{mime};base64,' + base64.b64encode(path.read_bytes()).decode('ascii')


def _footage_input(brand: dict, brief: dict, clip: dict, src: Path) -> tuple[list[str], str]:
    """FFmpeg input and filter for one video clip: its own time range, cropped to 9:16, graded."""
    vf = f'scale={OUT_W}:{OUT_H}:force_original_aspect_ratio=increase,crop={OUT_W}:{OUT_H},setsar=1,fps={FPS}'
    if brief.get('lut_path'):
        lut = str(_resolve_brand_asset(brand['_dir'], brief['lut_path'])).replace('\\', '/').replace(':', r'\:')
        vf += f",lut3d=file='{lut}'"
    return ['-ss', str(clip.get('start', 0)), '-t', str(clip['duration']), '-i', str(src)], f'{vf},format=yuv420p'


def _photo_input(clip: dict, src: Path, tmp_png: Path) -> tuple[list[str], str]:
    """FFmpeg input and filter for one photo: cropped (never stretched) to 9:16, slow centred push-in."""
    with Image.open(src) as raw:
        photo = ImageOps.exif_transpose(raw).convert('RGB')
    # Twice the output size keeps the slow zoom smooth.
    ImageOps.fit(photo, (OUT_W * 2, OUT_H * 2), method=Image.Resampling.LANCZOS).save(tmp_png, compress_level=1)
    frames = max(1, round(float(clip['duration']) * FPS))
    return ['-i', str(tmp_png)], (
        f"zoompan=z='min(zoom+0.0008,1.10)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s={OUT_W}x{OUT_H}:fps={FPS},"
        'setsar=1,format=yuv420p')


def _cover_frame(brand: dict, brief: dict, tmp_dir: Path) -> Path | None:
    """The preview clip's own picture, without its caption; None for a text-only scene."""
    clip = brief['clips'][brief['cover'].get('preview_clip_index', 0)]
    raw_src = (clip.get('source') or '').strip()
    if not raw_src:
        return None
    src = _resolve_brand_asset(brand['_dir'], raw_src)
    if src.suffix.lower() in IMAGE_EXTS:
        return src
    moment = {**clip, 'start': clip.get('start', 0) + min(0.4, clip['duration'] / 2)}
    clip_input, vf = _footage_input(brand, brief, moment, src)
    out = tmp_dir / 'cover_frame.png'
    _run(['ffmpeg', '-y', *clip_input, '-vf', vf, '-frames:v', '1', str(out)])
    return out


def _build_remotion_job(brand: dict, brief: dict, folder: Path, out_video_only: Path) -> dict:
    palette = brand.get('palette', {})
    roles = (brand.get('feed_theme') or {}).get('roles', {})
    light_hex = roles.get('L') or '#FAF6EF'
    dark_hex = roles.get('D') or palette.get('primary') or '#1F2421'
    accents = palette.get('accents') or []
    accent_hex = accents[-1] if accents else light_hex
    logo_file = _logo_file(brand)
    scenes = []
    footage = {}
    for idx, clip in enumerate(brief['clips']):
        sc: dict = {
            'duration': float(clip['duration']),
            'headline': (clip.get('headline') or '').strip(),
            'subtext': (clip.get('subtext') or '').strip(),
            'textPosition': clip.get('text_position', 'upper'),
        }
        if clip.get('accent_color'):
            sc['accentColor'] = clip['accent_color']
        if clip.get('character'):
            sc['character'] = _character_props(brand, clip['character'], {'shirt': accent_hex})
        raw_src = (clip.get('source') or '').strip()
        if raw_src:
            src_path = _resolve_brand_asset(brand['_dir'], raw_src)
            if src_path.suffix.lower() in IMAGE_EXTS and src_path.is_file():
                sc['image'] = _to_data_url(src_path)
            elif src_path.suffix.lower() in VIDEO_EXTS:
                sc['footage'] = {'dir': f'clip-{idx}', 'frames': max(1, round(clip['duration'] * FPS))}
                footage[f'clip-{idx}'] = (clip, src_path)
        scenes.append(sc)
    props = {
        'brandName': _outro_name(brand),
        'cta': brand.get('cta') or '',
        'videoStyle': brief.get('video_style') or 'editorial-poster',
        'width': OUT_W,
        'height': OUT_H,
        'fps': FPS,
        'lightHex': light_hex,
        'darkHex': dark_hex,
        'accentHex': accent_hex,
        'showLogoOutro': bool(brief.get('show_logo_outro', True)),
        'outroDuration': float(brief.get('outro_duration', 2.0)),
        'scenes': scenes,
    }
    if logo_file:
        props['logoDataUrl'] = _to_data_url(logo_file)
    # Remotion shows footage as frame images from here (made by the render): its own video reader
    # fails with "No frame found" when the computer is low on memory.
    media_dir = out_video_only.parent / 'media'
    job = {'props': props, 'out': str(out_video_only), 'publicDir': str(media_dir)}
    (folder / 'remotion-job.json').write_text(json.dumps(job, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return {**job, 'footage': footage}


def _mux_audio_stems(
    brand: dict,
    brief: dict,
    vid_only: Path,
    total_dur: float,
    tmp_dir: Path,
    out_mp4: Path,
    stems_dir: Path,
) -> dict[str, str]:
    """Mix single track or VO + ducked Music + low-passed SFX stems and normalize to -14 LUFS."""
    audio = brief.get('audio') or {}
    vo_rel = audio.get('vo_path')
    mu_rel = audio.get('music_path') or (audio.get('path') if vo_rel else None)
    sfx_rel = audio.get('sfx_path')
    single_rel = audio.get('path') if not vo_rel else None
    fade_in = float(audio.get('fade_in', 0.4))
    fade_out = float(audio.get('fade_out', 0.6))
    lufs = float(audio.get('normalize_lufs', -14))
    fade_start = max(0.0, total_dur - fade_out)
    exported_stems: dict[str, str] = {}

    if vo_rel:
        vo_src = _resolve_brand_asset(brand['_dir'], vo_rel)
        vo_norm = tmp_dir / 'vo_prepared.wav'
        _run([
            'ffmpeg', '-y', '-i', str(vo_src),
            '-af', f'apad=whole_dur={total_dur:.3f},atrim=0:{total_dur:.3f},loudnorm=I=-15:TP=-2:LRA=7',
            '-ar', '48000', '-ac', '2', str(vo_norm),
        ])
        stems_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(vo_norm, stems_dir / 'vo-prepared.wav')
        exported_stems['vo'] = str(stems_dir / 'vo-prepared.wav')

        mix_inputs = [str(vo_norm)]
        idx_map = {'vo': 0}

        if mu_rel:
            mu_src = _resolve_brand_asset(brand['_dir'], mu_rel)
            mu_ducked = tmp_dir / 'music_ducked.wav'
            _run([
                'ffmpeg', '-y',
                '-i', str(vo_norm),
                '-stream_loop', '-1', '-t', f'{total_dur:.3f}', '-i', str(mu_src),
                '-filter_complex',
                f'[1:a]volume=0.18,afade=t=in:st=0:d=0.25,afade=t=out:st={fade_start:.2f}:d={fade_out}[bed];'
                '[bed][0:a]sidechaincompress=threshold=0.02:ratio=10:attack=20:release=300[m]',
                '-map', '[m]', '-ar', '48000', '-ac', '2', str(mu_ducked),
            ])
            shutil.copy2(mu_ducked, stems_dir / 'music-ducked.wav')
            exported_stems['music'] = str(stems_dir / 'music-ducked.wav')
            idx_map['music'] = len(mix_inputs)
            mix_inputs.append(str(mu_ducked))

        if sfx_rel:
            sfx_src = _resolve_brand_asset(brand['_dir'], sfx_rel)
            sfx_tucked = tmp_dir / 'sfx_tucked.wav'
            _run([
                'ffmpeg', '-y', '-i', str(sfx_src),
                '-af', f'apad=whole_dur={total_dur:.3f},atrim=0:{total_dur:.3f},lowpass=f=7000,volume=0.12',
                '-ar', '48000', '-ac', '2', str(sfx_tucked),
            ])
            shutil.copy2(sfx_tucked, stems_dir / 'sfx-tucked.wav')
            exported_stems['sfx'] = str(stems_dir / 'sfx-tucked.wav')
            idx_map['sfx'] = len(mix_inputs)
            mix_inputs.append(str(sfx_tucked))

        cmd = ['ffmpeg', '-y', '-i', str(vid_only)]
        for sp in mix_inputs:
            cmd += ['-i', sp]
        tags = ''.join(f'[{i + 1}:a]' for i in range(len(mix_inputs)))
        af = (
            f'{tags}amix=inputs={len(mix_inputs)}:duration=first:normalize=0,'
            f'loudnorm=I={lufs}:TP=-1.5:LRA=7,afade=t=out:st={fade_start:.2f}:d={fade_out}[aout]'
        )
        _run([
            *cmd, '-filter_complex', af,
            '-map', '0:v:0', '-map', '[aout]', '-c:v', 'copy',
            '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', str(out_mp4),
        ])
    elif isinstance(single_rel, str) and single_rel or isinstance(mu_rel, str) and mu_rel:
        chosen = single_rel if isinstance(single_rel, str) and single_rel else str(mu_rel)
        apath = _resolve_brand_asset(brand['_dir'], chosen)
        af = f'loudnorm=I={lufs}:TP=-1.5:LRA=7,afade=t=in:st=0:d={fade_in},afade=t=out:st={fade_start:.2f}:d={fade_out}'
        _run([
            'ffmpeg', '-y', '-i', str(vid_only), '-stream_loop', '-1', '-t', f'{total_dur:.2f}', '-i', str(apath),
            '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-af', af,
            '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', str(out_mp4),
        ])
    else:
        _run([
            'ffmpeg', '-y', '-i', str(vid_only), '-f', 'lavfi', '-t', f'{total_dur:.2f}', '-i', 'anullsrc=channel_layout=stereo:sample_rate=48000',
            '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', str(out_mp4),
        ])
    return exported_stems


def render_reel(brief_path: Path, brands_dir: Path | None = None, require_remotion: bool = False) -> dict:
    """Lint, render via Remotion (when available for code-motion modes) or FFmpeg+Pillow, mix normalized stems, and export cover + MP4."""
    brief_path = Path(brief_path).resolve()
    brief = json.loads(brief_path.read_text(encoding='utf-8-sig'))
    brand, brief, errors = validate_reel_brief(brief, base_dir=brief_path.parent, brands_dir=brands_dir)
    if errors:
        raise ValueError('Reel brief failed checks:\n- ' + '\n- '.join(errors))

    folder = brief_path.parent
    out_mp4 = _next_version(folder, REEL_VER, 'reel-v{}.mp4')
    out_cover = _next_version(folder, COVER_VER, 'cover-v{}.png')
    mode = brief.get('mode', 'footage-edit')
    outro_dur = float(brief.get('outro_duration', 2.0)) if brief.get('show_logo_outro', True) else 0.0
    total_dur = _planned_duration(brief)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        vid_only = tmp_dir / 'video_only.mp4'
        engine = 'ffmpeg'
        remotion_job_path: str | None = None

        use_remotion = mode in ('code-motion', 'copy-a-reference', 'story-short', 'hybrid')
        if use_remotion:
            job = _build_remotion_job(brand, brief, folder, vid_only)
            remotion_job_path = str(folder / 'remotion-job.json')
            has_node_renderer = (RENDERER / 'node_modules').is_dir() and bool(shutil.which('node'))
            if has_node_renderer:
                media_dir = Path(job['publicDir'])
                media_dir.mkdir()
                for name, (clip, src) in job['footage'].items():
                    clip_input, vf = _footage_input(brand, brief, clip, src)
                    (media_dir / name).mkdir()
                    _run(['ffmpeg', '-y', *clip_input, '-vf', f'{vf},tpad=stop=-1:stop_mode=clone,scale=out_color_matrix=bt601:out_range=full,format=yuvj420p',
                          '-frames:v', str(max(1, round(clip['duration'] * FPS))), '-an', '-q:v', '2', str(media_dir / name / '%d.jpg')])
                # Run from the renderer folder so its downloaded headless browser is reused.
                _run(['node', str(RENDERER / 'render-video.mjs'), remotion_job_path], cwd=RENDERER)
                engine = 'remotion'
            elif require_remotion or any(c.get('character') for c in brief['clips']):
                raise RuntimeError(f'Remotion node_modules not installed in {RENDERER}; run `cd {RENDERER} && npm install`.')
            else:
                engine = 'ffmpeg-fallback'

        if engine != 'remotion':
            part_files: list[Path] = []
            dark_bg = (brand.get('feed_theme') or {}).get('roles', {}).get('D') or brand.get('palette', {}).get('primary') or '#2B2B2B'
            for idx, clip in enumerate(brief['clips']):
                raw_src = (clip.get('source') or '').strip()
                dur = float(clip['duration'])
                ov_png = tmp_dir / f'ov_{idx}.png'
                _make_caption_overlay(brand, clip, ov_png)
                part_mp4 = tmp_dir / f'part_{idx}.mp4'

                if not raw_src:
                    _run([
                        'ffmpeg', '-y', '-f', 'lavfi', '-i', f'color=c={dark_bg}:s={OUT_W}x{OUT_H}:d={dur}:r={FPS}',
                        '-i', str(ov_png), '-filter_complex', '[0:v]format=yuv420p[base];[base][1:v]overlay=0:0:format=auto[v]',
                        '-map', '[v]', '-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', str(part_mp4),
                    ])
                else:
                    src = _resolve_brand_asset(brand['_dir'], raw_src)
                    if src.suffix.lower() in IMAGE_EXTS:
                        clip_input, base = _photo_input(clip, src, tmp_dir / f'photo_{idx}.png')
                    else:
                        clip_input, base = _footage_input(brand, brief, clip, src)
                    vf = f'[0:v]{base}[base];[base][1:v]overlay=0:0:format=auto[v]'
                    cmd = ['ffmpeg', '-y', *clip_input, '-i', str(ov_png)]
                    _run([
                        *cmd, '-filter_complex', vf, '-map', '[v]', '-an',
                        '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', str(part_mp4),
                    ])
                part_files.append(part_mp4)

            if brief.get('show_logo_outro', True):
                outro_png = tmp_dir / 'outro.png'
                _make_outro_image(brand, outro_png)
                outro_mp4 = tmp_dir / 'outro.mp4'
                _run([
                    'ffmpeg', '-y', '-loop', '1', '-t', str(outro_dur), '-i', str(outro_png),
                    '-vf', f'fps={FPS},format=yuv420p', '-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', str(outro_mp4),
                ])
                part_files.append(outro_mp4)

            concat_txt = tmp_dir / 'concat.txt'
            concat_txt.write_text('\n'.join(f"file '{p.as_posix()}'" for p in part_files) + '\n', encoding='utf-8')
            _run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', str(concat_txt), '-c', 'copy', str(vid_only)])

        exported_stems = _mux_audio_stems(brand, brief, vid_only, total_dur, tmp_dir, out_mp4, folder / 'stems')
        _render_grid_cover(brand, brief, _cover_frame(brand, brief, tmp_dir), out_cover)

    result: dict = {'video': str(out_mp4), 'cover': str(out_cover), 'duration': round(total_dur, 2), 'engine': engine}
    if remotion_job_path:
        result['remotion_job'] = remotion_job_path
    if exported_stems:
        result['stems'] = exported_stems
    return result


def check_reel_export(video_path: Path, review_sheet: Path | None = None) -> dict:
    """Validate 1080x1920 H.264/AAC specs and build safe-zone-review.jpg with Instagram UI guide masks."""
    video_path = Path(video_path).resolve()
    if not video_path.is_file():
        raise ValueError(f'Video not found: {video_path}')
    meta = probe_media(video_path)
    issues = []
    if (meta['width'], meta['height']) != (OUT_W, OUT_H):
        issues.append(f'Expected {OUT_W}x{OUT_H}, found {meta["width"]}x{meta["height"]}.')
    if meta['codec'] != 'h264':
        issues.append(f'Expected h264 video stream, found {meta["codec"]}.')
    brief_path = video_path.parent / 'reel-brief.json'
    if brief_path.is_file():
        planned = _planned_duration(json.loads(brief_path.read_text(encoding='utf-8-sig')))
        if abs(meta['duration'] - planned) > 0.2:
            issues.append(f'The brief plans {planned:.2f}s but the video is {meta["duration"]:.2f}s. Render it again.')
    if not meta['has_audio']:
        issues.append('Missing audio stream (Instagram prefers stereo AAC even for silent music beds).')

    sheet_path = review_sheet or (video_path.parent / 'safe-zone-review.jpg')
    dur = max(meta['duration'], 0.8)
    cols = 3
    tw, th, gap = 270, 480, 12
    sheet = Image.new('RGB', (20 + cols * (tw + gap), 60 + 2 * (th + gap)), (22, 22, 22))
    draw = ImageDraw.Draw(sheet)
    font = _load_brand_font(video_path.parent, 15, prefer_sans=True)
    draw.text((16, 14), f'{video_path.name} ({meta["width"]}x{meta["height"]}, {meta["duration"]}s) — Red/Amber = Instagram UI Safe-Zone Masks', fill=(240, 240, 240), font=font)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        for idx, frac in enumerate((0.05, 0.22, 0.42, 0.62, 0.80, 0.94)):
            ts = round(dur * frac, 2)
            raw_jpg = tmp_dir / f'r_{idx}.jpg'
            subprocess.run(['ffmpeg', '-y', '-ss', str(ts), '-i', str(video_path), '-frames:v', '1', '-q:v', '3', str(raw_jpg)], capture_output=True)
            if not raw_jpg.is_file():
                continue
            frame = ImageOps.fit(Image.open(raw_jpg).convert('RGBA'), (tw, th), Image.Resampling.LANCZOS)
            mask = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
            md = ImageDraw.Draw(mask)
            md.rectangle([0, 0, tw, int(th * 0.14)], fill=(220, 40, 40, 95))
            md.rectangle([0, int(th * 0.68), tw, th], fill=(220, 40, 40, 95))
            md.rectangle([int(tw * 0.88), int(th * 0.14), tw, int(th * 0.68)], fill=(235, 165, 30, 85))
            merged = Image.alpha_composite(frame, mask).convert('RGB')
            col, row = idx % cols, idx // cols
            x0 = 16 + col * (tw + gap)
            y0 = 48 + row * (th + gap)
            sheet.paste(merged, (x0, y0))
            draw.text((x0 + 6, y0 + 6), f'{ts:.1f}s', fill=(255, 255, 255), font=font)

    sheet.save(sheet_path, quality=90)
    return {'meta': meta, 'issues': issues, 'safe_zone_sheet': str(sheet_path)}


def new_reel(brand: dict, title: str, with_reference: bool = False) -> Path:
    """Create a tidy dateless Building/<reel-slug>/ folder using REG post_folders hygiene."""
    folder = new_post(brand, title)
    (folder / 'stems').mkdir(exist_ok=True)
    if with_reference:
        (folder / 'reference').mkdir(exist_ok=True)
    return folder


def approve_reel(brand: dict, slug: str) -> Path:
    """Promote newest reel-v*.mp4, cover-v*.png (+ slide-01.png for grid preview), and deliverables to Output/."""
    src = brand['_dir'] / 'Building' / slug
    target = brand['_dir'] / 'Output' / slug
    if not src.is_dir():
        raise ValueError(f'No reel folder at {src}.')
    if target.exists():
        raise ValueError(f'{target} already exists: approved reels are never overwritten.')

    vids = sorted(
        [(int(m.group(1)), p) for p in src.iterdir() if p.is_file() and (m := REEL_VER.match(p.name))],
        key=lambda x: x[0],
    )
    covers = sorted(
        [(int(m.group(1)), p) for p in src.iterdir() if p.is_file() and (m := COVER_VER.match(p.name))],
        key=lambda x: x[0],
    )
    if not vids or not covers:
        raise ValueError(f'{src} needs rendered reel-v*.mp4 and cover-v*.png before approval.')

    video, cover = vids[-1][1], covers[-1][1]
    if not (src / 'reel-brief.json').is_file():
        raise ValueError(f'{src} has no reel-brief.json.')
    brief = json.loads((src / 'reel-brief.json').read_text(encoding='utf-8-sig'))
    try:
        readable = probe_media(video)['duration'] > 0
    except RuntimeError:
        readable = False
    if not readable:
        raise ValueError(f'{video.name} cannot be read as a video. Render it again.')
    try:
        with Image.open(cover) as im:
            im.load()
    except OSError:
        raise ValueError(f'{cover.name} cannot be read as an image. Render it again.') from None
    if not (src / 'caption.txt').is_file():
        raise ValueError(f'{src} needs caption.txt before approval.')
    caption_errors = lint_caption((src / 'caption.txt').read_text(encoding='utf-8-sig'), brand,
                                  owner_supplied_amounts=brief.get('owner_supplied_amounts', []))
    if caption_errors:
        raise ValueError('caption.txt: ' + ' '.join(caption_errors))
    if _audio_paths(brief):
        failed = [f'{c["check"]}: {c["value"]} (needs {c["target"]})' for c in check_sound(str(video), write_json=False)['checks']
                  if c['hard'] and c['status'] == 'FAIL']
        if failed:
            raise ValueError(f'Sound check failed for {video.name}: ' + '; '.join(failed))

    target.mkdir(parents=True)
    shutil.copy2(video, target / 'reel.mp4')
    shutil.copy2(cover, target / 'cover.png')
    shutil.copy2(cover, target / 'slide-01.png')
    for extra in ('caption.txt', 'credits.md', 'sound-check.json'):
        if (src / extra).is_file():
            shutil.copy2(src / extra, target / extra)
    for srt in sorted(src.glob('*.srt')):
        shutil.copy2(srt, target / srt.name)
    entry = {
        'post': slug,
        'format': 'reel',
        'approved_on': date.today().isoformat(),
        'role': brief.get('feed_role'),
        'hex': (brief.get('cover') or {}).get('background'),
        'mode': brief.get('mode'),
    }
    if brief.get('video_style'):
        entry['video_style'] = brief['video_style']
    append_log(brand, entry)
    return target


def main():
    utf8_output()
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)

    nw = sub.add_parser('new', help='Create a tidy dateless Building/<reel-slug>/ folder under the brand.')
    nw.add_argument('brand')
    nw.add_argument('title')
    nw.add_argument('--reference', action='store_true', help='Also create a reference/ subfolder inside Building/<reel-slug>/')
    nw.add_argument('--brands-dir', type=Path)

    insp = sub.add_parser('inspect-footage', help='Probe local videos/audio and generate a contact sheet.')
    insp.add_argument('brand')
    insp.add_argument('--brands-dir', type=Path)

    chk = sub.add_parser('check-brief', help='Validate reel-brief.json against brand rules and copy lint.')
    chk.add_argument('brief', type=Path)
    chk.add_argument('--brands-dir', type=Path)

    rnd = sub.add_parser('render', help='Render 1080x1920 MP4 reel and 4:5 cover PNG locally.')
    rnd.add_argument('brief', type=Path)
    rnd.add_argument('--brands-dir', type=Path)

    exp = sub.add_parser('check-export', help='Check rendered MP4 specs and draw Instagram safe-zone review sheet.')
    exp.add_argument('video', type=Path)

    app = sub.add_parser('approve', help='Copy approved reel, cover, and caption to Output/ and log to feed-log.json.')
    app.add_argument('brand')
    app.add_argument('slug')
    app.add_argument('--brands-dir', type=Path)

    args = parser.parse_args()
    try:
        if args.command == 'new':
            brand = load_brand(args.brand, find_brands_dir(args.brands_dir))
            print(new_reel(brand, args.title, with_reference=args.reference))
        elif args.command == 'inspect-footage':
            brand = load_brand(args.brand, find_brands_dir(args.brands_dir))
            print(json.dumps(inspect_footage(brand), ensure_ascii=False, indent=2))
        elif args.command == 'check-brief':
            bpath = args.brief.resolve()
            data = json.loads(bpath.read_text(encoding='utf-8-sig'))
            _, _, errs = validate_reel_brief(data, base_dir=bpath.parent, brands_dir=args.brands_dir)
            if errs:
                parser.exit(2, '\n'.join(errs) + '\n')
            print('Reel brief passed all brand, copy, and asset checks.')
        elif args.command == 'render':
            print(json.dumps(render_reel(args.brief, brands_dir=args.brands_dir), ensure_ascii=False, indent=2))
        elif args.command == 'check-export':
            rep = check_reel_export(args.video)
            print(json.dumps(rep, ensure_ascii=False, indent=2))
            if rep['issues']:
                parser.exit(2, '\n'.join(rep['issues']) + '\n')
        elif args.command == 'approve':
            brand = load_brand(args.brand, find_brands_dir(args.brands_dir))
            print(approve_reel(brand, args.slug))
    except (BrandError, ValueError, RuntimeError) as error:
        parser.exit(2, f'{error}\n')


if __name__ == '__main__':
    main()
