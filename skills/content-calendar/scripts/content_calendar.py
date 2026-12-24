"""Content calendar planner for Monthly, Weekly, and Daily schedules using REG brand profiles."""

import argparse
from datetime import date, timedelta
import json
from pathlib import Path
import sys

SKILL = Path(__file__).resolve().parents[1]
REG_SCRIPTS = SKILL.parent / 'reg/scripts'
if not REG_SCRIPTS.is_dir():
    sys.exit(f'Install the reg skill next to content-calendar: {REG_SCRIPTS} was not found.')
if str(REG_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(REG_SCRIPTS))

from brand import BrandError, find_brands_dir, load_brand, load_industries, style_options, utf8_output
from calendar_slots import read_schedule, read_schedules, schedule_entries
from feed_preview import patterns_for
from feed_theme import next_role, palette_roles, read_log
from post_folders import SLIDE, new_post
from prepare_plan import load_catalogue
from render_code_slides import load_registry, template_ids

CADENCE_DEFAULTS = {
    'daily': {'days': 1, 'posts': 1},
    'weekly': {'days': 7, 'posts': 5},
    'monthly': {'days': 28, 'posts': 16},
}

INDUSTRY_FREQUENCY_GUIDE = {
    'cafe': {
        'weekly_posts': 5,
        'weekly_range': '4-6 feed days/week (up to 7 only with fresh real photos/Reels + daily Stories)',
        'monthly_posts': 20,
        'monthly_range': '18-24 feed posts / 28 days (~5 days/week)',
        'stories_note': '1-2 daily Stories recommended for specials & cafe vibe (tracked separately from grid frequency).',
        'rationale': 'Food and cafe discovery is visual and impulse-driven; 5 steady feed days/week builds meal recall without flooding followers.',
    },
    'saas': {
        'weekly_posts': 3,
        'weekly_range': '3-4 feed days/week (spaced Tue/Thu/Sat or Mon/Wed/Fri)',
        'monthly_posts': 12,
        'monthly_range': '12-16 feed posts / 28 days (~3-4 days/week)',
        'stories_note': 'Optional launch or behind-the-scenes Stories; depth carousels and Reels drive B2B saves.',
        'rationale': 'B2B software has a longer consideration cycle; 3 high-utility carousels/Reels per week prevent audience fatigue and keep reach higher per post.',
    },
    'gym': {
        'weekly_posts': 5,
        'weekly_range': '4-5 feed days/week + daily class/community Stories',
        'monthly_posts': 20,
        'monthly_range': '16-20 feed posts / 28 days (~4-5 days/week)',
        'stories_note': 'Daily Stories for schedule reminders, class energy, and member check-ins.',
        'rationale': 'Fitness audiences look for recurring routines and coaching motivation; 4-5 consistent days/week balances form carousels and energy Reels.',
    },
    'other': {
        'weekly_posts': 4,
        'weekly_range': '3-5 feed days/week (Buffer sweet spot for steady reach without quality drop)',
        'monthly_posts': 16,
        'monthly_range': '12-18 feed posts / 28 days (~3-4 days/week)',
        'stories_note': 'Light daily or behind-the-scenes Stories when active.',
        'rationale': '3-5 consistent posts/week avoids the inactivity penalty while preserving production quality across photos, carousels, and Reels.',
    },
}

DEFAULT_VISUAL_MIX_BY_INDUSTRY = {
    'cafe': 'alternating',
    'gym': 'alternating',
    'saas': 'graphic-led',
    'other': 'balanced',
}

REEL_STYLES_BY_INDUSTRY = {
    'cafe': ('clean-footage-cut', 'halftone-collage', 'editorial-poster', 'story-short'),
    'gym': ('clean-footage-cut', 'editorial-poster', 'color-block-explainer', 'two-tone-sting'),
    'saas': ('blur-whip-essay', 'dark-grid-morph', 'color-block-explainer', 'story-short'),
    'other': ('editorial-poster', 'clean-footage-cut', 'color-block-explainer', 'story-short'),
}

_VIDEO_EXTS = {'.mov', '.mp4', '.m4v', '.mkv', '.avi', '.webm'}

REEL_RESEARCH_FOCUS = {
    'cafe': 'Audit Research/media/ clips first; pair evening/pre-meal Reel hooks (0-2s pour, steam, dish reveal) with trending local cafe cuts & warm music cues.',
    'saas': 'Audit Research/media/ screen captures or plan code-motion/blur-whip essays; focus on 0-2s contrarian hook + workflow demo + story shorts.',
    'gym': 'Audit training footage in Research/media/; match morning/post-work discovery hours with crisp rhythm cuts, coaching cues, and visual before/after posture comparisons.',
    'other': 'Audit Research/media/ first; map customer problem hooks (0-2s), clean visual style rotation, and trend pacing to target market hours.',
}

