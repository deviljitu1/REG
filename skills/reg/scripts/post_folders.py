"""Keep each brand's post work tidy: Building/ while making, Output/ once approved.

new:     python post_folders.py new <brand> "<post title>"
approve: python post_folders.py approve <brand> <post-name>   (only after the owner approves)

Inside Building/<post>/ versions are named slide-01-v1.png, slide-01-v2.png ...;
approve copies the newest version of each slide (as slide-01.png ...) and
caption.txt to Output/<post>/. Folder names never carry dates.
"""

import argparse
from datetime import date
import json
from pathlib import Path
import re
import shutil

from brand import BrandError, find_brands_dir, load_brand, slugify, utf8_output
from feed_theme import append_log

SLIDE = re.compile(r'^slide-(\d{2})(?:-v(\d+))?\.png$', re.IGNORECASE)


def new_post(brand: dict, title: str) -> Path:
    base = slugify(title)
    if not base:
        raise ValueError('Give the post a title with letters or numbers.')
    folder = brand['_dir']
    name, n = base, 1
    while (folder / 'Building' / name).exists() or (folder / 'Output' / name).exists():
        n += 1
        name = f'{base}-{n}'
    path = folder / 'Building' / name
    path.mkdir(parents=True)
    return path


def approve_post(brand: dict, post_name: str) -> Path:
    if not post_name or Path(post_name).name != post_name or post_name in ('.', '..'):
        raise ValueError(f'"{post_name}" is not a post folder name.')
    source = brand['_dir'] / 'Building' / post_name
    target = brand['_dir'] / 'Output' / post_name
    if not source.is_dir():
        raise ValueError(f'No post folder at {source}.')
    if target.exists():
        raise ValueError(f'{target} already exists: approved posts are never overwritten.')
    plan = {}
    if (source / 'plan.json').is_file():
        try:
            plan = json.loads((source / 'plan.json').read_text(encoding='utf-8-sig'))
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ValueError(f'{source / "plan.json"} cannot be read ({error}); fix or re-make the plan first.') from None
    newest: dict[str, tuple[int, Path]] = {}
    for path in source.iterdir():
        match = SLIDE.match(path.name)
        if match and path.is_file():
            number, version = match.group(1), int(match.group(2) or 0)
            if number not in newest or version > newest[number][0]:
                newest[number] = (version, path)
    if not newest:
        raise ValueError(f'{source} has no slides (slide-01-v1.png ...) to approve.')
    target.mkdir(parents=True)
    for number, (_, path) in sorted(newest.items()):
        shutil.copy2(path, target / f'slide-{number}.png')
    if (source / 'caption.txt').is_file():
        shutil.copy2(source / 'caption.txt', target / 'caption.txt')
    append_log(brand, {
        'post': post_name,
        'approved_on': date.today().isoformat(),
        'role': plan.get('feed_role'),
        'hex': plan.get('feed_hex'),
        'style_id': plan.get('style_id'),
    })
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('new', 'approve'))
    parser.add_argument('brand')
    parser.add_argument('name', help='post title (new) or post folder name (approve)')
    parser.add_argument('--brands-dir', type=Path)
    args = parser.parse_args()
    utf8_output()
    try:
        brand = load_brand(args.brand, find_brands_dir(args.brands_dir))
        path = new_post(brand, args.name) if args.command == 'new' else approve_post(brand, args.name)
    except (BrandError, ValueError, OSError) as error:
        parser.exit(2, f'{error}\n')
    print(path)


if __name__ == '__main__':
    main()
