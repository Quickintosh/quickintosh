#!/usr/bin/env python3
"""Quickintosh Activity Monitor: retained native Qt window and background sampling."""
import os,sys,json
from pathlib import Path
from PySide6 import QtCore as C,QtGui as G,QtWidgets as W,QtNetwork as N
from backend import Sampler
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
 def __init__(self):super().__init__();self.rows=[];self.tab='CPU';self.sortcol=1;self.desc=True;self.query='';self.scope='All Processes'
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
  if role==C.Qt.ToolTipRole and key is None:return 'Not available from Linux per-process counters.'
  if role==C.Qt.DisplayRole:
   if key is None:return '—'
   v=r.get(key)
   if key=='kind':return 'Linux'
   if key=='cpu':return f'{v:.1f}'
   if key=='time':return f'{int(v)//60}:{v%60:05.2f}'
   if key in ('memory','read','write'):return size(v)
   return str(v)
 def sort(self,c,order):self.sortcol=c;self.desc=order==C.Qt.DescendingOrder;self.update()
class Graph(W.QWidget):
 def __init__(self):super().__init__();self.values=[];self.setFixedSize(190,76)
 def paintEvent(self,e):
  p=G.QPainter(self);p.setRenderHint(G.QPainter.Antialiasing);p.fillRect(self.rect(),G.QColor('#ffffff'));p.setPen(G.QColor('#c8c8c8'));p.drawRect(self.rect().adjusted(0,0,-1,-1))
  for channel,color in [(1,'#52c5fa'),(0,'#ff625a')]:
   path=G.QPainterPath();path.moveTo(0,self.height())
   for j,v in enumerate(self.values):path.lineTo(j*self.width()/89,self.height()-min(100,v[channel])*self.height()/100)
   path.lineTo(max(0,len(self.values)-1)*self.width()/89,self.height());path.closeSubpath();c=G.QColor(color);c.setAlpha(80);p.fillPath(path,c);p.setPen(G.QColor(color));p.drawPath(path)
