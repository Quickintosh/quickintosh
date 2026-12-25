"""Bounded read-only GPU utilization from DRM sysfs, or NVIDIA's public CLI."""
from pathlib import Path
import json,math,re,shutil,subprocess

def percent(raw):
 try:value=float(raw)
 except (ValueError,TypeError):return None
 return value if math.isfinite(value) and 0<=value<=100 else None

def asleep(device):
 # A runtime-suspended GPU has no work, and asking its driver would wake it up for every sample.
 try:return (device/'power/runtime_status').read_text(encoding='ascii')[:16].strip()=='suspended'
 except (OSError,ValueError):return False

def nvidia_asleep(directory):
 cards=[]
 for path in Path(directory).glob('card[0-9]*/device/vendor'):
  try:
   if re.fullmatch(r'card[0-9]+',path.parents[1].name) and path.read_text()[:16].strip()=='0x10de':cards.append(asleep(path.parent))
  except OSError:continue
 return len(cards) if all(cards) else 0

def sample(directory=Path('/sys/class/drm'),nvidia=True):
 readings=[]
 for path in sorted(Path(directory).glob('card[0-9]*/device/gpu_busy_percent'))[:16]:
  if not re.fullmatch(r'card[0-9]+',path.parents[1].name):continue
  try:value=0. if asleep(path.parent) else percent(path.read_text()[:64].strip())
  except OSError:continue
  if value is not None:readings.append(value)
 if not readings and nvidia:readings=[0.]*nvidia_asleep(directory)
 if not readings and nvidia and shutil.which('nvidia-smi'):
  try:
   result=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=.8,check=True)
   readings=[value for line in result.stdout[:2048].splitlines()[:16] if (value:=percent(line.strip())) is not None]
  except (OSError,subprocess.SubprocessError):pass
 # A multi-GPU card reports the busiest observed adapter, never an invented zero.
 return dict(available=bool(readings),percent=max(readings) if readings else None,devices=len(readings))
if __name__=='__main__':print(json.dumps(sample(),allow_nan=False))
