"""Compare decoded frames and presentation timestamps, preserving input cadence."""
import json
from pathlib import Path
import statistics
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def audit(path):
    args = ['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
            'frame=best_effort_timestamp_time', '-of', 'json', str(path)]
    frames = json.loads(subprocess.check_output(args))['frames']
    pts = [float(frame['best_effort_timestamp_time']) for frame in frames]
    gaps = [round((b-a)*1000, 2) for a, b in zip(pts, pts[1:])]
    step = statistics.median(gaps)
    args = ['ffmpeg', '-loglevel', 'error', '-threads', '2', '-i', str(path),
            '-an', '-filter_threads', '1', '-vf', 'scale=192:108,format=gray',
            '-fps_mode', 'passthrough', '-f', 'rawvideo', '-']
    previous = None
    duplicates = longest = 0
    with subprocess.Popen(args, stdout=subprocess.PIPE) as proc:
        for i, timestamp in enumerate(pts):
            frame = proc.stdout.read(192*108)
            if len(frame) != 192*108:
                raise ValueError(f'{path} missing frame {i}')
            if frame == previous:
                duplicates += 1
            else:
                start = timestamp
            end = pts[i+1] if i+1 < len(pts) else timestamp + step/1000
            longest = max(longest, end-start)
            previous = frame
        if proc.stdout.read() or proc.wait():
            raise ValueError(f'{path} frame count mismatch')
    # Identical previews may differ at source resolution. Confirm all candidates.
    exact = 0
    if duplicates:
        output = subprocess.check_output(['ffmpeg', '-loglevel', 'error', '-threads', '2',
                                          '-i', str(path), '-an', '-fps_mode', 'passthrough',
                                          '-f', 'framemd5', '-'], text=True)
        hashes = [line.split(',')[-1] for line in output.splitlines() if not line.startswith('#')]
        assert len(hashes) == len(pts)
        exact = sum(a == b for a,b in zip(hashes, hashes[1:]))
    return dict(exactRepeats=exact, file=path.name, frames=len(pts), medianMs=step, maxGapMs=max(gaps),
                identical=duplicates, longestHoldMs=round(longest*1000, 2))


if __name__ == '__main__':
    rows = [audit(p) for p in sorted((ROOT/'website/assets').iterdir()) if p.suffix in ('.mp4','.gif')]
    report = ROOT/'docs/presentation/loop-timing.json'
    report.write_text(json.dumps(rows, indent=2)+'\n')
    for row in rows:
        if row['longestHoldMs'] > 40:
            print('Review', row)
