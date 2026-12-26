"""Verify the reflected Qt interface and targets of the four glass fragment passes."""
import argparse
import json
from pathlib import Path
import re
import subprocess

from compare_shaders import manifest

PASSES = {
    'assets/shaders/' + name + '.frag.qsb' for name in (
        'splitglass', 'liquidglass/SplitLiquidGlass', 'liquidglass/WindowAlpha',
        'liquidglass/LiquidGlassBlur')
}


def interface(qsb, path):
    dump = subprocess.check_output([qsb, '--dump', path], text=True)
    info, _ = json.JSONDecoder().raw_decode(dump.split('Reflection info: ', 1)[1])
    targets = set(re.findall(r'^\s*Shader \d+: (.+?) \[Standard\]', dump, re.M))
    if not {'GLSL 100 es', 'GLSL 150', 'SPIR-V 100'} <= targets:
        raise ValueError(f'Missing Qt shader targets for {path}')
    # Internal block identifiers and fragment output names are not bound by QML.
    return {
        'stage': dump.splitlines()[0],
        'targets': sorted(targets),
        'inputs': info['inputs'],
        'outputs': [(out['location'], out['type']) for out in info['outputs']],
        'textures': info.get('combinedImageSamplers', []),
        'blocks': [{key: block[key] for key in ('binding', 'set', 'size', 'members')}
                   for block in info['uniformBlocks']],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--qsb', default='qsb')
    args = parser.parse_args()
    old, new = manifest(args.reference), manifest(args.candidate)
    if old.keys() != new.keys():
        raise SystemExit(f'Changed shader list: {sorted(old.keys() ^ new.keys())}')
    changed = {name for name in old if old[name] != new[name]}
    if changed != PASSES:
        raise SystemExit(f'Unexpected shader changes or missing updates: {sorted(changed ^ PASSES)}')
    for name in sorted(PASSES):
        before = interface(args.qsb, args.reference / name)
        after = interface(args.qsb, args.candidate / name)
        if before != after:
            raise SystemExit(f'{name}: mismatch in {[key for key in before if before[key] != after[key]]}')
        print(name, len(after['targets']), 'matching targets and identical interface')
    print(len(old) - len(changed), 'other shaders byte-identical')


if __name__ == '__main__':
    main()
