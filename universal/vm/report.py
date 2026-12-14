"""Report isolated guest checks. Never promotes a guest to desktop approval."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from image import IMAGES


def summarize(name, log):
    clean = re.sub(r'\x1b\[[0-9;]*[A-Za-z]', '', log.replace('\r', ''))
    result = {'target': name, 'desktop_approved': False}
    machine = re.search(r'^QI_VM_ACCEL=(\S+) QI_VM_CPU=(\S+) QI_VM_OPTIONS=(.*)$', clean, re.M)
    if machine:
        result['vm'] = dict(accel=machine[1], cpu=machine[2], boot_options=machine[3],
                            service_watchdogs_disabled='systemd.service_watchdogs=no' in machine[3].split())
    for key, pattern in {
            'id': r'^ID="?([^"\n]+)"?$',
            'system': r'^PRETTY_NAME="([^"\n]+)"$',
            'hyprland': r'^Hyprland ([^ ]+) built from ',
            'quickshell': r'^(?:noctalia-qs|quickshell|qs) ([^\n]+)',
            'exit': r'^QI_GUEST_EXIT=(\d+)$'}.items():
        match = re.search(pattern, clean, re.M | re.I)
        if match:
            result[key] = match[1]
    # Separate test invocations must never lend each other markers.
    valid = (result.get('id') == name and result.get('exit') == '0'
             and len(re.findall(r'^ID=', clean, re.M)) == 1
             and len(re.findall(r'^QI_GUEST_EXIT=', clean, re.M)) == 1
             and len(re.findall(r'^QI_GUEST_SUCCESS$', clean, re.M)) == 1)
    result['loader_passed'] = bool(valid
                                    and result.get('hyprland') and result.get('quickshell')
                                    and re.search('^QI_GUEST_SUCCESS$', clean, re.M))
    result['transactions_passed'] = bool(valid
                                         and re.search('^QI_TRANSACTION_SUCCESS$', clean, re.M)
                                         and re.search('^QI_GUEST_SUCCESS$', clean, re.M))
    if result['transactions_passed']:
        for key, marker in [('packages', 'PACKAGES'), ('pam', 'HOST_PAM'),
                            ('private_profiles', 'PRIVATE_PROFILES'),
                            ('low_space', 'SPACE'), ('resumed', 'RESUME')]:
            result[key] = bool(re.search(f'^QI_{marker}_SUCCESS$', clean, re.M))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('target', choices=IMAGES)
    parser.add_argument('log', type=Path)
    parser.add_argument('--transactions', action='store_true')
    parser.add_argument('--evidence', type=Path)
    args = parser.parse_args()
    result = summarize(args.target, args.log.read_text(errors='replace'))
    if args.evidence:
        key = 'transactions_passed' if args.transactions else 'loader_passed'
        if not result[key]:
            raise SystemExit('Guest verification failed')
        marker = b'QI_GUEST_EXIT=0'
        raw = args.log.read_bytes().split(marker, 1)[0]+marker
        scope = 'Read-only payload, version queries only'
        if args.transactions:
            packages = 'with' if result['packages'] else 'without'
            scope = (f'Two signed probe releases, guest loopback, CLI install {packages} host packages, '
                     'update, deliberate damage, repair, rollback and uninstall')
            if result['pam']:
                scope += ', guest PAM authentication'
            if result['private_profiles']:
                scope += ', two isolated profiles preserved'
            if result['low_space']:
                scope += ', low space rejection'
            if result['resumed']:
                scope += ', outage, corrupt download rejection and partial transfer resume'
        result.update(image=IMAGES[args.target], scope=scope,
                      serial_sha256_through_guest_exit=hashlib.sha256(raw).hexdigest())
        args.evidence.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(0 if result['transactions_passed' if args.transactions else 'loader_passed'] else 1)
