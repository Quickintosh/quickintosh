"""Native retained controls matching the compact Tahoe toolbar and process rows."""
from PySide6 import QtCore as C,QtGui as G,QtWidgets as W

class Segments(W.QFrame):
 currentChanged=C.Signal(int)
 def __init__(self):
  super().__init__();self.buttons=[];self.index=0;self.setObjectName('segments');self.row=W.QHBoxLayout(self);self.row.setContentsMargins(4,3,4,3);self.row.setSpacing(1);self.setFixedHeight(35)
 def addTab(self,text):
  i=len(self.buttons);b=W.QPushButton(text);b.setCheckable(True);b.setChecked(i==0);b.setObjectName('segment');b.setFixedHeight(28);b.setMinimumWidth(65);b.clicked.connect(lambda:self.setCurrentIndex(i));self.buttons.append(b);self.row.addWidget(b)
 def setCurrentIndex(self,i):
  if i==self.index:return
  self.index=i
  for n,b in enumerate(self.buttons):b.setChecked(n==i)
  self.currentChanged.emit(i)
 def currentIndex(self):return self.index
 def setExpanding(self,value):pass

class Rows(W.QStyledItemDelegate):
 def paint(self,painter,option,index):
  painter.save();painter.setRenderHint(G.QPainter.Antialiasing);selected=bool(option.state&W.QStyle.State_Selected);width=option.widget.viewport().width();rect=C.QRectF(0,option.rect.y()+1,width,option.rect.height()-2);color=option.palette.color(G.QPalette.Highlight if selected else G.QPalette.AlternateBase if index.row()%2 else G.QPalette.Base)
  painter.setClipRect(option.rect);painter.setPen(C.Qt.NoPen);painter.setBrush(color);painter.drawRoundedRect(rect,8,8)
  text=index.data(C.Qt.DisplayRole) or '';r=option.rect.adjusted(8,0,-8,0)
  if index.column()==0:
   icon=index.data(C.Qt.DecorationRole)
   if isinstance(icon,G.QIcon) and not icon.isNull():icon.paint(painter,option.rect.x()+12,option.rect.y()+5,14,14)
   r.adjust(36,0,0,0)
  painter.setPen(option.palette.color(G.QPalette.HighlightedText if selected else G.QPalette.Text));painter.setFont(option.font)
  align=index.data(C.Qt.TextAlignmentRole) or int(C.Qt.AlignLeft|C.Qt.AlignVCenter);painter.drawText(r,align,option.fontMetrics.elidedText(str(text),C.Qt.ElideRight,r.width()));painter.restore()
