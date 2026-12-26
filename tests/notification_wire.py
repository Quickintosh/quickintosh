"""A notification sender that can put anything on the wire, for tests on a private bus."""
import os
import re
import socket
import struct
import time

IMAGE = '(iiibiiay)'


class Image:
    """The image-data hint, with fields that need not agree with each other."""
    signature = IMAGE

    def __init__(self, width, height, data, rowstride=None, alpha=True, bits=8, channels=None):
        channels = channels or (4 if alpha else 3)
        self.fields = (width, height, width*channels if rowstride is None else rowstride, alpha, bits, channels, data)

    def write(self, out):
        width, height, rowstride, alpha, bits, channels, data = self.fields
        out.pad(8)
        for value in (width, height, rowstride, int(alpha), bits, channels):
            out.raw(struct.pack('<i', value))
        out.raw(struct.pack('<I', len(data))+data)


class Pair:
    """A structure of the wrong shape."""
    signature = '(ii)'

    def write(self, out):
        out.pad(8)
        out.raw(struct.pack('<ii', 1, 2))


class Buffer:
    def __init__(self):
        self.data = bytearray()

    def pad(self, size):
        self.data += bytes(-len(self.data) % size)

    def raw(self, data):
        self.data += data

    def uint(self, value):
        self.pad(4)
        self.raw(struct.pack('<I', value))

    def string(self, value):
        value = value.encode()
        self.uint(len(value))
        self.raw(value+b'\0')

    def signature(self, value):
        self.raw(bytes([len(value)])+value.encode()+b'\0')

    def array(self, align, write):
        self.uint(0)
        length = len(self.data)-4
        self.pad(align)
        start = len(self.data)
        write()
        struct.pack_into('<I', self.data, length, len(self.data)-start)

    def variant(self, value):
        if isinstance(value, bool):
            self.signature('b'), self.uint(int(value))
        elif isinstance(value, int):
            self.signature('y'), self.raw(bytes([value]))
        elif isinstance(value, str):
            self.signature('s'), self.string(value)
        else:
            self.signature(value.signature), value.write(self)


class Sender:
    def __init__(self, address):
        path = re.search(r'unix:path=([^,;]+)', address)[1]
        self.socket = socket.socket(socket.AF_UNIX)
        self.socket.settimeout(10)
        self.socket.connect(path)
        self.stream = self.socket.makefile('rb')
        self.serial = 0
        self.socket.sendall(b'\0AUTH EXTERNAL '+str(os.getuid()).encode().hex().encode()+b'\r\n')
        assert self.stream.readline().startswith(b'OK')
        self.socket.sendall(b'BEGIN\r\n')
        self.call('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'Hello')

    def close(self):
        self.stream.close()
        self.socket.close()

    def send(self, destination, path, interface, member, signature='', body=b''):
        self.serial += 1
        out = Buffer()
        out.raw(b'l\1\0\1'+struct.pack('<II', len(body), self.serial))

        def fields():
            for code, kind, value in ((1, 'o', path), (2, 's', interface), (3, 's', member), (6, 's', destination)):
                out.pad(8)
                out.raw(bytes([code]))
                out.signature(kind)
                out.string(value)
            if signature:
                out.pad(8)
                out.raw(b'\x08')
                out.signature('g')
                out.signature(signature)
        out.array(8, fields)
        out.pad(8)
        self.socket.sendall(bytes(out.data)+body)
        return self.serial

    def reply(self, serial):
        """The first word of the reply to a call, skipping signals; None for an empty reply."""
        while True:
            head = self.stream.read(16)
            if len(head) < 16:
                raise ConnectionError('the bus closed the connection')
            order = '<' if head[:1] == b'l' else '>'
            size, _, length = struct.unpack(order+'III', head[4:])
            fields = self.stream.read(length+(-length % 8))
            body = self.stream.read(size)
            answers = re.search(rb'\x05\x01u\0(....)', fields, re.S)
            if answers and struct.unpack(order+'I', answers[1])[0] == serial:
                if head[1] == 3:
                    raise RuntimeError(body[4:].decode(errors='replace'))
                return struct.unpack(order+'I', body[:4])[0] if size >= 4 else None

    def call(self, *arguments):
        return self.reply(self.send(*arguments))

    def notify(self, summary, hints=None, replaces=0, body='', actions=(), app='Wire', wait=True):
        out = Buffer()
        out.string(app)
        out.uint(replaces)
        out.string('')
        out.string(summary)
        out.string(body)
        out.array(4, lambda: [out.string(item) for item in actions])

        def entries():
            for key, value in (hints or {}).items():
                out.pad(8)
                out.string(key)
                out.variant(value)
        out.array(8, entries)
        out.pad(4)
        out.raw(struct.pack('<i', -1))
        serial = self.send('org.freedesktop.Notifications', '/org/freedesktop/Notifications',
                           'org.freedesktop.Notifications', 'Notify', 'susssasa{sv}i', bytes(out.data))
        return self.reply(serial) if wait else serial

    def dismiss(self, identifier, wait=True):
        body = struct.pack('<I', identifier)
        serial = self.send('org.freedesktop.Notifications', '/org/freedesktop/Notifications',
                           'org.freedesktop.Notifications', 'CloseNotification', 'u', body)
        return self.reply(serial) if wait else serial

    def wait_for_server(self, seconds=15):
        """The name is taken a moment after the shell has loaded."""
        name = Buffer()
        name.string('org.freedesktop.Notifications')
        limit = time.monotonic()+seconds
        while True:
            try:
                self.call('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus',
                          'GetNameOwner', 's', bytes(name.data))
                return
            except RuntimeError:
                if time.monotonic() > limit:
                    raise
                time.sleep(.02)
