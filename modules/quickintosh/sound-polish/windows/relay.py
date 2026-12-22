"""Serve one explicitly selected stereo VST2 in a dedicated Wine process."""
import argparse
import json
import math
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import signal
import threading

BLOCK = 256
SIZE = BLOCK * 2 * 4
HEADER = struct.Struct("=II")


def architecture(path):
    with path.open("rb") as dll:
        if dll.read(2) != b"MZ":
            raise ValueError("Expected a Windows DLL")
        dll.seek(60)
        offset, = struct.unpack("<I", dll.read(4))
        dll.seek(offset)
        if dll.read(4) != b"PE\0\0":
            raise ValueError("Invalid PE header")
        machine, = struct.unpack("<H", dll.read(2))
        if machine not in (0x014c, 0x8664):
            raise ValueError("Unsupported Windows architecture")
        return 32 if machine == 0x014c else 64


def block(worker, data):
    worker.stdin.write(data)
    worker.stdin.flush()
    result = worker.stdout.read(SIZE)
    if len(result) != SIZE:
        raise RuntimeError("Wine worker closed its audio pipe")
    return result


def describe(stream):
    count, = struct.unpack("<I", stream.read(4))
    if count > 4096:
        raise ValueError("Invalid control count")
    record = struct.Struct("<f64s64s64s")
    parameters = []
    for _ in range(count):
        value, *labels = record.unpack(stream.read(record.size))
        if not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError("Invalid control value")
        name, display, unit = (text.partition(b"\0")[0].decode("cp1252","replace").strip()
                               for text in labels)
        parameters.append(dict(value=value,name=name,display=display,unit=unit))
    return json.dumps(parameters).encode()


def supervise(endpoint, token, metadata):
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as ctl:
        ctl.bind(str(endpoint))
        ctl.listen(4)
        while True:
            connection, _ = ctl.accept()
            with connection:
                connection.settimeout(.5)
                try:
                    message = connection.recv(256)
                    if message == b"stop " + token.encode():
                        os.kill(os.getpid(),signal.SIGTERM)
                        return
                    if message == b"parameters " + token.encode():
                        for offset in range(0,len(metadata),16384):
                            connection.sendall(metadata[offset:offset+16384])
                    else:
                        connection.sendall(token.encode())
                except OSError:
                    continue


def terminate(*_):
    raise SystemExit(0)


def serve(args):
    signal.signal(signal.SIGTERM,terminate)
    plugin = args.plugin.resolve(strict=True)
    binary = args.workers / f"worker{architecture(plugin)}.exe"
    dll = "Z:" + str(plugin).replace("/", "\\")
    wine = args.workers / "wine"
    command = [str(wine) if wine.exists() else "wine", str(binary), dll, str(args.rate), str(BLOCK), *args.params]
    directory = Path(os.environ["XDG_RUNTIME_DIR"]) / "quickintosh-vst"
    directory.mkdir(mode=0o700, exist_ok=True)
    endpoint = directory / str(args.slot)
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as server:
        server.bind(str(endpoint))
        try:
            with subprocess.Popen(command, env=dict(os.environ, QUICKINTOSH_VST_DESCRIBE="1"), stdin=subprocess.PIPE, stdout=subprocess.PIPE) as worker:
                try:
                    metadata=describe(worker.stdout)
                    block(worker, bytes(SIZE))
                    server.listen(4)
                    if args.token:
                        threading.Thread(target=supervise, args=(endpoint.with_suffix(".ctl"),args.token,metadata),
                                         daemon=True).start()
                    print("ready", flush=True)
                    while True:
                        client, _ = server.accept()
                        with client:
                            while True:
                                try:
                                    packet = client.recv(SIZE + HEADER.size + 1)
                                except ConnectionResetError:
                                    break
                                if len(packet) != SIZE + HEADER.size:
                                    break
                                _, rate = HEADER.unpack_from(packet)
                                if rate != args.rate:
                                    print("Device rate changed", file=sys.stderr)
                                    break
                                response = block(worker, packet[HEADER.size:])
                                try:
                                    client.sendall(packet[:HEADER.size] + response)
                                except (ConnectionResetError, BrokenPipeError):
                                    break
                finally:
                    worker.terminate()
        finally:
            endpoint.unlink(missing_ok=True)
            if args.token:
                endpoint.with_suffix(".ctl").unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("workers", type=Path)
    parser.add_argument("plugin", type=Path)
    parser.add_argument("slot", type=int, choices=range(16))
    parser.add_argument("params", nargs="*")
    parser.add_argument("--token")
    parser.add_argument("--rate", type=int, default=48000)
    serve(parser.parse_args())