VISUAL_MIX_CYCLES = {
    'alternating': ('graphic', 'original-photo'),
    'photo-heavy': ('original-photo', 'original-photo', 'graphic'),
    'balanced': ('graphic', 'graphic', 'original-photo'),
    'graphic-led': ('graphic', 'graphic', 'graphic', 'original-photo'),
    'graphic-only': ('graphic',),
}

INDUSTRY_RESEARCH_FOCUS = {
    'cafe': 'Research cafe/coffee shop & F&B Instagram benchmarks, cafe operating hours, meal/hangout decision windows, weather (hot vs cold items), and local holidays.',
    'saas': 'Research software/tech B2B Instagram benchmarks, customer timezones, workday breaks, and midweek launch/billing cycles.',
    'gym': 'Research fitness studio Instagram benchmarks, morning vs evening workout peaks, Monday reset habits, and class schedules.',
    'other': 'Research the brand vertical from CLIENT.md, local operating hours, audience routine, and niche holidays before setting dates/times.',
}

INDUSTRY_TIME_HINTS = {
    'cafe': {
        'carousel': '11:30 AM (pre-lunch swipe; verify local hours/market)',
        'single': '5:30 PM (pre-evening service; verify local hours/market)',
        'reel': '6:30 PM (evening reel discovery; verify local hours/market)',
    },
    'saas': {
        'carousel': '10:30 AM (mid-morning work break; verify audience TZ)',
        'single': '1:00 PM (midday scroll; verify audience TZ)',
        'reel': '11:30 AM (midday short video; verify audience TZ)',
    },
    'gym': {
        'carousel': '7:00 AM (morning routine window; verify audience TZ)',
        'single': '5:30 PM (post-work training window; verify audience TZ)',
        'reel': '7:30 AM (morning routine scroll; verify audience TZ)',
    },
    'other': {
        'carousel': 'Verify audience peak window in Research/',
        'single': 'Verify audience peak window in Research/',
        'reel': 'Verify audience peak window in Research/',
    },
}

CADENCE_CHOICES = [
    {'id': 'monthly', 'label': 'Monthly', 'description': '4-week content calendar (researched posts/month per brand: ~12 for SaaS, ~16 general, ~20 for cafe/gym; carousels, photos & optional Reels).'},
    {'id': 'weekly', 'label': 'Weekly', 'description': '7-day calendar (researched active days/week per brand: ~3 for SaaS, ~4 general, ~5 for cafe/gym) with research & ready briefs.'},
    {'id': 'daily', 'label': 'Daily', 'description': 'Single-day post or daily focus routed straight into a REG brief, Reel, or artwork.'},
]


def recommend_frequency(brand: dict) -> dict:
    """Return researched weekly/monthly posting cadence defaults for a brand (honoring brand.json overrides)."""
    industry = brand.get('industry', 'other')
    base = dict(INDUSTRY_FREQUENCY_GUIDE.get(industry, INDUSTRY_FREQUENCY_GUIDE['other']))
    custom = brand.get('posting_frequency') if isinstance(brand.get('posting_frequency'), dict) else {}
    wk = custom.get('weekly_posts')
    mo = custom.get('monthly_posts')
    source = 'industry-benchmark'
    if isinstance(wk, int) and not isinstance(wk, bool) and 1 <= wk <= 7 * MAX_POSTS_PER_DAY:
        base['weekly_posts'] = wk
        source = 'brand-profile'
    if isinstance(mo, int) and not isinstance(mo, bool) and 1 <= mo <= 28 * MAX_POSTS_PER_DAY:
        base['monthly_posts'] = mo
        source = 'brand-profile'
    return {
        'brand': brand['slug'],
        'industry': industry,
        'source': source,
        **base,
        'benchmark_basis': 'Buffer feed-frequency study (3-5/wk reach sweet spot) & Sprout Social industry cadence guides; refine via Research/ & Instagram Insights.',
    }


def _has_local_footage(brand: dict) -> bool:
    media = brand['_dir'] / 'Research/media'
    return media.is_dir() and any(p.is_file() and p.suffix.lower() in _VIDEO_EXTS for p in media.rglob('*'))


MAX_DAYS, MAX_POSTS_PER_DAY = 366, 3


