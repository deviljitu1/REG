"""Promote a validated reverse-engineered style spec into a REG style catalogue.

Without --brand: appends a clean-room entry to the shared references/styles.json
(and records provenance in references/sources.json).
With --brand: appends it to that brand's Brand/styles.json; the reference image
must sit in the brand's Brand/style-library/. Raw screenshots are never changed.
"""

import argparse
import json
from pathlib import Path

from brand import BrandError, find_brands_dir, load_brand, utf8_output
from prepare_plan import REPO, SKILL, _validate_style_spec

DEFAULT_STYLES_PATH = SKILL / 'references/styles.json'
DEFAULT_SOURCES_PATH = SKILL / 'references/sources.json'
DEFAULT_SCHEMA_PATH = SKILL / 'references/brief-schema.json'


def _to_repo_relative(path: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(REPO.resolve()).as_posix()
    except ValueError:
        return resolved.as_posix()


def promote_style(
    spec_path: Path,
    styles_path: Path = DEFAULT_STYLES_PATH,
    sources_path: Path | None = DEFAULT_SOURCES_PATH,
    schema_path: Path | None = DEFAULT_SCHEMA_PATH,
    brand: dict | None = None,
) -> dict:
    """Validate a reverse-engineered style-spec JSON and add it to a style catalogue."""
    spec_path = Path(spec_path)
    raw_spec = json.loads(spec_path.read_text(encoding='utf-8-sig'))
    spec, ref_path = _validate_style_spec(raw_spec, base_dir=spec_path.resolve().parent)

    if brand is not None:
        shared = json.loads(DEFAULT_STYLES_PATH.read_text(encoding='utf-8-sig'))
        if spec['id'] in {item['id'] for item in shared.get('styles', [])}:
            raise ValueError(f'Style id "{spec["id"]}" is a shared REG style; give the brand style its own id.')
        library = (brand['_dir'] / 'Brand/style-library').resolve()
        if not ref_path.resolve().is_relative_to(library):
            raise ValueError(f'Put the reference image in {library} before registering it for this brand.')
        styles_path = brand['_dir'] / 'Brand/styles.json'
        sources_path = schema_path = None
        rel_ref = ref_path.resolve().relative_to(brand['_dir'].resolve()).as_posix()
        spec_file = spec_path.resolve()
        try:
            spec_file_value = spec_file.relative_to(brand['_dir'].resolve()).as_posix()
        except ValueError:
            spec_file_value = spec_file.as_posix()
    else:
        rel_ref = _to_repo_relative(ref_path)
        spec_file_value = _to_repo_relative(spec_path)

    styles_data = (json.loads(styles_path.read_text(encoding='utf-8-sig'))
                   if styles_path.is_file() else {'version': 1, 'styles': []})
    existing_ids = {item['id'] for item in styles_data.get('styles', [])}
    if spec['id'] in existing_ids:
        raise ValueError(f'Style id "{spec["id"]}" already exists in {styles_path.name}.')

    entry = {
        'id': spec['id'],
        'name': spec['name'],
        'reference_file': rel_ref,
        'image_policy': spec['image_policy'],
        'image_kinds': spec.get('image_kinds') or ['content-specific original imagery'],
        'composition': spec['composition'],
        'prompt_dna': spec['prompt_dna'],
        'do_not_copy': spec['do_not_copy'],
        'palette_examples': spec['palette']['examples'],
    }
    # Keep the inspected design system when promoting; it must survive saved-style reuse.
    for key in ('typography', 'observed_evidence', 'reference_scope', 'reference_panels',
                'carousel_system', 'adaptation_notes', 'output_palette'):
        if key in spec:
            entry[key] = spec[key]
    entry['style_spec_file'] = spec_file_value
    styles_data.setdefault('styles', []).append(entry)
    styles_path.write_text(json.dumps(styles_data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    if sources_path is not None and sources_path.is_file():
        sources_data = json.loads(sources_path.read_text(encoding='utf-8-sig'))
        screenshots = sources_data.setdefault('screenshots', [])
        if not any(item.get('id') == spec['id'] for item in screenshots):
            screenshots.append({
                'id': spec['id'],
                'file': rel_ref,
                'inspection': spec['source'].get('inspection_status', 'reverse-engineered and visually inspected'),
                'use': 'reference treatment only',
            })
            sources_path.write_text(json.dumps(sources_data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    if schema_path is not None and schema_path.is_file():
        schema_data = json.loads(schema_path.read_text(encoding='utf-8-sig'))
        enum_list = schema_data.get('properties', {}).get('style_id', {}).get('enum')
        if isinstance(enum_list, list) and spec['id'] not in enum_list:
            enum_list.append(spec['id'])
            schema_path.write_text(json.dumps(schema_data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    return entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('spec', type=Path, help='Path to completed reverse-engineered style-spec JSON.')
    parser.add_argument('--brand', help='Brand id: save into BRANDS/<SLUG>/Brand/styles.json instead of the shared catalogue.')
    parser.add_argument('--brands-dir', type=Path)
    args = parser.parse_args()
    utf8_output()
    try:
        brand = load_brand(args.brand, find_brands_dir(args.brands_dir)) if args.brand else None
        entry = promote_style(args.spec, brand=brand)
    except (ValueError, TypeError, FileNotFoundError, BrandError) as error:
        parser.error(str(error))
    target = brand['_dir'] / 'Brand/styles.json' if brand else DEFAULT_STYLES_PATH
    print(f'Catalogued style "{entry["id"]}" into {target}.')


if __name__ == '__main__':
    main()
