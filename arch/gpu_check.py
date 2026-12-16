#!/usr/bin/env python3
"""Open every graphics card the way Hyprland does. Run it through the GPU wrapper."""
import ctypes
import os
import sys
from pathlib import Path

EGL_PLATFORM_GBM = 0x31D7
EGL_VENDOR = 0x3053


def vendor(gbm, egl, node):
    """EGL vendor serving a render node, or None if the card cannot start."""
    fd = os.open(node, os.O_RDWR | os.O_CLOEXEC)
    device = gbm.gbm_create_device(fd)
    if not device:
        return None
    display = egl.eglGetPlatformDisplay(EGL_PLATFORM_GBM, device, None)
    if not display or not egl.eglInitialize(display, None, None):
        return None
    return (egl.eglQueryString(display, EGL_VENDOR) or b'').decode(errors='replace')


def cards(libgbm):
    nodes = sorted(Path('/dev/dri').glob('renderD*'))
    if not nodes:
        return []
    pointer = ctypes.c_void_p
    gbm, egl = ctypes.CDLL(libgbm), ctypes.CDLL('libEGL.so.1')
    gbm.gbm_create_device.restype, gbm.gbm_create_device.argtypes = pointer, [ctypes.c_int]
    egl.eglGetPlatformDisplay.restype = pointer
    egl.eglGetPlatformDisplay.argtypes = [ctypes.c_uint, pointer, pointer]
    egl.eglInitialize.argtypes = [pointer, pointer, pointer]
    egl.eglQueryString.restype, egl.eglQueryString.argtypes = ctypes.c_char_p, [pointer, ctypes.c_int]
    result = []
    for node in nodes:
        driver = Path('/sys/class/drm', node.name, 'device/driver').resolve().name
        try:
            found = vendor(gbm, egl, node)
        except OSError as error:
            print(f'{node.name}: {error}', flush=True)
            found = None
        result.append(dict(node=node.name, driver=driver, vendor=found))
    return result


def problems(found):
    # Mesa can fall back to software on any card, so only a proprietary NVIDIA
    # card served by something else is certain to break the session.
    return [f"{card['node']}: the NVIDIA card got {card['vendor'] or 'no driver'} instead of the NVIDIA driver"
            for card in found if card['driver'] == 'nvidia' and card['vendor'] != 'NVIDIA']


def main(argv):
    found = cards(argv[0])
    for card in found:
        print(f"{card['node']}: {card['driver']} -> {card['vendor'] or 'unavailable'}", flush=True)
    failed = problems(found)
    for problem in failed:
        print(problem, flush=True)
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
