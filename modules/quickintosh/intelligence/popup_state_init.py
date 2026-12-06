"""Create the boot-volatile popup state before FileView installs its watch."""
import os,sys,json
from pathlib import Path

def initialize(path):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
 try:fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 except FileExistsError:return
 with os.fdopen(fd,'w') as stream:json.dump({'visible':False,'pid':0},stream)
if __name__=='__main__':initialize(sys.argv[1])