def _pick_day_offsets(total_days: int, posts: int) -> list[int]:
    """Spread posts evenly across total_days, in date order."""
    if posts == 1:
        return [0]
    if posts >= total_days:
        return [i * total_days // posts for i in range(posts)]
    return [round(i * (total_days - 1) / (posts - 1)) for i in range(posts)]


def _rotate(items: list, k: int):
    """Item k of an endless rotation that moves on by one each round when the count is even.

    Formats alternate carousel, single, carousel ... so without that step an even number
    of topics would tie each topic to one format for good.
    """
    n = len(items)
    return items[(k + k // n) % n] if n % 2 == 0 else items[k % n]


def _posts_before(brand: dict, start: date) -> int:
    """How many posts earlier saved calendars hold, so a new one carries on the rotation."""
    return sum(len(schedule_entries(data)) for _, data in read_schedules(brand)
               if str(data.get('start_date') or '9999') < start.isoformat())


def _code_styles(brand: dict) -> dict[str, list[str]]:
    """Code-library styles that can make each format; a carousel needs one with content slides."""
    registry = load_registry()
    drawable = [i for i in registry if i in template_ids()]
    ordered = style_options(brand, drawable, load_industries())
    return {'single': ordered, 'carousel': [i for i in ordered if 'content' in registry[i]['roles']]}


def _projected_feed_slots(brand: dict, count: int, pattern: str | None = None) -> list[dict]:
    """Simulate consecutive feed_theme roles starting after Output/feed-log.json."""
    theme = brand.get('feed_theme')
    if not theme and not pattern:
        return [{'feed_role': None, 'feed_hex': None, 'effective_feed_role': None,
                 'recommended_background': None, 'avoid_full_canvas': False,
                 'feed_override': False} for _ in range(count)]

    effective_brand = dict(brand)
    if theme:
        effective_theme = dict(theme)
        if pattern:
            effective_theme['pattern'] = pattern
        raw_colours = effective_theme.get('colours')
        colour_count: int | None = raw_colours if isinstance(raw_colours, int) and not isinstance(raw_colours, bool) else None
    else:
        colour_count = 3
        effective_theme = {
            'platform': 'instagram',
            'colours': colour_count,
            'pattern': pattern,
            'roles': palette_roles(brand, colour_count),
            'accent_max_per_3': 1,
        }
    effective_brand['feed_theme'] = effective_theme

    roles_map = palette_roles(effective_brand, colour_count)
    avoid_set = {c.upper() for c in brand.get('palette', {}).get('avoid_full_canvas', [])}
    sim_log = list(read_log(brand))
    slots = []
    for _ in range(count):
        role = next_role(effective_brand, sim_log)
        hex_code = roles_map.get(role) if role else None
        is_avoid = bool(hex_code and hex_code.upper() in avoid_set)
        if is_avoid:
            eff_role = 'T'
            rec_bg = roles_map.get('L') or brand.get('palette', {}).get('primary')
        elif hex_code:
            eff_role = role
            rec_bg = hex_code
        else:
            eff_role = role
            fallback_key = 'S' if role in ('I', 'P', 'Z') else 'L'
            rec_bg = roles_map.get(fallback_key) or roles_map.get('L') or brand.get('palette', {}).get('primary')
        slots.append({
            'feed_role': role,
            'feed_hex': hex_code,
            'effective_feed_role': eff_role,
            'recommended_background': rec_bg,
            'avoid_full_canvas': is_avoid,
            'feed_override': is_avoid or bool(pattern and theme and pattern != theme.get('pattern')),
        })
        sim_log.append({'role': role, 'hex': hex_code})
    return slots


def grid_choices_for(brand: dict, colours: int | None = None) -> dict:
    """List valid Instagram grid patterns for this brand's colour count with its saved choice marked."""
    theme = brand.get('feed_theme') or {}
    raw_colours = theme.get('colours')
    saved_count = raw_colours if isinstance(raw_colours, int) and not isinstance(raw_colours, bool) else 3
    count: int = colours if colours is not None else saved_count
    current = theme.get('pattern')
    options = []
    for pat in patterns_for(count):
        options.append({
            'id': pat['id'],
            'name': pat['name'],
            'sturdiness': pat['sturdiness'],
            'rule': pat['rule'],
            'is_current': pat['id'] == current,
        })
    return {
        'brand': brand['slug'],
        'colours': count,
        'current_pattern': current,
        'question': 'Which Instagram grid pattern do you want to select?',
        'options': options,
    }


def build_schedule(
    brand: dict,
    cadence: str,
    start: date | None = None,
    posts: int | None = None,
    days: int | None = None,
    pattern: str | None = None,
    include_reels: bool = False,
    visual_mix: str | None = None,
) -> dict:
    """Build a structured Monthly, Weekly, or Daily calendar scaffold for a REG brand."""
    if cadence not in CADENCE_DEFAULTS:
        raise ValueError(f'Unknown cadence {cadence!r}; choose monthly, weekly or daily.')
    cfg = CADENCE_DEFAULTS[cadence]
    freq_guide = recommend_frequency(brand)
    total_days = cfg['days'] if days is None else days
    if not 1 <= total_days <= MAX_DAYS:
        raise ValueError(f'--days must be between 1 and {MAX_DAYS}, not {total_days}.')
    default_posts = (
        freq_guide['weekly_posts'] if cadence == 'weekly'
        else freq_guide['monthly_posts'] if cadence == 'monthly'
        else cfg['posts']
    )
    total_posts = min(default_posts, total_days) if posts is None else posts
    if total_posts < 1:
        raise ValueError(f'A calendar needs at least 1 post, not {total_posts}.')
    if total_posts > total_days * MAX_POSTS_PER_DAY:
        raise ValueError(f'{total_posts} posts in {total_days} day(s) is more than {MAX_POSTS_PER_DAY} posts a day. '
                         'Use fewer --posts or more --days.')
    start_date = start or date.today()

    pillars = brand.get('pillars') or ['Core Story', 'Product / Offer', 'How It Works', 'Community & Proof']
    catalogue_ids = [s['id'] for s in load_catalogue(brand)]
    styles = style_options(brand, catalogue_ids, load_industries()) or ['micro-doodle-photo']
    house_styles = [s for s in brand.get('house_styles', []) if s] or styles[:2]
    feed_slots = _projected_feed_slots(brand, total_posts, pattern=pattern)
    offsets = _pick_day_offsets(total_days, total_posts)
    industry = brand.get('industry', 'other')
    mix_mode = visual_mix or DEFAULT_VISUAL_MIX_BY_INDUSTRY.get(industry, 'balanced')
    if mix_mode not in VISUAL_MIX_CYCLES:
        raise ValueError(f'Unknown --visual-mix {mix_mode!r}; choose from {", ".join(VISUAL_MIX_CYCLES)}.')
    visual_cycle = VISUAL_MIX_CYCLES[mix_mode]
    time_hints = INDUSTRY_TIME_HINTS.get(industry, INDUSTRY_TIME_HINTS['other'])

    code_styles = _code_styles(brand)
    has_footage = _has_local_footage(brand) if include_reels else False
    reel_styles = list(REEL_STYLES_BY_INDUSTRY.get(industry, REEL_STYLES_BY_INDUSTRY['other']))
    before = _posts_before(brand, start_date)
    format_cycle = ('carousel', 'single', 'reel') if include_reels else ('carousel', 'single')
    planned = []
    for k, day_offset in enumerate(offsets, before):
        vtype = visual_cycle[k % len(visual_cycle)]
        r_style: str | None = None
        r_mode: str | None = None
        if include_reels and format_cycle[k % len(format_cycle)] == 'reel':
            fmt = 'reel'
            r_style = _rotate(reel_styles, k // len(format_cycle))
            if r_style == 'story-short':
                r_mode = 'story-short'
            elif r_style in ('clean-footage-cut', 'halftone-collage'):
                r_mode = 'footage-edit' if (has_footage and r_style == 'clean-footage-cut') else ('hybrid' if has_footage else 'code-motion')
            else:
                r_mode = 'code-motion'
            ig_style = f'reels:{r_style}'
            c_style = f'reels:{r_style} ({r_mode})'
            vtype = 'original-footage' if (has_footage and r_mode in ('footage-edit', 'hybrid')) else 'code-motion'
        else:
            vtype = _rotate(list(visual_cycle), k)
            fmt = format_cycle[k % len(format_cycle)]
            ig_style = _rotate(house_styles, k // len(format_cycle))
            c_style = _rotate(code_styles[fmt], k // len(format_cycle)) if code_styles[fmt] else None
        planned.append((day_offset, fmt, vtype, _rotate(pillars, k), ig_style, c_style, r_style, r_mode))
    # Two posts on one day go out carousel first: its suggested time is the earlier one.
    order_rank = {'carousel': 0, 'single': 1, 'reel': 2}
    planned.sort(key=lambda p: (p[0], order_rank.get(p[1], 9)))

    entries = []
    used_times = set()
    for idx, (day_offset, fmt, vtype, pillar, style, code_style, r_style, r_mode) in enumerate(planned):
        post_date = start_date + timedelta(days=day_offset)
        time = time_hints[fmt]
        if (day_offset, fmt) in used_times:
            time = f'Pick a later time (second {fmt} this day)'
        used_times.add((day_offset, fmt))
        canvas_label = '1080x1920 (9:16) + 1080x1350 cover' if fmt == 'reel' else '1080x1350 (4:5)'
        feed_data = dict(feed_slots[idx])
        if vtype == 'original-photo' and feed_data.get('feed_role'):
            feed_data['effective_feed_role'] = 'I'
            feed_data['feed_override'] = True
        row = {
            'slot': idx + 1,
            'date': post_date.isoformat(),
            'weekday': post_date.strftime('%A'),
            'suggested_time': time,
            'pillar': pillar,
            'format': fmt,
            'visual_type': vtype,
            'creative_freedom': (
                'Clean real photo (zero overlay text on cover; carousel slides 2+ may pair extra photos or minimal cards)'
                if vtype == 'original-photo' else
                'Tailor composition, framing, camera angle & type hierarchy to this brand & topic inside palette rules'
            ),
            'canvas': canvas_label,
            'suggested_style': style,
            'code_style': code_style,
            **feed_data,
        }
        if fmt == 'reel':
            row['video_style'] = r_style
            row['reel_mode'] = r_mode
        entries.append(row)

    format_mix = {
        'carousel': sum(1 for e in entries if e['format'] == 'carousel'),
        'single': sum(1 for e in entries if e['format'] == 'single'),
    }
    if include_reels:
        format_mix['reel'] = sum(1 for e in entries if e['format'] == 'reel')
    visual_breakdown = {
        'graphic': sum(1 for e in entries if e['visual_type'] == 'graphic'),
        'original-photo': sum(1 for e in entries if e['visual_type'] == 'original-photo'),
    }
    if include_reels:
        visual_breakdown['original-footage'] = sum(1 for e in entries if e['visual_type'] == 'original-footage')
        visual_breakdown['code-motion'] = sum(1 for e in entries if e['visual_type'] == 'code-motion')

    out_sched = {
        'brand': brand['slug'],
        'brand_name': brand['name'],
        'industry': industry,
        'timing_research_focus': INDUSTRY_RESEARCH_FOCUS.get(industry, INDUSTRY_RESEARCH_FOCUS['other']),
        'frequency_guide': freq_guide,
        'cadence': cadence,
        'start_date': start_date.isoformat(),
        'end_date': (start_date + timedelta(days=total_days - 1)).isoformat(),
        'total_posts': total_posts,
        'format_mix': format_mix,
        'visual_mix_mode': mix_mode,
        'visual_mix': visual_breakdown,
        'feed_pattern': pattern or (brand.get('feed_theme') or {}).get('pattern'),
        'entries': entries,
    }
    if include_reels:
        out_sched['reel_research_focus'] = REEL_RESEARCH_FOCUS.get(industry, REEL_RESEARCH_FOCUS['other'])
        out_sched['local_footage_detected'] = has_footage
    return out_sched


def _folder_cell(entry: dict) -> str:
    return f"`Building/{entry['post_folder']}/`" if entry.get('post_folder') else '-'


def format_markdown(schedule: dict) -> str:
    """Render a calendar scaffold dict as clean Markdown."""
    mix = schedule.get('format_mix') or {}
    mix_text = f"{mix.get('carousel', 0)} carousel(s), {mix.get('single', 0)} single(s)"
    if 'reel' in mix:
        mix_text += f", {mix['reel']} reel(s)"
    vmix = schedule.get('visual_mix') or {}
    vmix_text = ', '.join(f'{v} {k}' for k, v in vmix.items() if v)
    freq = schedule.get('frequency_guide') or {}
    lines = [
        f"# {schedule['brand_name']} — {schedule['cadence'].title()} Content Calendar",
        '',
        f"- **Range:** {schedule['start_date']} to {schedule['end_date']} ({schedule['total_posts']} posts)",
        f"- **Researched cadence (`{schedule.get('industry', 'other')}`, {freq.get('source', 'industry-benchmark')}):** {freq.get('weekly_range', '')} | {freq.get('monthly_range', '')}",
        f"- **Industry research focus (`{schedule.get('industry', 'other')}`):** {schedule.get('timing_research_focus', '')}",
        f"- **Format mix:** {mix_text}",
        f"- **Visual mix ({schedule.get('visual_mix_mode', 'alternating')}):** {vmix_text or 'mixed'}",
        f"- **Feed pattern:** {schedule['feed_pattern'] or 'none'}",
    ]
    if schedule.get('reel_research_focus'):
        lines.append(f"- **Reel research focus (`local_footage={schedule.get('local_footage_detected', False)}`):** {schedule['reel_research_focus']}")
    lines += [
        '',
        '| # | Date | Day | Time | Pillar | Format | Visual | Style (ImageGen) | Style (code) | Feed Role | Suggested Cover Bg | Post folder |',
        '|---|---|---|---|---|---|---|---|---|---|---|---|',
    ]
    for e in schedule['entries']:
        role_text = e['feed_role'] or '-'
        if e.get('visual_type') == 'original-photo' and e.get('feed_role'):
            role_text = f"I (clean photo; grid breath)"
        elif e['avoid_full_canvas']:
            role_text = f"{e['feed_role']} (use {e['effective_feed_role']} accent; avoid full {e['feed_hex']})"
        lines.append(
            f"| {e['slot']} | {e['date']} | {e['weekday']} | {e['suggested_time']} | {e['pillar']} | "
            f"{e['format']} | {e.get('visual_type', 'graphic')} | `{e['suggested_style']}` | `{e.get('code_style') or '-'}` | {role_text} | `{e['recommended_background'] or '-'}` | {_folder_cell(e)} |"
        )
    return '\n'.join(lines) + '\n'


def write_schedule_files(brand: dict, schedule: dict, replace: bool = False) -> tuple[Path, Path]:
    """Save <cadence>-content-calendar-<start>.md and <cadence>-schedule-<start>.json in Strategy/.

    A saved calendar may hold the owner's edits and linked posts, so it is only replaced on request.
    """
    strategy = brand['_dir'] / 'Strategy'
    strategy.mkdir(parents=True, exist_ok=True)
    cadence = schedule['cadence']
    start = schedule['start_date']
    md_path = strategy / f'{cadence}-content-calendar-{start}.md'
    json_path = strategy / f'{cadence}-schedule-{start}.json'
    existing = [p.name for p in (md_path, json_path) if p.exists()]
    if existing and not replace:
        raise ValueError(f'Already saved in {strategy}: {", ".join(existing)}. Nothing was changed. Edit those files, or add '
                         '--replace if the owner wants a new plan (edits and linked post folders in the old one are lost).')
    md_path.write_text(format_markdown(schedule), encoding='utf-8')
    json_path.write_text(json.dumps(schedule, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return md_path, json_path


def pick_schedule(brand: dict, schedule_path: Path | None = None) -> tuple[Path, dict]:
    """The given schedule file, or the brand's newest one (latest start date)."""
    if schedule_path is not None:
        return schedule_path, read_schedule(schedule_path)
    saved = read_schedules(brand)
    if not saved:
        raise ValueError(f'No *schedule*.json found in {brand["_dir"] / "Strategy"}. Run content_calendar.py schedule --write first.')
    return saved[-1]


def start_post(brand: dict, slot: int, title: str, schedule_path: Path | None = None) -> tuple[Path, dict]:
    """Make the Building/ folder for a calendar slot and link it in the schedule's JSON and Markdown."""
    path, data = pick_schedule(brand, schedule_path)
    entry = next((e for n, e in enumerate(schedule_entries(data), 1) if e.get('slot', n) == slot), None)
    if entry is None:
        raise ValueError(f'{path.name} has no slot {slot} (it has {len(schedule_entries(data))} posts).')
    if entry.get('post_folder'):
        raise ValueError(f'Slot {slot} in {path.name} already has Building/{entry["post_folder"]}/.')
    folder = new_post(brand, title)
    entry['post_folder'] = folder.name
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    md_path = path.with_name(path.name.replace('-schedule-', '-content-calendar-')).with_suffix('.md')
    if md_path.is_file():
        # Fill only the empty folder cell of this slot's row, so notes and edits stay.
        lines = md_path.read_text(encoding='utf-8').split('\n')
        for i, line in enumerate(lines):
            if line.startswith(f'| {slot} | {entry.get("date")} |') and line.rstrip().endswith('| - |'):
                lines[i] = line.rstrip()[:-len('- |')] + f'{_folder_cell(entry)} |'
        md_path.write_text('\n'.join(lines), encoding='utf-8')
    return folder, entry


def _unique_slide_count(folder: Path) -> int:
    """Count distinct slide numbers in Output/ or Building/, ignoring revision duplicates."""
    return len({m.group(1) for p in folder.iterdir() if p.is_file() and (m := SLIDE.match(p.name))})


def schedule_status(brand: dict, schedule_path: Path | None = None) -> dict:
    """Check Building/ and Output/ readiness for every entry in a brand's Strategy/*schedule*.json."""
    schedule_path, data = pick_schedule(brand, schedule_path)
    posts = schedule_entries(data)
    rows = []
    for entry in posts:
        slug = entry.get('post_folder') or entry.get('slug') or ''
        date_val = entry.get('scheduled_date') or entry.get('date') or ''
        out_dir = (brand['_dir'] / 'Output' / slug) if slug else None
        bld_dir = (brand['_dir'] / 'Building' / slug) if slug else None
        if entry.get('format') == 'reel':
            if out_dir and out_dir.is_dir():
                pngs = 1 if (out_dir / 'reel.mp4').is_file() else _unique_slide_count(out_dir)
                state = 'approved-in-output'
            elif bld_dir and bld_dir.is_dir():
                has_mp4 = any(bld_dir.glob('reel-v*.mp4')) or (bld_dir / 'reel.mp4').is_file()
                pngs = len(list(bld_dir.glob('reel-v*.mp4')))
                state = 'reel-ready' if has_mp4 else ('brief-ready' if (bld_dir / 'reel-brief.json').is_file() else 'needs-brief')
            else:
                pngs = 0
                state = 'unstarted'
        elif out_dir and out_dir.is_dir():
            pngs = _unique_slide_count(out_dir)
            state = 'approved-in-output'
        elif bld_dir and bld_dir.is_dir():
            pngs = _unique_slide_count(bld_dir)
            planned = entry.get('slides_planned') or (1 if entry.get('format') == 'single' else 4)
            if pngs:
                state = 'artwork-ready' if pngs >= planned else 'partial-artwork'
            else:
                state = 'brief-ready' if (bld_dir / 'brief.json').is_file() else 'needs-brief'
        else:
            pngs = 0
            state = 'unstarted'
        rows.append({
            'date': date_val,
            'weekday': entry.get('weekday', ''),
            'time': entry.get('scheduled_time_ist') or entry.get('suggested_time', ''),
            'post_folder': slug,
            'format': entry.get('format', ''),
            'pngs': pngs,
            'state': state,
        })
    return {'brand': brand['slug'], 'schedule_file': str(schedule_path), 'posts': rows}


def main():
    utf8_output()
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)

    sub.add_parser('cadence', help='Print the Monthly / Weekly / Daily selection prompt and options.')

    sched = sub.add_parser('schedule', help='Generate a Monthly, Weekly, or Daily calendar scaffold for a brand.')
    sched.add_argument('brand', help='Brand id, e.g. copper-kettle-cafe')
    sched.add_argument('--cadence', choices=('monthly', 'weekly', 'daily'), required=True)
    sched.add_argument('--start', type=date.fromisoformat, default=None, help='YYYY-MM-DD start date (default: today)')
    sched.add_argument('--posts', type=int, default=None, help='Override number of posts in window')
    sched.add_argument('--days', type=int, default=None, help='Override window length in days')
    sched.add_argument('--pattern', help='Override feed grid pattern id (run grids command to list choices)')
    sched.add_argument('--include-reels', action='store_true', help='Mix 9:16 Reels alongside carousels and single posts (via $reels)')
    sched.add_argument('--visual-mix', choices=tuple(VISUAL_MIX_CYCLES), help='Override original-photo vs graphic balance (default follows brand industry)')
    sched.add_argument('--write', action='store_true', help='Save Markdown and JSON schedules directly to BRANDS/<SLUG>/Strategy/')
    sched.add_argument('--replace', action='store_true', help='With --write: replace a calendar already saved for this start date')
    sched.add_argument('--brands-dir', type=Path)
    sched.add_argument('--json', action='store_true')

    post = sub.add_parser('new-post', help="Make a calendar slot's Building/ folder and link it in the schedule.")
    post.add_argument('brand', help='Brand id, e.g. copper-kettle-cafe')
    post.add_argument('slot', type=int, help='Slot number (# column in the calendar)')
    post.add_argument('title', help='Post title; becomes the folder name (no dates)')
    post.add_argument('--schedule', type=Path, help='Specific Strategy/*schedule*.json file (default: the newest)')
    post.add_argument('--brands-dir', type=Path)

    grids = sub.add_parser('grids', help='List selectable Instagram grid patterns for this brand.')
    grids.add_argument('brand', help='Brand id, e.g. copper-kettle-cafe')
    grids.add_argument('--colours', type=int, choices=(2, 3, 4))
    grids.add_argument('--brands-dir', type=Path)
    grids.add_argument('--json', action='store_true')

    freq_cmd = sub.add_parser('frequency', help='Show researched weekly & monthly posting frequency recommendation for this brand.')
    freq_cmd.add_argument('brand', help='Brand id, e.g. copper-kettle-cafe')
    freq_cmd.add_argument('--brands-dir', type=Path)
    freq_cmd.add_argument('--json', action='store_true')

    stat = sub.add_parser('status', help='Show Building/ and Output/ readiness for a brand schedule.')
    stat.add_argument('brand', help='Brand id, e.g. copper-kettle-cafe')
    stat.add_argument('--schedule', type=Path, help='Specific Strategy/*schedule*.json file')
    stat.add_argument('--brands-dir', type=Path)
    stat.add_argument('--json', action='store_true')

    args = parser.parse_args()
    if args.command == 'cadence':
        print(json.dumps({
            'question': 'Do you want Monthly, Weekly, or Daily content?',
            'options': CADENCE_CHOICES,
        }, ensure_ascii=False, indent=2))
        return

    try:
        brand = load_brand(args.brand, find_brands_dir(args.brands_dir))
    except BrandError as error:
        parser.exit(2, f'{error}\n')

    if args.command == 'grids':
        choices = grid_choices_for(brand, colours=args.colours)
        if args.json:
            print(json.dumps(choices, ensure_ascii=False, indent=2))
        else:
            print(choices['question'] + f" (for {choices['colours']} colours)\n")
            for opt in choices['options']:
                tag = ' [current]' if opt['is_current'] else ''
                print(f"- {opt['id']}{tag}: {opt['name']} (sturdiness: {opt['sturdiness']}) — {opt['rule']}")
        return

    if args.command == 'frequency':
        rec = recommend_frequency(brand)
        if args.json:
            print(json.dumps(rec, ensure_ascii=False, indent=2))
        else:
            print(f"# {brand['name']} — Researched Posting Frequency ({rec['industry']}, {rec['source']})\n")
            print(f"- Weekly default: {rec['weekly_posts']} posts/week ({rec['weekly_range']})")
            print(f"- Monthly default: {rec['monthly_posts']} posts / 28 days ({rec['monthly_range']})")
            print(f"- Rationale: {rec['rationale']}")
            print(f"- Stories: {rec['stories_note']}")
            print(f"- Basis: {rec['benchmark_basis']}")
        return

    if args.command == 'new-post':
        try:
            folder, entry = start_post(brand, args.slot, args.title, args.schedule)
        except ValueError as error:
            parser.exit(2, f'{error}\n')
        print(folder)
        if entry.get('feed_role'):
            print(f"feed_role: {entry['effective_feed_role']}, cover background: {entry['recommended_background']}")
        if entry.get('visual_type') == 'original-photo':
            print('Real photo cover, no style or text: set original_photo and image_source on slide 1 in brief.json, then run\n'
                  f'post_folders.py crop-photo {brand["slug"]} {folder.name} "<photo in the brand folder>"')
        return

    if args.command == 'status':
        try:
            report = schedule_status(brand, args.schedule)
        except ValueError as error:
            parser.exit(2, f'{error}\n')
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print(f"# {brand['name']} — Schedule Status ({Path(report['schedule_file']).name})\n")
            for r in report['posts']:
                unit = 'MP4s' if r['format'] == 'reel' else 'PNGs'
                print(f"- {r['date']} ({r['weekday']} {r['time']}): `{r['post_folder'] or '-'}` [{r['format']}] -> {r['state']} ({r['pngs']} {unit})")
        return

    try:
        result = build_schedule(
            brand, args.cadence, start=args.start, posts=args.posts, days=args.days,
            pattern=args.pattern, include_reels=args.include_reels, visual_mix=args.visual_mix,
        )
    except ValueError as error:
        parser.exit(2, f'{error}\n')
    if args.write:
        try:
            md_path, json_path = write_schedule_files(brand, result, replace=args.replace)
        except ValueError as error:
            parser.exit(2, f'{error}\n')
        print(f'Wrote {md_path}\nWrote {json_path}')
        if not args.json:
            return
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(format_markdown(result))


if __name__ == '__main__':
    main()
