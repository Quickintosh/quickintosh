"""Rejected experiment; not part of production assembly. See README.md."""
from pathlib import Path
import sys

QUERIES={
 "playerctl metadata title 2>/dev/null || echo ''":"exec playerctl metadata title 2>/dev/null",
 "playerctl metadata artist 2>/dev/null || echo ''":"exec playerctl metadata artist 2>/dev/null",
 "playerctl status 2>/dev/null || echo ''":"exec playerctl status 2>/dev/null",
 "playerctl metadata mpris:artUrl 2>/dev/null || echo ''":"exec playerctl metadata mpris:artUrl 2>/dev/null",
 "playerctl position 2>/dev/null || echo 0":"exec playerctl position 2>/dev/null",
 "playerctl metadata mpris:length 2>/dev/null || echo 0":"exec playerctl metadata mpris:length 2>/dev/null",
}

def apply(root):
 p=Path(root)/'ui/topbar/statusarea/controlcenter/ControlCenter.qml'
 source=p.read_text()
 for old,new in QUERIES.items():
  anchor='command: ["sh", "-c", "'+old+'"]'
  if source.count(anchor)!=1:raise ValueError('Missing or ambiguous query: '+old)
  source=source.replace(anchor,'command: ["sh", "-c", "'+new+'"]',1)
 if p.is_symlink():p.unlink()
 else:p.chmod(p.stat().st_mode|0o200)
 p.write_text(source)

if __name__=='__main__':apply(sys.argv[1])
