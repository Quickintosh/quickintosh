"""Render the production title buttons and exclusive hover states offscreen."""
import os,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'modules/quickintosh/activity-monitor'))
with tempfile.TemporaryDirectory(prefix='qi-traffic-') as home:
 os.environ.update(HOME=home,XDG_CONFIG_HOME=home,QT_QPA_PLATFORM='offscreen')
 from PySide6 import QtWidgets as W,QtCore as C,QtGui as G,QtTest as T
 from controls import TrafficButton
 app=W.QApplication([]);window=W.QWidget();window.setStyleSheet('background:#303033');window.resize(140,50);layout=W.QHBoxLayout(window);layout.setContentsMargins(12,12,12,12);layout.setSpacing(6);buttons=[TrafficButton(k) for k in ['close','minimize','maximize']]
 for b in buttons:layout.addWidget(b)
 layout.addStretch();window.show();app.processEvents();out=G.QImage(640,100,G.QImage.Format_RGB32);out.fill(G.QColor('#202023'));p=G.QPainter(out);p.setPen(G.QColor('white'))
 for index,title in enumerate(['Sem hover','Fechar','Minimizar','Maximizar']):
  T.QTest.mouseMove(window,C.QPoint(1,1) if index==0 else buttons[index-1].geometry().center());app.processEvents();p.drawText(index*160+10,20,title);p.drawPixmap(index*160+10,35,window.grab())
 p.end();directory=ROOT/'docs/reviews/activity-monitor';directory.mkdir(parents=True,exist_ok=True);out.save(str(directory/'traffic-hover.png'));window.close()
