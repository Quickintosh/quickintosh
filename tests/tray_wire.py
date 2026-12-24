"""A tray item with a menu that can put anything on the wire, for tests on a private bus."""
import socket
import struct
import threading

from notification_wire import Buffer, Sender

ITEM = 'org.kde.StatusNotifierItem'
MENU = 'com.canonical.dbusmenu'
ALIGN = {'y': 1, 'b': 4, 'i': 4, 'u': 4, 's': 4, 'o': 4, 'g': 1, 'v': 1, 'a': 4, '(': 8, '{': 8}


def split(signature):
    """The complete types a signature is made of."""
    parts = []
    while signature:
        end = 0
        while signature[end] == 'a':
            end += 1
        if signature[end] in '({':
            depth = 0
            while True:
                depth += {'(': 1, '{': 1, ')': -1, '}': -1}.get(signature[end], 0)
                if not depth:
                    break
                end += 1
        parts.append(signature[:end+1])
        signature = signature[end+1:]
    return parts


def pack(out, signature, value):
    """`value` for a variant is (signature, value), for a dictionary a dict."""
    kind = signature[0]
    if kind == 'y':
        out.raw(bytes([value]))
    elif kind in 'iu':
        out.pad(4)
        out.raw(struct.pack('<i' if kind == 'i' else '<I', value))
    elif kind == 'b':
        out.uint(int(value))
    elif kind in 'so':
        out.string(value)
    elif kind == 'g':
        out.signature(value)
    elif kind == 'v':
        out.signature(value[0])
        pack(out, *value)
    elif signature == 'ay':
        out.uint(len(value))
        out.raw(value)
    elif kind == 'a':
        items = value.items() if isinstance(value, dict) else value
        out.array(ALIGN[signature[1]], lambda: [pack(out, signature[1:], item) for item in items])
    else:
        out.pad(8)
        for part, item in zip(split(signature[1:-1]), value, strict=True):
            pack(out, part, item)


def body(signature, *values):
    out = Buffer()
    for part, value in zip(split(signature), values, strict=True):
        pack(out, part, value)
    return bytes(out.data)


