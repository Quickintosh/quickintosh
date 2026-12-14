"""Validate ordered desktop boot evidence from each guest-only serial port."""
import argparse
from pathlib import Path
import re

BOOT = re.compile(r'QI_BOOT_ID=([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})')
STEPS = {
    1: ['QI_PREVIOUS_INSTALLED', 'QI_HYPR_CONFIG_SUCCESS', 'QI_NOTIFICATION_REQUESTED',
        'QI_KITTY_MAPPED', 'QI_APP_PRESERVED_SUCCESS', 'QI_CONFIG_PRESERVED_SUCCESS',
        'QI_SETTINGS_UPDATED_SUCCESS'],
    2: ['QI_HYPR_CONFIG_SUCCESS', 'QI_UPDATED_BOOT=2'],
    3: ['QI_HYPR_CONFIG_SUCCESS', 'QI_UPDATED_BOOT=3'],
    4: ['QI_DAMAGE_DETECTED', 'QI_REPAIR_VERIFIED', 'QI_HYPR_CONFIG_SUCCESS', 'QI_REPAIR_SUCCESS'],
    5: ['QI_ROLLBACK_VERIFIED', 'QI_HYPR_CONFIG_SUCCESS', 'QI_ROLLBACK_SUCCESS'],
    6: ['QI_UNINSTALL_SUCCESS'],
}
EVENTS = {event for steps in STEPS.values() for event in steps} | {'QI_GUEST_SUCCESS'}


def verify(records, upgrade):
    count = 6 if upgrade else 3
    if len(records) != count:
        raise ValueError('Incomplete boot sequence')
    seen = set()
    for index, record in enumerate(records, 1):
        lines = record.splitlines()
        ids = [line for line in lines if line.startswith('QI_BOOT_ID=')]
        if len(ids) != 1 or not BOOT.fullmatch(ids[0]) or ids[0] in seen:
            raise ValueError(f'Invalid boot ID on boot {index}')
        seen.add(ids[0])
        if any(line.startswith(('QI_DIAGNOSTIC', 'QI_TEST_FAILED')) for line in lines):
            raise ValueError(f'Diagnostic or failed boot {index}')
        required = STEPS[index] if upgrade else ['QI_HYPR_CONFIG_SUCCESS']
        expected = [ids[0], *required]
        if index != 6:
            expected.append(f'QI_TTY_SUCCESS={index}')
        expected.extend(['QI_GUEST_SUCCESS', 'QI_GUEST_EXIT=0'])
        actual = [line for line in lines if line in EVENTS or line.startswith(
            ('QI_BOOT_ID=', 'QI_TTY_SUCCESS=', 'QI_UPDATED_BOOT=', 'QI_GUEST_EXIT='))]
        if actual != expected:
            raise ValueError(f'Unexpected desktop evidence on boot {index}: {actual}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('log')
    parser.add_argument('--upgrade', action='store_true')
    args = parser.parse_args()
    verify([Path(f'{args.log}.result-{i}').read_text(errors='replace')
            for i in range(1, 7 if args.upgrade else 4)], args.upgrade)