class Monitor(W.QMainWindow):
 request=C.Signal()
 def __init__(self):
  super().__init__();self.setWindowTitle('Activity Monitor');self.resize(1120,600);self.setMinimumSize(850,440);self.stats={};self.history={k:[] for k in TABS};self.busy=False;self.paused=False
  central=W.QWidget();self.setCentralWidget(central);layout=W.QVBoxLayout(central);layout.setContentsMargins(12,8,12,12);layout.setSpacing(6)
  bar=W.QHBoxLayout();bar.setSpacing(8)
  for color,action in [('#ff5f57',self.close),('#febc2e',self.showMinimized),('#28c840',lambda:self.showNormal() if self.isMaximized() else self.showMaximized())]:
   light=W.QPushButton();light.setFixedSize(14,14);light.setStyleSheet(f'background:{color};border:0;border-radius:7px');light.clicked.connect(action);bar.addWidget(light)
  bar.addSpacing(18);title=W.QVBoxLayout();title.setSpacing(0);label=W.QLabel('Activity Monitor');label.setStyleSheet('font-weight:600;font-size:14px');title.addWidget(label);self.subtitle=W.QLabel('All Processes');self.subtitle.setStyleSheet('color:#777;font-size:11px');title.addWidget(self.subtitle);bar.addLayout(title);bar.addSpacing(24)
  self.stop=W.QPushButton('⊗');self.info=W.QPushButton('ⓘ');menuButton=W.QPushButton('••• ⌄')
  for b in [self.stop,self.info,menuButton]:b.setFixedSize(35,34);bar.addWidget(b)
  self.stop.setToolTip('Quit Process');self.info.setToolTip('Inspect Process');menuButton.setToolTip('View options');self.stop.clicked.connect(self.quit_process);self.info.clicked.connect(self.inspect)
  menu=W.QMenu(self);menuButton.setMenu(menu)
  for scope in ['All Processes','My Processes','Active Processes']:
   a=menu.addAction(scope);a.triggered.connect(lambda checked=False,s=scope:self.scope(s))
  menu.addSeparator();pause=menu.addAction('Pause Updates');pause.setCheckable(True);pause.toggled.connect(lambda v:setattr(self,'paused',v))
  freq=menu.addMenu('Update Frequency')
  for label,ms in [('Very Often (1 sec)',1000),('Often (2 sec)',2000),('Normally (5 sec)',5000)]:freq.addAction(label).triggered.connect(lambda checked=False,v=ms:self.timer.setInterval(v))
  bar.addSpacing(12);self.tabs=W.QTabBar();self.tabs.setExpanding(False)
  for tab in TABS:self.tabs.addTab(tab)
  self.tabs.currentChanged.connect(self.change_tab);bar.addWidget(self.tabs);bar.addStretch();self.search=W.QLineEdit();self.search.setPlaceholderText('Search');self.search.setClearButtonEnabled(True);self.search.setMaximumWidth(220);self.search.textChanged.connect(self.search_rows);bar.addWidget(self.search);layout.addLayout(bar);layout.setStretch(0,0);bar.setContentsMargins(0,8,0,12)
  self.model=Model();self.table=W.QTableView();self.table.setModel(self.model);self.table.setAlternatingRowColors(True);self.table.setSelectionBehavior(W.QAbstractItemView.SelectRows);self.table.setSelectionMode(W.QAbstractItemView.SingleSelection);self.table.setEditTriggers(W.QAbstractItemView.NoEditTriggers);self.table.verticalHeader().hide();self.table.verticalHeader().setDefaultSectionSize(25);self.table.setShowGrid(False);self.table.setSortingEnabled(True);self.table.sortByColumn(1,C.Qt.DescendingOrder);self.table.horizontalHeader().setDefaultAlignment(C.Qt.AlignLeft|C.Qt.AlignVCenter);self.table.horizontalHeader().setStretchLastSection(True);self.table.doubleClicked.connect(self.inspect);layout.addWidget(self.table,1)
  footer=W.QHBoxLayout();footer.addStretch();self.left=W.QLabel();self.left.setFixedWidth(205);self.left.setTextFormat(C.Qt.RichText);footer.addWidget(self.left);graphcol=W.QVBoxLayout();self.graphTitle=W.QLabel('CPU LOAD');self.graphTitle.setAlignment(C.Qt.AlignCenter);self.graphTitle.setStyleSheet('color:#888;font-size:10px;font-weight:600');graphcol.addWidget(self.graphTitle);self.graph=Graph();graphcol.addWidget(self.graph);footer.addLayout(graphcol);self.right=W.QLabel();self.right.setFixedWidth(210);footer.addWidget(self.right);footer.addStretch();layout.addLayout(footer)
  self.thread=C.QThread(self);self.worker=Worker();self.worker.moveToThread(self.thread);self.request.connect(self.worker.collect);self.worker.ready.connect(self.receive);self.worker.failed.connect(self.error);self.thread.start();self.timer=C.QTimer(self);self.timer.timeout.connect(self.refresh);self.timer.start(2000);self.refresh();self.resize_columns()
  G.QShortcut(G.QKeySequence('Ctrl+F'),self,activated=self.search.setFocus);G.QShortcut(G.QKeySequence('Ctrl+W'),self,activated=self.close)
 def resize_columns(self):
  self.table.setColumnWidth(0,300)
  for i in range(1,self.model.columnCount()):self.table.setColumnWidth(i,78)
 def change_tab(self,i):self.model.tab=TABS[i];self.model.sortcol=1;self.model.update();self.resize_columns();self.summary()
 def scope(self,s):self.model.scope=s;self.subtitle.setText(s);self.model.update()
 def search_rows(self,s):self.model.query=s;self.model.update()
 def refresh(self):
  if not self.busy and not self.paused and not self.isMinimized():self.busy=True;self.request.emit()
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
  self.graph.setVisible(self.model.tab!='Energy')
  self.graphTitle.setVisible(self.model.tab!='Energy')
  values=self.history[self.model.tab];peak=max(1,max((max(v) for v in values),default=1)) if self.model.tab in ('Disk','Network') else 100;self.graph.values=[(a/peak*100,b/peak*100) for a,b in values];self.graph.update()
  tab=self.model.tab;self.graphTitle.setText({'CPU':'CPU LOAD','Memory':'MEMORY USED','Energy':'CPU LOAD','Disk':'DISK ACTIVITY','Network':'NETWORK ACTIVITY'}[tab])
  if tab=='CPU':self.left.setText(f'System: <font color="#ff453a">{s["system"]:.2f}%</font><br>User: <font color="#32b9f6">{s["user"]:.2f}%</font><br>Idle: {s["idle"]:.2f}%');self.right.setText(f'Threads: {s["threads"]:,}\nProcesses: {s["processes"]:,}')
  elif tab=='Memory':
   m=s['memory'];self.left.setText(f'Physical Memory: {size(m["total"])}<br>Memory Used: {size(m["total"]-m["available"])}<br>Cached Files: {size(m.get("cached",0))}');self.right.setText(f'Available: {size(m["available"])}\nSwap Used: {size(s["swap"]["used"])}')
  elif tab=='Disk':self.left.setText(f'Data read/sec: {size(s["read"])}<br>Data written/sec: {size(s["write"])}');self.right.setText(f'Processes: {s["processes"]:,}')
  elif tab=='Network':self.left.setText(f'Data received/sec: {size(s["received"])}<br>Data sent/sec: {size(s["sent"])}');self.right.setText('Per-process network counters\nare unavailable on this system.')
  else:self.left.setText('Energy Impact: —<br>12 hr Power: —');self.right.setText('Per-process energy counters\nare unavailable on this system.')
 def current(self):
  i=self.table.currentIndex();return self.model.rows[i.row()] if i.isValid() and i.row()<len(self.model.rows) else None
 def inspect(self,*args):
  r=self.current()
  if not r:return
  box=W.QMessageBox(self);box.setWindowTitle(r['name']);box.setText(f'{r["name"]} ({r["pid"]})');box.setInformativeText(f'User: {r["user"]}\nCPU: {r["cpu"]:.1f}%\nMemory: {size(r["memory"])}\nThreads: {r["threads"]}\nStatus: {r["status"]}\nBytes Read: {size(r["read"])}\nBytes Written: {size(r["write"])}');box.exec()
 def quit_process(self):
  r=self.current()
  if not r:return
  box=W.QMessageBox(self);box.setWindowTitle('Quit Process');box.setText(f'Are you sure you want to quit “{r["name"]}”?');box.setInformativeText('Unsaved changes may be lost.');cancel=box.addButton(W.QMessageBox.Cancel);quit=box.addButton('Quit',W.QMessageBox.AcceptRole);force=box.addButton('Force Quit',W.QMessageBox.DestructiveRole);box.setDefaultButton(cancel);box.exec()
  if box.clickedButton() not in [quit,force]:return
  try:self.worker.sampler.terminate(r,box.clickedButton()==force)
  except Exception as e:W.QMessageBox.warning(self,'Cannot Quit Process',str(e))
 def mousePressEvent(self,event):
  if event.button()==C.Qt.LeftButton and event.position().y()<65 and self.windowHandle():self.windowHandle().startSystemMove()
  super().mousePressEvent(event)
 def closeEvent(self,event):self.timer.stop();self.thread.quit();self.thread.wait(5000);super().closeEvent(event)
