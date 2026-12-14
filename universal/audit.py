"""Inventory the exact shipping closure and bind redistribution reviews to trees."""
import argparse
import json
from pathlib import Path
import re

NOTICE = re.compile(r'(?:^|[._ -])(?:licen[cs]es?|notices?|copyrights?|copying|ofl|third[._ -]party)(?:[._ -]|$)', re.I)
ASSETS = {'fonts': {'.otf','.ttf','.ttc','.woff','.woff2','.otc'},
          'images': {'.svg','.png','.icns','.ico','.jpg','.jpeg','.webp','.gif'},
          'media': {'.wav','.mp3','.flac','.ogg','.mp4','.webm','.mov','.m4a'}}
CATEGORY = {ext:key for key, extensions in ASSETS.items() for ext in extensions}
FONT = re.compile(r'^(?:SF[- ](?:Pro|Mono)|AppleColorEmoji)', re.I)


def inventory(stage, components, reviews, overlay=None):
    for component in components:
        name, digest = component['name'], component['tree']
        base = stage
        if overlay and ((overlay/name).exists() or (overlay/name).is_symlink()):
            base = overlay
        directory = base/name
        if not directory.exists() and not directory.is_symlink():
            raise ValueError(f'Missing component {name}')
        notices = []
        flagged = []
        assets = {category:0 for category in ASSETS}
        for path in directory.rglob('*') if directory.is_dir() and not directory.is_symlink() else [directory]:
            relative = str(path.relative_to(base))
            if path.is_symlink() or not path.is_file():
                continue
            category = CATEGORY.get(path.suffix.lower())
            if category:
                assets[category] += 1
            if NOTICE.search(path.name):
                notices.append(relative)
            if FONT.match(path.name):
                flagged.append(relative)
        review = reviews.get(digest, {})
        approved = (review.get('component') == name and review.get('redistribution') is True
                    and all(isinstance(review.get(key), str) and review[key].strip()
                            for key in ('license', 'evidence', 'reviewer')))
        yield dict(component=name, tree=digest, notices=sorted(notices), assets=assets,
                   review={k:review[k] for k in ('license','evidence','reviewer')} if approved else None,
                   review_required=not approved, flagged_assets=sorted(flagged))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', type=Path)
    parser.add_argument('components', type=Path)
    parser.add_argument('--reviews', type=Path)
    parser.add_argument('--vm-overlay', type=Path, help='local pair.py output for changed VM components')
    parser.add_argument('--require-approval', action='store_true')
    args = parser.parse_args()
    reviewed = json.loads(args.reviews.read_text()) if args.reviews else {}
    if args.vm_overlay and args.require_approval:
        parser.error('Only a complete release stage can be approved')
    items = json.loads(args.components.read_text())
    if args.vm_overlay:
        items = items['components']
    report = list(inventory(args.stage, items, reviewed, args.vm_overlay))
    print(json.dumps(report, indent=2))
    pending = sum(item['review_required'] for item in report)
    if args.require_approval and (pending or not report):
        raise SystemExit(f'Redistribution review incomplete for {pending} components')


if __name__ == '__main__':
    main()