class TrayItem(Sender):
    """Serves one item. `icons` holds its pixmaps as (width, height, data); `layout` is the menu's tree of
    [id, properties, children], with properties as {name: (signature, value)}."""

    def __init__(self, address, name):
        super().__init__(address)
        self.name = name
        self.icons = {'IconPixmap': [], 'OverlayIconPixmap': [], 'AttentionIconPixmap': []}
        self.pixmaps = 'a(iiay)'
        self.icon_name = ''
        self.layout = [0, {}, []]
        self.revision = 0
        self.lock = threading.RLock()
        self.layouts_sent = 0
        self.thread = threading.Thread(target=self.serve, daemon=True)

    def start(self):
        self.socket.settimeout(None)
        self.thread.start()
        self.message(1, dest='org.kde.StatusNotifierWatcher', path='/StatusNotifierWatcher',
                     interface='org.kde.StatusNotifierWatcher', member='RegisterStatusNotifierItem',
                     signature='s', data=body('s', '/StatusNotifierItem'))

    def close(self):
        # The thread holds the stream while it waits for a message.
        self.socket.shutdown(socket.SHUT_RDWR)
        if self.thread.is_alive():
            self.thread.join(5)
        super().close()

    def message(self, kind, signature='', data=b'', **fields):
        codes = {'path': (1, 'o'), 'interface': (2, 's'), 'member': (3, 's'), 'name': (4, 's'), 'reply': (5, 'u'), 'dest': (6, 's')}
        with self.lock:
            self.serial += 1
            out = Buffer()
            out.raw(b'l'+bytes([kind])+b'\0\1'+struct.pack('<II', len(data), self.serial))
            header = [(codes[key][0], (codes[key][1], value)) for key, value in fields.items()]
            if signature:
                header.append((8, ('g', signature)))
            pack(out, 'a(yv)', header)
            out.pad(8)
            self.socket.sendall(bytes(out.data)+data)

    def signal(self, interface, member, signature='', *values, path='/StatusNotifierItem'):
        self.message(4, signature, body(signature, *values), path=path, interface=interface, member=member)

    def set_icon(self, key, pixmaps):
        self.icons[key] = pixmaps
        self.signal(ITEM, {'IconPixmap': 'NewIcon', 'OverlayIconPixmap': 'NewOverlayIcon',
                           'AttentionIconPixmap': 'NewAttentionIcon'}[key])

    def set_layout(self, layout, parent=0):
        with self.lock:
            self.layout = layout
            self.revision += 1
        self.signal(MENU, 'LayoutUpdated', 'ui', self.revision, parent, path='/Menu')

    def properties(self, interface):
        if interface == MENU:
            return {'Version': ('u', 3), 'Status': ('s', 'normal'), 'TextDirection': ('s', 'ltr'), 'IconThemePath': ('as', [])}
        return {'Id': ('s', self.name), 'Title': ('s', self.name), 'Category': ('s', 'ApplicationStatus'),
                'Status': ('s', 'Active'), 'IconName': ('s', self.icon_name), 'Menu': ('o', '/Menu'), 'ItemIsMenu': ('b', False),
                **{key: (self.pixmaps, value) for key, value in self.icons.items()}}

    @staticmethod
    def tree(node, depth):
        children = [] if depth == 0 else [('(ia{sv}av)', TrayItem.tree(child, depth-1)) for child in node[2]]
        return node[0], node[1], children

    def find(self, wanted, node=None, seen=0):
        node = node or self.layout
        if node[0] == wanted:
            return node
        return next((found for child in node[2] if seen < 8 and (found := self.find(wanted, child, seen+1))), None)

    def answer(self, member, data):
        def text(offset):
            size = struct.unpack_from('<I', data, offset)[0]
            return data[offset+4:offset+4+size].decode(), (offset+4+size+1+3) & ~3
        if member == 'GetAll':
            return 'a{sv}', self.properties(text(0)[0])
        if member == 'Get':
            interface, offset = text(0)
            return 'v', self.properties(interface)[text(offset)[0]]
        if member == 'GetLayout':
            wanted, depth = struct.unpack_from('<ii', data)
            with self.lock:
                self.layouts_sent += 1
                node = self.find(wanted) or [wanted, {}, []]
                return 'u(ia{sv}av)', self.revision, self.tree(node, 6 if depth < 0 else depth)
        if member == 'AboutToShow':
            return 'b', False
        if member == 'Introspect':
            return 's', '<node/>'
        return ('',)

    def serve(self):
        try:
            while len(head := self.stream.read(16)) == 16:
                order = '<' if head[:1] == b'l' else '>'
                size, serial, length = struct.unpack(order+'III', head[4:])
                fields = self.stream.read(length+(-length % 8))
                data = self.stream.read(size)
                if head[1] != 1:
                    continue
                values, at = {}, 0
                while at < length:
                    at = (at+7) & ~7
                    code, kind = fields[at], chr(fields[at+2])
                    at += 4
                    if kind == 'g':
                        end = at+1+fields[at]
                        values[code] = fields[at+1:end].decode()
                        at = end+1
                    else:
                        at = (at+3) & ~3
                        number = struct.unpack_from(order+'I', fields, at)[0]
                        at += 4
                        if kind in 'so':
                            values[code] = fields[at:at+number].decode()
                            at += number+1
                self.reply_to(values, serial, data)
        except (OSError, ValueError):
            pass # The test closed the connection.

    def reply_to(self, values, serial, data):
        try:
            signature, *answer = self.answer(values[3], data)
        except KeyError as error: # A property this item does not have
            self.message(3, 's', body('s', str(error)), name='org.freedesktop.DBus.Error.UnknownProperty', reply=serial, dest=values[7])
            return
        self.message(2, signature, body(signature, *answer), reply=serial, dest=values[7])


def random_pixmap(rng):
    """Mostly wrong: sizes that do not match the data, negative and huge ones."""
    width, height = (rng.choice((-2147483648, -1, 0, 1, 16, 22, 64, 300, 65536, 2147483647)) for _ in range(2))
    honest = 0 < width <= 300 and 0 < height <= 300 and rng.random() < .5
    return width, height, rng.randbytes(width*height*4 if honest else rng.choice((0, 1, 3, 64, 1024, 4096)))
