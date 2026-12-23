"""One read-only Quick Look inspection. No Finder session or keyboard grab."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'quicklook'))
from backend import describe


def inspect(path, page):
    if not path.is_file():
        raise ValueError('Preview requires a regular file')
    result = dict(describe(str(path), page))
    result['modified'] = int(path.stat().st_mtime * 1000)
    if 'entries' in result:
        result['text'] = '\n'.join(item['name'] for item in result.pop('entries'))
    if len(result['text']) > 65536:
        result['text'] = result['text'][:65536] + '\n…'
    return result


if __name__ == '__main__':
    print(json.dumps(inspect(Path(sys.argv[1]), int(sys.argv[2]))))
