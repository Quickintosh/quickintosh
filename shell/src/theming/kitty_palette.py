"""Reload only Kitty processes using this session's private configuration."""
import os
from pathlib import Path
import signal


def reload_kitty(directory, processes=Path('/proc')):
    required = {b'KITTY_CONFIG_DIRECTORY=' + os.fsencode(directory)}
    if os.environ.get('WAYLAND_DISPLAY'):
        required.add(b'WAYLAND_DISPLAY=' + os.fsencode(os.environ['WAYLAND_DISPLAY']))
    count = 0
    for proc in processes.iterdir():
        if not proc.name.isdecimal():
            continue
        try:
            if proc.stat().st_uid != os.getuid() or (proc/'comm').read_text().strip() not in ('kitty', '.kitty-wrapped'):
                continue
            fd = os.pidfd_open(int(proc.name))
            try:
                if (proc/'exe').readlink().name not in ('kitty', '.kitty-wrapped'):
                    continue
                if not required.issubset((proc/'environ').read_bytes().split(b'\0')):
                    continue
                # Kitty handles USR1 through signalfd. Skip processes still
                # starting up, before they have installed a reload handler.
                masks = [int(line.split()[1], 16) for line in (proc/'status').read_text().splitlines()
                         if line.startswith(('SigBlk:', 'SigCgt:'))]
                if any(mask & (1 << (signal.SIGUSR1 - 1)) for mask in masks):
                    signal.pidfd_send_signal(fd, signal.SIGUSR1)
                    count += 1
            finally:
                os.close(fd)
        except (OSError, ValueError):
            continue
    return count
