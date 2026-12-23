"""Keep a logind idle inhibitor FD alive, without spawning a sleeping child.

The compositor's existing Wayland inhibitor controls display idle; this FD also
prevents logind's automatic idle action. Explicit user sleep/lock is not blocked.
Closing stdin or the worker process releases the descriptor automatically.
"""
import json
import os
import sys


class Inhibitor:
    def __init__(self, acquire=None):
        self.fd = None
        self.acquire = acquire or self.logind

    @staticmethod
    def logind():
        from gi.repository import Gio, GLib
        connection = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        result, descriptors = connection.call_with_unix_fd_list_sync(
            'org.freedesktop.login1', '/org/freedesktop/login1',
            'org.freedesktop.login1.Manager', 'Inhibit',
            GLib.Variant('(ssss)', ('idle', 'Quickintosh', 'User requested Stay Awake', 'block')),
            GLib.VariantType.new('(h)'), Gio.DBusCallFlags.NONE, 3000, None, None)
        if descriptors is None:
            raise RuntimeError('No inhibitor descriptor')
        return descriptors.get(result.unpack()[0])

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None

    def handle(self, event):
        action = event.get('action')
        if action == 'disable':
            self.close()
        elif action == 'enable':
            if self.fd is None:
                try:
                    self.fd = self.acquire()
                    if not isinstance(self.fd, int) or self.fd < 0:
                        self.fd = None
                        raise RuntimeError('Invalid descriptor')
                except Exception:
                    # Never forward system-bus exception text or private details.
                    return dict(type='inhibit', active=False, error='unavailable')
        else:
            raise ValueError('Unknown inhibition action')
        return dict(type='inhibit', active=self.fd is not None, error='')


def main():
    owner = Inhibitor()
    try:
        print(json.dumps(dict(type='ready')), flush=True)
        for line in sys.stdin:
            try:
                if len(line) > 4096:
                    raise ValueError('Oversized request')
                result = owner.handle(json.loads(line))
            except (ValueError, TypeError, AttributeError):
                result = dict(type='inhibit', active=owner.fd is not None, error='invalid-request')
            print(json.dumps(result), flush=True)
    finally:
        owner.close()


if __name__ == '__main__':
    main()
