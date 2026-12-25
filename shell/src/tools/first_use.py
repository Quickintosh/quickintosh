"""Libraries that load when they are first used.

A worker waits for requests most of the time. Pillow takes 9 MB of it and the
D-Bus bindings 14 MB, for actions that many sessions never ask for.
"""
import importlib


class FirstUse:
    def __init__(self, load):
        self._load = load

    def __getattr__(self, name):
        value = getattr(self._load(), name)
        setattr(self, name, value)
        return value


def pillow(module):
    return FirstUse(lambda: importlib.import_module('PIL.' + module))


def bindings(module):
    def load():
        import gi
        gi.require_version(module, '2.0')
        return importlib.import_module('gi.repository.' + module)
    return FirstUse(load)
