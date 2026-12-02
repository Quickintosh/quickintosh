"""Theme-aware native process inspector and quit confirmation."""
from PySide6 import QtCore as C,QtGui as G,QtWidgets as W
import psutil
from controls import Segments

def field_grid(rows):
 widget=W.QWidget();grid=W.QGridLayout(widget);grid.setContentsMargins(30,16,30,16);grid.setHorizontalSpacing(24);grid.setVerticalSpacing(12)
 for i,(label,value) in enumerate(rows):
  key=W.QLabel(label+':');key.setAlignment(C.Qt.AlignRight|C.Qt.AlignVCenter);text=W.QLabel(str(value));text.setTextInteractionFlags(C.Qt.TextSelectableByMouse);grid.addWidget(key,i,0);grid.addWidget(text,i,1)
 grid.setColumnStretch(1,1);grid.setRowStretch(len(rows),1);return widget

class FileSignals(C.QObject):
 ready=C.Signal(str)
class OpenFiles(C.QRunnable):
 def __init__(self,row):super().__init__();self.row=row;self.signals=FileSignals()
 def run(self):
  try:
   p=psutil.Process(self.row['pid'])
   if p.create_time()!=self.row['created']:raise psutil.NoSuchProcess(p.pid)
   try:lines=[f.path for f in p.open_files()]
   except psutil.AccessDenied:lines=['Permission is required to inspect open files.']
   try:
    for connection in p.net_connections(kind='inet'):
     local=f'{connection.laddr.ip}:{connection.laddr.port}' if connection.laddr else '—';remote=f'{connection.raddr.ip}:{connection.raddr.port}' if connection.raddr else '—';lines.append(f'{local} → {remote}  {connection.status}')
   except psutil.AccessDenied:lines.append('Permission is required to inspect ports.')
   result='\n'.join(lines) or 'No accessible open files or ports.'
  except psutil.NoSuchProcess:result='The process has exited.'
  except (psutil.Error,OSError) as error:result=str(error)
  self.signals.ready.emit(result)

class Inspector(W.QDialog):
 def __init__(self,row,parent,format_size):
  super().__init__(parent);self.row=row;self.setWindowTitle(row['name']);self.resize(520,430);layout=W.QVBoxLayout(self);layout.setContentsMargins(22,20,22,20);layout.setSpacing(16)
  title=W.QLabel(f'{row["name"]} ({row["pid"]})');title.setTextFormat(C.Qt.PlainText);title.setAlignment(C.Qt.AlignCenter);title.setStyleSheet('font-size:16px;font-weight:600');layout.addWidget(title)
  identity=W.QLabel('User: '+row['user']);identity.setAlignment(C.Qt.AlignCenter);identity.setObjectName('subtitle');layout.addWidget(identity)
  self.tabs=Segments()
  for name in ['Memory','Statistics','Open Files and Ports']:self.tabs.addTab(name)
  layout.addWidget(self.tabs,0,C.Qt.AlignHCenter);self.pages=W.QStackedWidget();layout.addWidget(self.pages,1)
  self.pages.addWidget(field_grid([('Memory',format_size(row['memory'])),('Process ID',row['pid']),('Status',row['status']),('Kind','Linux')]))
  self.pages.addWidget(field_grid([('CPU',f'{row["cpu"]:.1f}%'),('CPU Time',f'{int(row["time"])//60}:{row["time"]%60:05.2f}'),('Threads',row['threads']),('Bytes Read',format_size(row['read'])),('Bytes Written',format_size(row['write']))]))
  self.files=W.QPlainTextEdit();self.files.setReadOnly(True);self.files.setAccessibleName('Open files and ports');self.pages.addWidget(self.files);self.tabs.currentChanged.connect(self.page)
  buttons=W.QHBoxLayout();quit=W.QPushButton('Quit');quit.clicked.connect(lambda:parent.quit_process(row));buttons.addWidget(quit);buttons.addStretch();done=W.QPushButton('Done');done.setDefault(True);done.clicked.connect(self.accept);buttons.addWidget(done);layout.addLayout(buttons)
  G.QShortcut(G.QKeySequence('Ctrl+W'),self,activated=self.reject)
 def page(self,index):
  self.pages.setCurrentIndex(index)
  if index!=2:return
  self.files.setPlainText('Reading open files and ports…');task=OpenFiles(self.row);task.signals.ready.connect(self.files.setPlainText);C.QThreadPool.globalInstance().start(task)

class ConfirmQuit(W.QDialog):
 def __init__(self,row,parent):
  super().__init__(parent);self.setWindowTitle('Quit Process');self.setFixedWidth(390);layout=W.QVBoxLayout(self);layout.setContentsMargins(26,24,26,20);layout.setSpacing(18)
  title=W.QLabel(f'Are you sure you want to quit “{row["name"]}”?');title.setWordWrap(True);title.setTextFormat(C.Qt.PlainText);title.setAlignment(C.Qt.AlignCenter);title.setStyleSheet('font-size:14px;font-weight:600');layout.addWidget(title)
  description=W.QLabel('If you quit this process, any unsaved changes may be lost.');description.setWordWrap(True);description.setAlignment(C.Qt.AlignCenter);layout.addWidget(description)
  buttons=W.QHBoxLayout();force=W.QPushButton('Force Quit');force.clicked.connect(lambda:self.done(2));buttons.addWidget(force);buttons.addStretch();cancel=W.QPushButton('Cancel');cancel.setDefault(True);cancel.clicked.connect(self.reject);buttons.addWidget(cancel);quit=W.QPushButton('Quit');quit.clicked.connect(lambda:self.done(1));buttons.addWidget(quit);layout.addLayout(buttons)
