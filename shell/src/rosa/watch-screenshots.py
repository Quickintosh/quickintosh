import ctypes,os,struct,json,signal
from pathlib import Path
folder=Path.home()/"Pictures/Screenshots"
folder.mkdir(parents=True,exist_ok=True)
libc=ctypes.CDLL(None,use_errno=True)
libc.prctl(1,signal.SIGTERM,0,0,0)
if os.getppid()==1:raise SystemExit(0)
fd=libc.inotify_init1(os.O_CLOEXEC)
if fd<0:raise OSError(ctypes.get_errno(),"inotify")
if libc.inotify_add_watch(fd,os.fsencode(folder),0x8|0x80)<0:raise OSError(ctypes.get_errno(),"watch")
while True:
 data=os.read(fd,65536);offset=0
 while offset+16<=len(data):
  wd,mask,cookie,length=struct.unpack_from("iIII",data,offset)
  name=os.fsdecode(data[offset+16:offset+16+length].split(bytes([0]),1)[0]);offset+=16+length
  if not name or name.startswith("."):continue
  path=folder/name
  if path.suffix.lower() in (".png",".jpg",".jpeg",".webp") and path.is_file():print(json.dumps(str(path)),flush=True)
