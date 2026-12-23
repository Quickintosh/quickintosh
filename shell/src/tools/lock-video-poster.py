"""Extract a lock-screen video poster atomically without modifying the video."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile


def extract(source, destination, width, height):
    source=Path(source);destination=Path(destination)
    width=int(width);height=int(height)
    if not 1<=width<=16384 or not 1<=height<=16384:
        raise ValueError('Invalid wallpaper dimensions')
    # The poster is a fallback, not another full-resolution video stream.
    ratio=min(1,3840/width,2160/height);width=max(1,round(width*ratio));height=max(1,round(height*ratio))
    destination.parent.mkdir(parents=True,exist_ok=True)
    fd,temporary=tempfile.mkstemp(prefix='.lock-video-',suffix='.png',dir=destination.parent)
    os.close(fd)
    try:
        subprocess.run(['ffmpeg','-v','error','-nostdin','-threads','1','-i',str(source),
                        '-frames:v','1','-vf',f'scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}',
                        '-threads','1','-f','image2','-vcodec','png','-y',temporary],
                       check=True,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=15)
        os.replace(temporary,destination)
        return str(destination.stat().st_mtime_ns)
    finally:
        Path(temporary).unlink(missing_ok=True)


if __name__=='__main__':
    try:
        stamp=extract(*sys.argv[1:])
        print(json.dumps({'path':sys.argv[2],'mtime':stamp}))
    except (OSError,ValueError,subprocess.SubprocessError) as error:
        print(json.dumps({'path':sys.argv[2] if len(sys.argv)>2 else '', 'error':str(error)}))
        raise SystemExit(1)
