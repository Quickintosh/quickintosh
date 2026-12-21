#!/usr/bin/env python3
"""Quickintosh Activity Monitor: retained native Qt window and background sampling."""
import os,sys,json
from pathlib import Path
from PySide6 import QtCore as C,QtGui as G,QtWidgets as W,QtNetwork as N
from backend import Sampler
from theme import Theme
from controls import Segments,Rows,TrafficButton
from dialogs import Inspector,ConfirmQuit
from native_windows import NativeWindow
TABS=['CPU','Memory','Energy','Disk','Network']
def size(n):
 if n is None:return '—'
 for unit in ['B','KB','MB','GB','TB']:
  if abs(n)<1024:return f'{n:.1f} {unit}'
  n/=1024
class Worker(C.QObject):
 ready=C.Signal(object,object);failed=C.Signal(str)
 def __init__(self):super().__init__();self.sampler=Sampler()
 @C.Slot()
 def collect(self):
  try:self.ready.emit(*self.sampler.sample())
  except Exception as e:self.failed.emit(str(e))
class Model(C.QAbstractTableModel):
 def __init__(self):super().__init__();self.rows=[];self.tab='CPU';self.sortcol=1;self.desc=True;self.query='';self.scope='All Processes';self.icons={}
 def columns(self):return {'CPU':[('Process Name','name'),('% CPU','cpu'),('CPU Time','time'),('Threads','threads'),('Idle Wake Ups',None),('Kind','kind'),('% GPU',None),('GPU Time',None),('PID','pid'),('User','user')],'Memory':[('Process Name','name'),('Memory','memory'),('Threads','threads'),('PID','pid'),('User','user')],'Energy':[('Process Name','name'),('Energy Impact',None),('12 hr Power',None),('App Nap',None),('User','user')],'Disk':[('Process Name','name'),('Bytes Written','write'),('Bytes Read','read'),('PID','pid'),('User','user')],'Network':[('Process Name','name'),('Sent Bytes',None),('Rcvd Bytes',None),('PID','pid'),('User','user')]}[self.tab]
 def update(self,rows=None):
  if rows is not None:self.source=rows
  self.beginResetModel();self.rows=[r for r in getattr(self,'source',[]) if self.query.lower() in (r['name']+' '+str(r['pid'])+' '+r['user']).lower() and (self.scope!='My Processes' or r['uid']==os.getuid()) and (self.scope!='Active Processes' or r['cpu']>.1)]
  key=self.columns()[min(self.sortcol,len(self.columns())-1)][1]
  if key:self.rows.sort(key=lambda r:r.get(key) or 0,reverse=self.desc)
  self.endResetModel()
 def rowCount(self,parent=C.QModelIndex()):return 0 if parent.isValid() else len(self.rows)
 def columnCount(self,parent=C.QModelIndex()):return len(self.columns())
 def headerData(self,n,o,role=C.Qt.DisplayRole):return self.columns()[n][0] if o==C.Qt.Horizontal and role==C.Qt.DisplayRole else None
 def data(self,i,role=C.Qt.DisplayRole):
  if not i.isValid():return None
  r=self.rows[i.row()];key=self.columns()[i.column()][1]
  if role==C.Qt.TextAlignmentRole:return int(C.Qt.AlignVCenter | (C.Qt.AlignLeft if i.column()==0 or key=='user' else C.Qt.AlignRight))
  if role==C.Qt.DecorationRole and key=='name':
   name={'discordcanary':'discord','discord':'discord','spotify':'spotify','nautilus':'org.gnome.Nautilus','kitty':'kitty'}.get(r['name'].lower().lstrip('.'))
   if r['pid']==os.getpid():name='utilities-system-monitor'
   if name and name not in self.icons:self.icons[name]=G.QIcon.fromTheme(name)
   return self.icons.get(name)
  if role==C.Qt.ToolTipRole and key=='name':return r['name']
  if role==C.Qt.ToolTipRole and key is None:return 'Not available from Linux per-process counters.'
  if role==C.Qt.DisplayRole:
   if key is None:return '—'
   v=r.get(key)
   if key=='name' and r['pid']==os.getpid():return 'Activity Monitor'
   if key=='kind':return 'Linux'
   if key=='cpu':return f'{v:.1f}'
   if key=='time':return f'{int(v)//60}:{v%60:05.2f}'
   if key in ('memory','read','write'):return size(v)
   return str(v)
 def sort(self,c,order):self.sortcol=c;self.desc=order==C.Qt.DescendingOrder;self.update()
