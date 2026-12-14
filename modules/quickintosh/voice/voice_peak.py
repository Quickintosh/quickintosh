"""Read a passive, call-specific PipeWire tap and emit only local peak levels."""
import array
import subprocess
import sys


def main(target):
    if not target or target in ("auto", "0", "-1"):
        return 1
    # No routing fallback when a client disconnects or changes audio devices.
    props = '{"node.passive":true,"node.dont-reconnect":true,"node.dont-fallback":true,"stream.monitor":true,"media.name":"Call levels"}'
    with subprocess.Popen([
        "setpriv", "--pdeathsig", "TERM", "stdbuf", "-o0", "pw-record", "--target", target,
        "--raw", "--channels", "1", "--format", "s16", "--rate", "8000",
        "--latency", "40ms", "-P", props, "-"
    ], stdout=subprocess.PIPE) as source:
        try:
            while block := source.stdout.read(1024):
                samples = array.array("h", block)
                peak = max(-min(samples), max(samples))
                print(peak / 32768, flush=True)
        finally:
            source.terminate()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
