"""Local file actions shared by the desktop, Dock and Finder."""
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import quote

def create(path, suffix, writer):
    for n in range(1,10001):
        dest=path.with_name(path.stem+('' if n==1 else f' {n}')+suffix)
        try:
            if writer is None:
                dest.symlink_to(path)
            else:
                with dest.open('xb') as stream:
                    try:
                        writer(stream)
                        stream.flush()
                    except Exception:
                        dest.unlink()
                        raise
            return dest
        except FileExistsError:
            continue
    raise FileExistsError(path)

def applications(path):
    from gi.repository import Gio
    mime=Gio.content_type_guess(str(path),None)[0]
    return {app.get_id():app for app in Gio.AppInfo.get_all_for_type(mime)
            if app.get_id() and app.should_show()}

def run(action,path):
    if not path.is_absolute() or not path.exists():
        raise ValueError(path)
    if action=='shortcut':
        return create(path,path.suffix,None)
    if not path.is_file():
        raise ValueError(path)
    if action in ('wallpaper','lockscreen'):
        subprocess.run([os.environ.get('QUICKINTOSH_CLI','quickintosh'),'ipc','call','rice',
                        'applyBackground',action,quote(str(path),safe='')],check=True,timeout=12)
        return
    if action=='apps':
        print(json.dumps([dict(id=k,name=v.get_display_name()) for k,v in applications(path).items()]))
        return
    if action.startswith('launch:'):
        from gi.repository import Gio
        applications(path)[action[7:]].launch([Gio.File.new_for_path(str(path))],None)
        return
    from PIL import Image, ImageOps
    with Image.open(path) as source:
        if getattr(source,'is_animated',False):
            raise ValueError('Animated image')
        image=ImageOps.exif_transpose(source)
        if action in ('rotate-left','rotate-right'):
            image=image.transpose(Image.Transpose.ROTATE_90 if action=='rotate-left' else Image.Transpose.ROTATE_270)
            action=source.format.lower()
        suffix={'jpeg':'.jpg','webp':'.webp','png':'.png'}[action]
        if action=='jpeg':
            image=image.convert('RGB')
        return create(path,suffix,lambda output:image.save(output,format=action.upper(),quality=95))

if __name__=='__main__':
    try:
        run(sys.argv[1],Path(sys.argv[2]))
    except Exception as error:
        print(error,file=sys.stderr)
        if sys.argv[1]!='apps':
            subprocess.run(['notify-send','Quickintosh',str(error)])
        sys.exit(1)