class Graph(W.QWidget):
 def __init__(self):super().__init__();self.values=[];self.colors=[(1,"#52c5fa"),(0,"#ff625a")];self.setFixedSize(184,65)
 def paintEvent(self,e):
  p=G.QPainter(self);p.setRenderHint(G.QPainter.Antialiasing);p.fillRect(self.rect(),self.palette().color(G.QPalette.Base));p.setPen(self.palette().color(G.QPalette.Mid));p.drawRect(self.rect().adjusted(0,0,-1,-1))
  for channel,color in self.colors:
   path=G.QPainterPath();path.moveTo(0,self.height())
   for j,v in enumerate([(0,0)]*(90-len(self.values))+self.values):path.lineTo(j*self.width()/89,self.height()-min(100,v[channel])*self.height()/100)
   path.lineTo(self.width(),self.height());path.closeSubpath();c=G.QColor(color);c.setAlpha(80);p.fillPath(path,c);p.setPen(G.QColor(color));p.drawPath(path)
class Monitor(W.QMainWindow):
 request=C.Signal()
 def __init__(self):
  super().__init__();self.setWindowTitle('Activity Monitor');self.resize(1102,528);self.setMinimumSize(850,440);self.stats={};self.history={k:[] for k in TABS};self.busy=False;self.paused=False
  self.nativeWindow=NativeWindow(self);self.nativeWindow.failed.connect(lambda message:self.statusBar().showMessage(message,6000))
  central=W.QWidget();self.setCentralWidget(central);layout=W.QVBoxLayout(central);central.setObjectName("surface");layout.setContentsMargins(0,0,0,14);layout.setSpacing(0)
  toolbar=W.QWidget();toolbar.setObjectName("toolbar");toolbar.setFixedHeight(57);bar=W.QHBoxLayout(toolbar);bar.setSpacing(8);bar.setContentsMargins(20,8,8,8)
  self.trafficButtons=[]
  for kind,action in [('close',self.close),('minimize',self.nativeWindow.minimize),('maximize',self.nativeWindow.toggle_maximize)]:
   light=TrafficButton(kind);light.clicked.connect(action);self.trafficButtons.append(light);bar.addWidget(light)
  self.nativeWindow.maximizedChanged.connect(self.trafficButtons[2].setMaximized);self.trafficButtons[2].entered.connect(self.nativeWindow.refresh_maximized)
  bar.addSpacing(18);title=W.QVBoxLayout();title.setSpacing(0);label=W.QLabel('Activity Monitor');self.titleLabel=label;label.setStyleSheet('font-weight:600;font-size:14px');title.addWidget(label);self.subtitle=W.QLabel('All Processes');self.subtitle.setObjectName('subtitle');self.subtitle.setStyleSheet('font-size:11px');title.addWidget(self.subtitle);bar.addLayout(title);bar.addSpacing(24)
  self.stop=W.QPushButton('⊗');self.info=W.QPushButton('ⓘ');menuButton=W.QPushButton('⋯');self.optionsButton=menuButton
  for b in [self.stop,self.info,menuButton]:b.setFixedSize(32,32);b.setStyleSheet('font-size:19px;padding:0');bar.addWidget(b)
  self.stop.setToolTip('Quit Process');self.info.setToolTip('Inspect Process');menuButton.setToolTip('View options');self.stop.clicked.connect(self.quit_process);self.info.clicked.connect(self.inspect)
  menu=W.QMenu(self);menuButton.setMenu(menu);menuButton.setStyleSheet('QPushButton{font-size:21px;padding:0;min-height:0}QPushButton::menu-indicator{image:none;width:0;height:0}')
  for scope in ['All Processes','My Processes','Active Processes']:
   a=menu.addAction(scope);a.triggered.connect(lambda checked=False,s=scope:self.scope(s))
  menu.addSeparator();pause=menu.addAction('Pause Updates');pause.setCheckable(True);pause.toggled.connect(lambda v:setattr(self,'paused',v))
  freq=menu.addMenu('Update Frequency')
  for label,ms in [('Very Often (1 sec)',1000),('Often (2 sec)',2000),('Normally (5 sec)',5000)]:freq.addAction(label).triggered.connect(lambda checked=False,v=ms:self.timer.setInterval(v))
  bar.addSpacing(12);self.tabs=Segments();self.tabs.setExpanding(False)
  for tab in TABS:self.tabs.addTab(tab)
  self.tabs.currentChanged.connect(self.change_tab);self.tabs.setFixedWidth(390);bar.addWidget(self.tabs);bar.addStretch();self.search=W.QLineEdit();self.search.setPlaceholderText('Search');self.search.setClearButtonEnabled(True);self.search.setFixedWidth(270);self.search.textChanged.connect(self.search_rows);bar.addWidget(self.search);layout.addWidget(toolbar)
  self.model=Model();self.table=W.QTableView();self.table.setModel(self.model);self.table.setItemDelegate(Rows(self.table));self.table.setAlternatingRowColors(True);self.table.setSelectionBehavior(W.QAbstractItemView.SelectRows);self.table.setSelectionMode(W.QAbstractItemView.SingleSelection);self.table.setEditTriggers(W.QAbstractItemView.NoEditTriggers);self.table.verticalHeader().hide();self.table.verticalHeader().setDefaultSectionSize(24);self.table.setShowGrid(False);self.table.setHorizontalScrollMode(W.QAbstractItemView.ScrollPerPixel);self.table.setHorizontalScrollBarPolicy(C.Qt.ScrollBarAsNeeded);self.table.setSortingEnabled(True);self.table.sortByColumn(1,C.Qt.DescendingOrder);self.table.horizontalHeader().setDefaultAlignment(C.Qt.AlignLeft|C.Qt.AlignVCenter);self.table.horizontalHeader().setStretchLastSection(True);self.table.horizontalHeader().setContextMenuPolicy(C.Qt.CustomContextMenu);self.table.horizontalHeader().customContextMenuRequested.connect(self.columns_menu);self.table.doubleClicked.connect(self.inspect);tableFrame=W.QWidget();tableLayout=W.QVBoxLayout(tableFrame);tableLayout.setContentsMargins(10,0,10,0);tableLayout.setSpacing(0);tableLayout.addWidget(self.table);layout.addWidget(tableFrame,1)
  self.footer=W.QFrame();self.footer.setObjectName("summary");self.footer.setFixedSize(594,94);footer=W.QHBoxLayout(self.footer);footer.setContentsMargins(10,4,10,4);footer.setSpacing(6);self.left=W.QLabel();self.left.setFixedWidth(174);self.left.setTextFormat(C.Qt.RichText);self.left.setAlignment(C.Qt.AlignTop);footer.addWidget(self.left);divider=W.QFrame();divider.setObjectName("divider");divider.setFixedWidth(1);footer.addWidget(divider);graphcol=W.QVBoxLayout();self.graphTitle=W.QLabel('CPU LOAD');self.graphTitle.setAlignment(C.Qt.AlignCenter);self.graphTitle.setObjectName('graphTitle');self.graphTitle.setStyleSheet('font-size:9px;font-weight:600');graphcol.addWidget(self.graphTitle);self.graph=Graph();graphcol.setSpacing(3);graphcol.setContentsMargins(0,0,0,0);graphcol.addWidget(self.graph);footer.addLayout(graphcol);divider=W.QFrame();divider.setObjectName("divider");divider.setFixedWidth(1);footer.addWidget(divider);self.right=W.QLabel();self.right.setFixedWidth(174);self.right.setTextFormat(C.Qt.RichText);self.right.setAlignment(C.Qt.AlignTop);footer.addWidget(self.right);footerRow=W.QHBoxLayout();footerRow.setContentsMargins(0,12,0,0);footerRow.addStretch();footerRow.addWidget(self.footer);footerRow.addStretch();layout.addLayout(footerRow)
  self.stop.setEnabled(False);self.info.setEnabled(False);self.table.selectionModel().selectionChanged.connect(self.update_actions);app=W.QApplication.instance();
  if not hasattr(app,"theme"):app.theme=Theme(app)
  app.theme.changed.connect(self.update_theme);self.thread=C.QThread(self);self.worker=Worker();self.worker.moveToThread(self.thread);self.request.connect(self.worker.collect);self.worker.ready.connect(self.receive);self.worker.failed.connect(self.error);self.thread.start();self.timer=C.QTimer(self);self.timer.timeout.connect(self.refresh);self.timer.start(2000);self.refresh();self.resize_columns()
  self.dragOrigin=None
  self.zoomShortcut=G.QShortcut(G.QKeySequence('F11'),self,activated=self.nativeWindow.toggle_maximize)
  self.zoomShortcut.setAutoRepeat(False)
  G.QShortcut(G.QKeySequence('Ctrl+F'),self,activated=self.search.setFocus);G.QShortcut(G.QKeySequence('Ctrl+W'),self,activated=self.close)
 def update_actions(self,*args):
  selected=self.current() is not None;self.stop.setEnabled(selected);self.info.setEnabled(selected)
 def update_theme(self):
  self.graph.update();self.table.viewport().update();self.table.horizontalHeader().viewport().update()
 def columns_menu(self,pos):
  menu=W.QMenu(self)
  for i,(name,key) in enumerate(self.model.columns()):
   action=menu.addAction(name);action.setCheckable(True);action.setChecked(not self.table.isColumnHidden(i));action.setEnabled(i!=0);action.toggled.connect(lambda checked,c=i:self.table.setColumnHidden(c,not checked))
  menu.exec(self.table.horizontalHeader().mapToGlobal(pos))
 def resize_columns(self):
  self.table.setColumnWidth(0,330)
  for i in range(self.model.columnCount()):self.table.setColumnHidden(i,self.model.tab=="CPU" and i==9)
  for i in range(1,self.model.columnCount()):self.table.setColumnWidth(i,[330,90,90,78,118,88,80,90,84,110][i] if self.model.tab=="CPU" else 140)
 def change_tab(self,i):self.model.tab=TABS[i];self.model.sortcol=1;self.model.update();self.resize_columns();self.summary()
 def scope(self,s):self.model.scope=s;self.subtitle.setText(s);self.model.update()
 def search_rows(self,s):self.model.query=s;self.model.update()
 def refresh(self):
  if not self.busy and not self.paused and not self.nativeWindow.hidden and not self.isMinimized():self.busy=True;self.request.emit()
 def error(self,s):self.busy=False;self.statusBar().showMessage(s,6000)
 def receive(self,rows,stats):
  selected=self.current();pid=selected['pid'] if selected else None;self.busy=False;self.stats=stats;scroll=self.table.verticalScrollBar().value();self.model.update(rows);self.table.verticalScrollBar().setValue(scroll)
  if pid:
   for i,r in enumerate(self.model.rows):
    if r['pid']==pid:self.table.selectRow(i);break
  pairs={'CPU':(stats['system'],stats['system']+stats['user']),'Memory':(0,100*(stats['memory']['total']-stats['memory']['available'])/stats['memory']['total']),'Disk':(stats['write'],stats['read']),'Network':(stats['sent'],stats['received'])}
  for name,pair in pairs.items():self.history[name]=(self.history[name]+[pair])[-90:]
  if self.model.tab in ('Disk','Network'):
   values=self.history[self.model.tab];peak=max(1,max(max(v) for v in values));self.graph.values=[(a/peak*100,b/peak*100) for a,b in values]
  self.summary()
 def summary(self):
  s=self.stats
  if not s:return
  self.graph.colors=[(1,'#34c759')] if self.model.tab=='Memory' else [(1,'#52c5fa'),(0,'#ff625a')];self.graph.setVisible(self.model.tab!='Energy')
  self.graphTitle.setVisible(self.model.tab!='Energy')
  values=self.history[self.model.tab];peak=max(1,max((max(v) for v in values),default=1)) if self.model.tab in ('Disk','Network') else 100;self.graph.values=[(a/peak*100,b/peak*100) for a,b in values];self.graph.update()
  tab=self.model.tab;self.graphTitle.setText({'CPU':'CPU LOAD','Memory':'MEMORY USED','Energy':'CPU LOAD','Disk':'DISK ACTIVITY','Network':'NETWORK ACTIVITY'}[tab])
  if tab=='CPU':self.left.setText(f'<table width="174" cellspacing="2"><tr><td>System:</td><td align="right"><font color="#ff453a">{s["system"]:.2f}%</font></td></tr><tr><td>User:</td><td align="right"><font color="#32b9f6">{s["user"]:.2f}%</font></td></tr><tr><td>Idle:</td><td align="right">{s["idle"]:.2f}%</td></tr></table>');self.right.setText(f'<table width="174"><tr><td>Threads:</td><td align="right">{s["threads"]:,}</td></tr><tr><td>Processes:</td><td align="right">{s["processes"]:,}</td></tr></table>')
  elif tab=='Memory':
   m=s['memory'];self.left.setText(f'Physical Memory: {size(m["total"])}<br>Memory Used: {size(m["total"]-m["available"])}<br>Cached Files: {size(m.get("cached",0))}');self.right.setText(f'Available: {size(m["available"])}<br>Swap Used: {size(s["swap"]["used"])}')
  elif tab=='Disk':self.left.setText(f'Data read/sec: {size(s["read"])}<br>Data written/sec: {size(s["write"])}');self.right.setText(f'Processes: {s["processes"]:,}')
  elif tab=='Network':self.left.setText(f'Data received/sec: {size(s["received"])}<br>Data sent/sec: {size(s["sent"])}');self.right.setText('Per-process network counters<br>are unavailable on this system.')
  else:self.left.setText('Energy Impact: —<br>12 hr Power: —');self.right.setText('Per-process energy counters<br>are unavailable on this system.')
 def current(self):
  i=self.table.currentIndex();return self.model.rows[i.row()] if i.isValid() and i.row()<len(self.model.rows) else None
 def inspect(self,*args):
  r=self.current()
  if not r:return
  Inspector(r,self,size).exec()
 def quit_process(self,row=None):
  r=row if isinstance(row,dict) else self.current()
  if not r:return
  decision=ConfirmQuit(r,self).exec()
  if decision not in (1,2):return
  try:self.worker.sampler.terminate(r,decision==2)
  except Exception as e:W.QMessageBox.warning(self,'Cannot Quit Process',str(e))
 def resizeEvent(self,event):
  super().resizeEvent(event)
  if hasattr(self,"tabs"):
   self.search.setFixedWidth(150 if self.width()<1040 else 270);self.tabs.setFixedWidth(330 if self.width()<1040 else 390);self.titleLabel.setVisible(self.width()>=960);self.subtitle.setVisible(self.width()>=960)
 def mousePressEvent(self,event):
  if event.button()==C.Qt.LeftButton and event.position().y()<57:
   self.dragOrigin=event.position()
   return
  super().mousePressEvent(event)
 def mouseMoveEvent(self,event):
  if self.dragOrigin is not None and event.buttons() & C.Qt.LeftButton:
   if (event.position()-self.dragOrigin).manhattanLength()>=W.QApplication.startDragDistance():
    self.dragOrigin=None
    if self.windowHandle():self.windowHandle().startSystemMove()
   return
  super().mouseMoveEvent(event)
 def mouseReleaseEvent(self,event):
  self.dragOrigin=None
  super().mouseReleaseEvent(event)
 def mouseDoubleClickEvent(self,event):
  if event.button()==C.Qt.LeftButton and event.position().y()<57:
   self.dragOrigin=None
   self.nativeWindow.toggle_maximize()
   return
  super().mouseDoubleClickEvent(event)
 def closeEvent(self,event):self.nativeWindow.cleanup();self.timer.stop();self.thread.quit();self.thread.wait(5000);super().closeEvent(event)
