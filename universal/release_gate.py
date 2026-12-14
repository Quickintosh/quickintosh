"""Check the matrix against the exact candidate before a signing job can run."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from vm.image import IMAGES

# Keep the complete graphical run separate from the faster installer probes.
CHECKS = ('CLEAN_INSTALL OTHER_DESKTOP INSTALL_PACKAGES TWO_USERS RESUME LOW_SPACE '
          'MESA TTY DISPLAY_MANAGER SINGLE_SHELL DOCK GLASS ISLAND MENUS FINDER '
          'QUICK_LOOK SHORTCUTS APPLICATIONS AUDIO CAPTURE SCREEN_SHARE LOCK_UNLOCK '
          'DISCORD SPOTIFY RESTORE_DESKTOP NOTIFICATION_OPEN SETTINGS_UPDATED '
          'APP_PRESERVED CONFIG_PRESERVED COMPOSITOR_RELOGIN ROLLBACK REPAIR '
          'UNINSTALL MIGRATION').split()


def check_guest(target, record, digest, version, bundle):
    image = IMAGES[target]
    expected = image.get('sha512') or image['sha256']
    lines = record.replace('\r', '').splitlines()
    def require(value):
        if lines.count(value) != 1:
            raise ValueError(f'{target}: expected exactly one {value}')
    require('QI_TARGET='+target)
    require('QI_IMAGE='+expected)
    require('QI_CANDIDATE_SHA256='+digest)
    require('QI_VERSION='+version)
    require('QI_BUNDLE='+bundle)
    require('QI_STORE='+('native-nixos' if target == 'nixos' else 'absent'))
    if target == 'nixos':
        require('QI_DECLARATIVE_MODULE_SUCCESS')
    for name in CHECKS:
        require('QI_'+name+'_SUCCESS')
    boots = [line[11:] for line in lines if line.startswith('QI_BOOT_ID=')]
    if len(set(boots)) < 3 or any(not re.fullmatch('[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', b) for b in boots):
        raise ValueError(f'{target}: missing distinct boots')
    exits = [line for line in lines if line.startswith('QI_GUEST_EXIT=')]
    diagnostic = ('systemd.service_watchdogs=no', 'QI_VM_ICOUNT=', 'QI_DIAGNOSTIC_RETRY')
    if exits != ['QI_GUEST_EXIT=0']*len(boots) or any(flag in record for flag in diagnostic):
        raise ValueError(f'{target}: failed or diagnostic run')
    check_metrics(lines)
    require('QI_LIFECYCLE_SUCCESS')


def check_metrics(lines):
    gpu = 'GPU_BUSY_PERCENT'
    if 'QI_GPU_BUSY_UNAVAILABLE' in lines:
        workers = [line for line in lines if line.startswith('QI_LLVMPIPE_WORKERS=')]
        if (lines.count('QI_RENDERER=virgl-llvmpipe') != 1
                or lines.count('QI_GPU_BUSY_UNAVAILABLE') != 1
                or any(line.startswith('QI_GPU_BUSY_PERCENT=') for line in lines)
                or len(workers) != 1 or not re.fullmatch(r'QI_LLVMPIPE_WORKERS=[1-9][0-9]*', workers[0])):
            raise ValueError('Missing Mesa software renderer evidence')
        gpu = 'LLVMPIPE_WORKER_CPU_PERCENT'
    for field in ['STARTUP_MS', 'IDLE_CPU_PERCENT', 'IDLE_RAM_MIB', gpu]:
        values = [line.split('=',1)[1] for line in lines if line.startswith('QI_'+field+'=')]
        if len(values) != 1 or not re.fullmatch(r'\d+(?:\.\d+)?', values[0]):
            raise ValueError(f'missing {field}')
        value = float(values[0])
        if (field.endswith('PERCENT') and value > 100) or (not field.endswith('PERCENT') and not 0 < value < float('inf')):
            raise ValueError(f'invalid {field}')


def check(payload, inventory, evidence, commit):
    data = json.loads(payload)
    if not re.fullmatch('[a-f0-9]{40}', commit) or data.get('commit') != commit:
        raise ValueError('Wrong source commit')
    required = {(item['name'], item['tree']) for item in data['components']}
    reviewed = {(item['component'], item['tree']) for item in inventory
                if item.get('review_required') is False}
    if not required or required != reviewed or len(inventory) != len(required):
        raise ValueError('Incomplete license inventory')
    digest = hashlib.sha256(payload).hexdigest()
    result = {}
    for target in IMAGES:
        log = (evidence/(target+'.log')).read_bytes()
        check_guest(target, log.decode(errors='replace'), digest, data['version'], data['bundle'])
        result[target] = hashlib.sha256(log).hexdigest()
    return dict(commit=commit, candidate=digest, serial_logs=result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('payload', type=Path)
    parser.add_argument('inventory', type=Path)
    parser.add_argument('evidence', type=Path)
    parser.add_argument('commit')
    args = parser.parse_args()
    print(json.dumps(check(args.payload.read_bytes(), json.loads(args.inventory.read_text()),
                           args.evidence, args.commit), indent=2))
