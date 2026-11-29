"""Measure panel visibility against two decoded reference frames (not alpha)."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageChops, ImageStat


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path)
    parser.add_argument("--fps", required=True, type=float)
    parser.add_argument("--start", type=float, default=0)
    parser.add_argument("--closed", required=True, type=int)
    parser.add_argument("--opened", required=True, type=int)
    parser.add_argument("--roi", required=True, help="left,top,right,bottom")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    paths = sorted(args.frames.glob("*.png"))
    roi = tuple(map(int, args.roi.split(",")))
    if args.fps <= 0 or len(roi) != 4:
        parser.error("Positive FPS and four ROI coordinates required")
    images = [Image.open(path).convert("RGB") for path in paths]
    if not images or any(image.size != images[0].size for image in images):
        parser.error("Frames must exist and have identical dimensions")
    crops = [image.crop(roi) for image in images]
    closed = crops[args.closed]
    def distance(image):
        return sum(ImageStat.Stat(ImageChops.difference(image, closed)).mean) / 3
    baseline = distance(crops[args.opened])
    if baseline == 0:
        parser.error("Open and closed references must differ")
    result = [{"frame": i, "timeSeconds": args.start + i / args.fps,
               "normalizedPanelDifference": round(distance(crop) / baseline, 4)}
              for i, crop in enumerate(crops)]
    args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
