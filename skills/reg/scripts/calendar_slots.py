"""Read a brand's saved content calendars (Strategy/*schedule*.json, made by the content-calendar skill).

A calendar gives each post its feed role ahead of time, so a whole week can be
prepared before any of it is approved. A post belongs to a calendar slot when
that slot's post_folder is its folder name in Building/.
"""

import json
from pathlib import Path
import re


def schedule_entries(data: dict) -> list[dict]:
    return data.get('posts') or data.get('entries') or []


def read_schedule(path: Path) -> dict:
    """One schedule file as a dict; ValueError names the file when it can't be used."""
    try:
        data = json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError) as error:
        raise ValueError(f'{path} cannot be read as a schedule ({error}).') from None
    if not isinstance(data, dict) or not all(isinstance(e, dict) for e in schedule_entries(data)):
        raise ValueError(f'{path} is not a schedule: expected {{"start_date": ..., "entries": [...]}}.')
    return data


def read_schedules(brand: dict) -> list[tuple[Path, dict]]:
    """Every saved schedule, oldest first: by start date, then by when the file was saved."""
    found = []
    for path in (brand['_dir'] / 'Strategy').glob('*schedule*.json'):
        data = read_schedule(path)
        in_name = re.search(r'\d{4}-\d{2}-\d{2}', path.name)
        start = str(data.get('start_date') or (in_name.group() if in_name else ''))
        found.append((start, path.stat().st_mtime_ns, path.name, path, data))
    return [(path, data) for *_, path, data in sorted(found, key=lambda item: item[:3])]


def slot_for_post(brand: dict, post_dir: Path | None) -> dict | None:
    """The calendar entry for a post folder in this brand's Building/, with its file and pattern; else None."""
    if post_dir is None or post_dir.resolve().parent != (brand['_dir'] / 'Building').resolve():
        return None
    name = post_dir.resolve().name
    for path, data in reversed(read_schedules(brand)):
        for entry in schedule_entries(data):
            if (entry.get('post_folder') or entry.get('slug')) == name:
                return {**entry, '_schedule': path.name, '_pattern': data.get('feed_pattern')}
    return None
