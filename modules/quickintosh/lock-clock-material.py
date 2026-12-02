"""Bound the glyph lens to the lock clock's actual stroke scale."""
from pathlib import Path
import sys

def transform(text):
 start=text.index('            id: clockGlass');end=text.index('        LockNotifications {',start);block=text[start:end]
 changes={
 'property real ringRadius: Math.max(3, clockRow.digitSize * 0.075)':'property real ringRadius: Math.max(0.75, Math.min(4, clockRow.digitSize * 0.025))',
 'property real thickness: clockRow.digitSize * 0.09':'property real thickness: Math.max(0.5, Math.min(6, clockRow.digitSize * 0.028))',
 'property real highlightWidth: Math.max(1.5, clockRow.digitSize * 0.033)':'property real highlightWidth: Math.max(1.2, clockRow.digitSize * 0.015)',
 }
 for before,after in changes.items():
  if before not in block:raise ValueError('Lock clock material changed: '+before)
  block=block.replace(before,after,1)
 return text[:start]+block+text[end:]
if __name__=='__main__':
 p=Path(sys.argv[1])/'ui/lockscreen/LockSurface.qml';p.write_text(transform(p.read_text()))
