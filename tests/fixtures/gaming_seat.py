"""Give the isolated Sway seat virtual devices without sending input."""
import os
from pathlib import Path
import socket
import struct
import sys

home = Path.home()
runtime = Path(os.environ["XDG_RUNTIME_DIR"])
display = runtime / os.environ["WAYLAND_DISPLAY"]
if (os.environ.get("WLR_BACKENDS") != "headless" or
        runtime.resolve() != home.resolve() / "run" or
        display.resolve().parent != runtime or not display.is_socket() or
        home.parent not in (Path("/tmp"),Path("/dev/shm")) or not home.name.startswith("qi-review-gaming-")):
    sys.exit("The dummy seat requires a disposable headless display")
server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
server.connect(str(display))


def send(object_id, opcode, args):
    server.sendall(struct.pack("=II", object_id, ((len(args) + 8) << 16) | opcode) + args)


send(1, 1, struct.pack("=I", 2))  # wl_display.get_registry
send(1, 0, struct.pack("=I", 3))  # wl_display.sync
pointer = b"zwlr_virtual_pointer_manager_v1\0"
keyboard = b"zwp_virtual_keyboard_manager_v1\0"
seat = b"wl_seat\0"
needed = {pointer}
bound = {}
if "--keyboard" in sys.argv:
    needed.update({keyboard, seat})
stream = server.makefile("rb")
while True:
    obj, op = struct.unpack("=II", stream.read(8))
    payload = stream.read((op >> 16) - 8)
    if obj == 3:
        sys.exit("No virtual seat available")
    if obj != 2 or op & 65535:
        continue
    name, size = struct.unpack_from("=II", payload)
    interface = payload[8:8 + size]
    if interface in needed:
        needed.remove(interface)
        bound[interface] = 4 + len(bound)
        send(2, 0, struct.pack("=II", name, size) + interface.ljust((size + 3) & ~3, b"\0") +
             struct.pack("=II", 1, bound[interface]))
    if not needed:
        break
send(bound[pointer], 0, struct.pack("=II", 0, 4+len(bound)))  # create_virtual_pointer
if "--keyboard" in sys.argv:
    # Chromium needs a wl_keyboard to dispatch focus, even for a gamepad.
    # Advertise a normal keymap without ever sending a key event.
    send(bound[keyboard], 0, struct.pack("=II", bound[seat], 8))
    keymap = (b'xkb_keymap { xkb_keycodes { include "evdev+aliases(qwerty)" }; '
              b'xkb_types { include "complete" }; xkb_compatibility { include "complete" }; '
              b'xkb_symbols { include "pc+us+inet(evdev)" }; };\0')
    fd = os.memfd_create("quickgaming-test")
    try:
        os.write(fd, keymap)
        os.lseek(fd, 0, os.SEEK_SET)
        server.sendmsg([struct.pack("=IIII", 8, 16 << 16, 1, len(keymap))],
                       [(socket.SOL_SOCKET, socket.SCM_RIGHTS, struct.pack("=i", fd))])
    finally:
        os.close(fd)
while server.recv(4096):
    pass
