"""Regression for BKL-050 priority-page descriptions in a built Pages artifact."""
import argparse
import importlib.util
from pathlib import Path

SPEC = importlib.util.spec_from_file_location('bkl050_static', Path(__file__).with_name('audit-bkl050-static.py'))
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', type=Path, default=Path('site'))
    args = parser.parse_args()
    descriptions = {}
    for name in ('index.html', 'status/index.html', 'analytics/index.html', 'roadmap/index.html'):
        page = module.Page()
        page.feed((args.site / name).read_text(encoding='utf-8'))
        assert page.description.strip(), f'Missing description: {name}'
        descriptions[name] = page.description
    assert len(set(descriptions.values())) == len(descriptions), 'Priority descriptions must be distinct'
    for name, description in descriptions.items():
        print(f'{name}: {description}')
    print('PASS: four distinct priority-page descriptions')


if __name__ == '__main__':
    main()