def main():
 app=W.QApplication(sys.argv);app.setApplicationName('Activity Monitor');app.setApplicationDisplayName('Activity Monitor');app.setDesktopFileName('org.quickintosh.ActivityMonitor');font=G.QFont('SF Pro Text');font.setPixelSize(12);app.setFont(font);app.setStyle('Fusion');app.theme=Theme(app);
 server=N.QLocalServer();socket=N.QLocalSocket();socket.connectToServer('quickintosh-activity-'+str(os.getuid()))
 if '--capture' not in sys.argv and socket.waitForConnected(150):socket.write(b'open');socket.waitForBytesWritten(150);return 0
 if '--capture' not in sys.argv:
  N.QLocalServer.removeServer('quickintosh-activity-'+str(os.getuid()));server.listen('quickintosh-activity-'+str(os.getuid()))
 window=Monitor();window.show()
 from appmenu import AppMenu
 window.nativeMenu=AppMenu([
  ('File',[('Inspect Process',window.inspect),('Quit Process',window.quit_process),('',None),('Close Window',window.close)]),
  ('Edit',[('Find',window.search.setFocus),('Copy',lambda: app.clipboard().setText('\t'.join(str(window.model.data(window.model.index(window.table.currentIndex().row(),i))) for i in range(window.model.columnCount()))) if window.table.currentIndex().isValid() else None)]),
  ('View',[(name,lambda i=i:window.tabs.setCurrentIndex(i)) for i,name in enumerate(TABS)]+[('',None),('All Processes',lambda:window.scope('All Processes')),('My Processes',lambda:window.scope('My Processes')),('Active Processes',lambda:window.scope('Active Processes')),('Pause Updates',lambda:setattr(window,'paused',not window.paused))]),
  ('Window',[('Minimize',window.nativeWindow.minimize),('Zoom',window.nativeWindow.toggle_maximize)])],window)
 def sync_menu(*args):
  for label in ['Inspect Process','Quit Process','Copy']:window.nativeMenu.set_enabled(label,window.table.currentIndex().isValid())
 window.table.selectionModel().selectionChanged.connect(sync_menu);sync_menu()
 def activate():
  peer=server.nextPendingConnection()
  if peer:peer.deleteLater()
  window.nativeWindow.activate()
 server.newConnection.connect(activate)
 if '--capture' in sys.argv:
  out=Path(sys.argv[sys.argv.index('--capture')+1]);out.mkdir(parents=True,exist_ok=True)
  def captures():
   window.paused=True
   for i,name in enumerate(TABS):window.tabs.setCurrentIndex(i);app.processEvents();window.grab().save(str(out/(name.lower()+'.png')))
   window.tabs.setCurrentIndex(0);window.table.selectRow(0);app.processEvents();window.grab().save(str(out/'selected.png'))
   def dialog_capture(name):
    dialog=app.activeModalWidget()
    if dialog:dialog.grab().save(str(out/name));dialog.reject()
   C.QTimer.singleShot(120,lambda:dialog_capture('inspector.png'));window.inspect()
   C.QTimer.singleShot(120,lambda:dialog_capture('quit-confirmation.png'));window.quit_process()
   window.search.setText('no-process-matches-this-search');app.processEvents();window.grab().save(str(out/'empty-search.png'))
   window.search.clear();window.resize(850,440);app.processEvents();window.grab().save(str(out/'compact.png'))
   window.close();app.quit()
  C.QTimer.singleShot(2600,captures)
 return app.exec()
if __name__=='__main__':sys.exit(main())