def main():
 app=W.QApplication(sys.argv);app.setApplicationName('Activity Monitor');app.setDesktopFileName('org.quickintosh.ActivityMonitor');font=G.QFont('SF Pro Text');font.setPixelSize(12);app.setFont(font);app.setStyle('Fusion');app.setStyleSheet('''QMainWindow,QWidget{background:#fafafa;color:#242424;font-size:12px}QPushButton{background:#fff;border:0;border-radius:16px;font-size:20px}QPushButton:hover{background:#e5e5e7}QLineEdit{background:white;border:1px solid #eee;border-radius:17px;padding:8px 12px}QTabBar::tab{background:#fff;padding:8px 17px;border:0}QTabBar::tab:selected{background:#e4e4e6;border-radius:15px}QTableView{background:white;alternate-background-color:#f3f3f3;border:0;selection-background-color:#287cf5;selection-color:white}QHeaderView::section{background:#fafafa;border:0;border-bottom:1px solid #d6d6d6;padding:5px;font-size:11px}QLabel{background:transparent}QScrollBar:vertical{background:transparent;width:8px;margin:2px}QScrollBar::handle:vertical{background:#bdbdbd;min-height:24px;border-radius:4px}QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}QScrollBar:horizontal{background:transparent;height:8px}QScrollBar::handle:horizontal{background:#bdbdbd;min-width:24px;border-radius:4px}QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal{width:0}QMenu{background:#fafafaf0;border:1px solid #ddd;padding:5px}QMenu::item{padding:5px 18px}QMenu::item:selected{background:#287cf5;color:white}''');
 server=N.QLocalServer();socket=N.QLocalSocket();socket.connectToServer('quickintosh-activity-'+str(os.getuid()))
 if '--capture' not in sys.argv and socket.waitForConnected(150):socket.write(b'open');socket.waitForBytesWritten(150);return 0
 if '--capture' not in sys.argv:
  N.QLocalServer.removeServer('quickintosh-activity-'+str(os.getuid()));server.listen('quickintosh-activity-'+str(os.getuid()))
 window=Monitor();window.show()
 def activate():
  peer=server.nextPendingConnection()
  if peer:peer.deleteLater()
  window.showNormal();window.raise_();window.activateWindow()
 server.newConnection.connect(activate)
 if '--capture' in sys.argv:
  out=Path(sys.argv[sys.argv.index('--capture')+1]);out.mkdir(parents=True,exist_ok=True)
  def captures():
   for i,name in enumerate(TABS):window.tabs.setCurrentIndex(i);app.processEvents();window.grab().save(str(out/(name.lower()+'.png')))
   window.close();app.quit()
  C.QTimer.singleShot(2600,captures)
 return app.exec()
if __name__=='__main__':sys.exit(main())
