"""Settings adapter for the Quickintosh generation updater."""
import importlib.util
from pathlib import Path
import subprocess
import sys

TOOL = Path('@@updateTool@@')
if str(TOOL).startswith('@'):
    TOOL = Path(__file__).resolve().parents[3] / 'arch/update.py'
spec = importlib.util.spec_from_file_location('quickintosh_updates', TOOL)
updater = importlib.util.module_from_spec(spec)
spec.loader.exec_module(updater)


def status():
    try:
        return updater.status()
    except RuntimeError as error:
        return dict(provider='quickintosh', supported=False, error=str(error), phase='unavailable', pending={})


def check(cached=None):
    return updater.check(True)


def start(action):
    if action not in ('install', 'download', 'apply'):
        raise ValueError('Unknown Quickintosh update action.')
    subprocess.run([sys.executable, '-I', str(TOOL), 'launch', action], check=True, capture_output=True, text=True)
    return dict(started=True)


def configure(enabled):
    if not isinstance(enabled, bool):
        raise ValueError('Automatic downloads must be on or off.')
    updater.write(updater.UPDATES / 'preferences.json', dict(autoDownload=enabled))
    return status()


if __name__ == '__main__':
    raise SystemExit(updater.main(['launch', 'install']))
