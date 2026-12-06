"""Event-driven gain for this popup's own PulseAudio-compatible output streams."""
import json,os
from pathlib import Path
from PySide6.QtCore import QObject,QProcess,QTimer
APP_ID='org.quickintosh.Intelligence'

def owned_stream(row,pid,parents=None):
 props=row.get('properties') or {}
 binary=Path(str(props.get('application.process.binary',''))).name
 tagged=props.get('application.id')==APP_ID
 if not tagged and 'qtwebengineprocess' not in binary.lower() and str(props.get('application.process.id'))!=str(pid):return False
 try:current=int(props.get('application.process.id',0))
 except (TypeError,ValueError):return False
 for _ in range(12):
  if current==pid:return True
  if current<=1:return False
  try:current=parents(current) if parents else int((Path('/proc')/str(current)/'stat').read_text().split(') ',1)[1].split()[1])
  except (OSError,ValueError,IndexError):return False
 return False

class StreamGain(QObject):
 def __init__(self,parent=None,pid=None):
  super().__init__(parent);self.pid=pid or os.getpid();self.active=False;self.level=150;self.microphone='';self.microphoneRequested='';self.microphoneMoved=set();self.buffer=b'';self.writers=[]
  self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.setInterval(75);self.timer.timeout.connect(self.query)
  self.events=QProcess(self);self.events.setProgram('pactl');self.events.setArguments(['subscribe']);self.events.readyReadStandardOutput.connect(self.changed)
  self.microphoneReader=QProcess(self);self.microphoneReader.setProgram('pactl');self.microphoneReader.setArguments(['--format=json','list','source-outputs']);self.microphoneReader.finished.connect(self.apply_microphone)
  self.reader=QProcess(self);self.reader.setProgram('pactl');self.reader.setArguments(['--format=json','list','sink-inputs']);self.reader.finished.connect(self.apply)
 def set_active(self,active):
  active=bool(active)
  if self.active==active:return
  self.active=active
  if active:self.events.start();self.schedule()
  else:
   self.timer.stop();self.events.kill();self.reader.kill();self.microphoneReader.kill()
   for writer in self.writers:writer.kill()
 def set_microphone(self,name):
  name=str(name)
  if name==self.microphoneRequested:return
  self.microphoneRequested=name
  self.microphone=name or '@DEFAULT_SOURCE@';self.microphoneMoved.clear();self.schedule()
 def set_level(self,level):
  self.level=max(0,min(200,int(level)));self.schedule()
 def schedule(self):
  if self.active and not self.timer.isActive():self.timer.start()
 def changed(self):
  self.buffer+=bytes(self.events.readAllStandardOutput())
  lines=self.buffer.split(b'\n');self.buffer=lines.pop()[-4096:]
  if any(b'on sink-input' in line or b'on source-output' in line for line in lines):self.schedule()
 def apply_microphone(self,code,status):
  raw=bytes(self.microphoneReader.readAllStandardOutput())
  if code or not self.active or not self.microphone:return
  try:rows=json.loads(raw)
  except ValueError:return
  for row in rows:
   if not owned_stream(row,self.pid):continue
   key=(row['index'],(row.get('properties') or {}).get('application.process.id'),self.microphone)
   if key in self.microphoneMoved:continue
   self.microphoneMoved.add(key)
   writer=QProcess(self);writer.setProgram('pactl');writer.setArguments(['move-source-output',str(row['index']),self.microphone]);self.writers.append(writer)
   def done(*_,writer=writer):
    if writer in self.writers:self.writers.remove(writer)
    writer.deleteLater()
   writer.finished.connect(done);writer.start()
 def query(self):
  if self.active and self.microphone and self.microphoneReader.state()==QProcess.NotRunning:self.microphoneReader.start()
  if self.active and self.reader.state()==QProcess.NotRunning:self.reader.start()
 def apply(self,code,status):
  raw=bytes(self.reader.readAllStandardOutput())
  if not self.active or code:return
  try:rows=json.loads(raw)
  except (ValueError,TypeError):return
  # Native media controls attenuation; the stream supplies only extra gain.
  level=max(100,self.level);target=round(65536*level/100)
  for row in rows:
   if not owned_stream(row,self.pid):continue
   values=[value.get('value',0) for value in (row.get('volume') or {}).values()]
   if values and all(abs(value-target)<=1 for value in values):continue
   index=row.get('index')
   if not isinstance(index,int) or index<0:continue
   writer=QProcess(self);writer.setProgram('pactl');writer.setArguments(['set-sink-input-volume',str(index),str(level)+'%']);self.writers.append(writer)
   def done(*_,writer=writer):
    if writer in self.writers:self.writers.remove(writer)
    writer.deleteLater()
   writer.finished.connect(done);writer.start()
 def close(self):self.set_active(False)
