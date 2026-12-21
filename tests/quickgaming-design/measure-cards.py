"""Compare the three card moves in the two 720p console recordings.

The orange-red fabric on the second card (Jusant) is a stable landmark. Check
the actual scene and order first. This tracker is specific to that example,
not an approval rule or an estimator of latency on physical displays.
"""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageChops


def track(file):
    command = ["ffmpeg", "-loglevel", "error", "-nostdin", "-threads", "1", "-i", str(file),
               "-vf", "fps=30,scale=320:180,format=rgb24,crop=182:84:118:67", "-f", "rawvideo", "-"]
    x = []
    tables = [[255 if lo <= level <= hi else 0 for level in range(256)]
              for lo, hi in ((156, 255), (0, 84), (0, 119))]
    with subprocess.Popen(command, stdout=subprocess.PIPE) as child:
        while frame_bytes := child.stdout.read(182 * 84 * 3):
            frame = Image.frombytes("RGB", (182, 84), frame_bytes)
            red, green, blue = [channel.point(table) for channel, table in zip(frame.split(), tables)]
            mask = ImageChops.darker(red, ImageChops.darker(green, blue))
            columns = mask.resize((182, 1), Image.Resampling.BOX).tobytes()
            count = sum(columns)
            if count >= 170:
                total = itertools.accumulate(columns)
                x.append(118 + next(i for i, value in enumerate(total) if value*2 >= count))
            else:
                x.append(None)
    if child.returncode:
        raise ValueError(f"Could not read {file.name}")
    return x


def transitions(file):
    points = track(file)
    # Only count full crossings. The stable positions in the 320-wide
    # analysis frame are approximately 257 and 162. Ignore endpoint jitter.
    events = []
    start = side = None
    for index, position in enumerate(points):
        if position is None:
            start = side = None
            continue
        endpoint = "rail" if position <= 164 else "stack" if position >= 255 else None
        if not endpoint:
            continue
        if start is not None and endpoint != side:
            movement = points[start:index+1]
            signs = (1 if side == "rail" else -1)
            if any((b-a)*signs < -3 for a, b in zip(movement, movement[1:])):
                raise ValueError(f"Direction changed during a move in {file.name}")
            events.append(dict(start_frame=start, finish_frame=index, origin=side,
                               frames=index-start, visible_ms=round((index-start)*1000/30, 1),
                               largest_step_fraction=round(max(abs(a-b) for a, b in zip(movement, movement[1:])) /
                                                           abs(movement[0]-movement[-1]), 3),
                               x=movement))
        start, side = index, endpoint
    if [event["origin"] for event in events] != ["stack", "rail", "stack"]:
        raise ValueError(f"Expected stack, rail, stack in {file.name}. Check the scene and local artwork.")
    return dict(file=file.name, sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                frames=len(points), transitions=events)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = json.loads((args.run / "results.json").read_text())
    case = next(item for item in data["cases"] if item["name"] == "cards")
    if not (case["ok"] and data["record"] and data["mode"] == "1280x720"
            and data["examples"][:3] == ["1977170", "1551360", "383870"]):
        parser.error("Use the successful cards scenario with the three local artworks in the documented order")
    model = transitions(args.model)
    native = transitions(args.run / "cards/cards.mkv")
    delta = [n["frames"] - m["frames"] for m, n in zip(model["transitions"], native["transitions"])]
    report = dict(model=model, native=native, delta_frames=delta, sampling_fps=30)
    with args.output.open("x") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    print("Differences in visible motion at 30 samples/s", delta)


if __name__ == "__main__":
    main()
