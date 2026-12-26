"""Quickintosh palette synchronization, driven by filesystem events, never polling."""
import json,os
from pathlib import Path
from PySide6 import QtCore as C,QtGui as G,QtWidgets as W

def appearance(path):
 try:
  data=json.loads(path.read_text());a=data.get('appearance',{})
  if not isinstance(a,dict):return None
 except (OSError,ValueError,AttributeError):return None
 mode=a.get('mode','dark');dark=mode!='light'
 accent=a.get('accentOverride') or a.get('accentColor') or '#0a84ff'
 if not isinstance(accent,str) or not G.QColor(accent).isValid():accent='#0a84ff'
 selection=a.get('highlightColor') if a.get('highlightMode')=='custom' else accent
 if not isinstance(selection,str) or not G.QColor(selection).isValid():selection=accent
 return dark,accent,selection

class Theme(C.QObject):
 changed=C.Signal()
 def __init__(self,app,path=None):
  super().__init__(app);self.app=app;self.path=Path(os.environ.get('XDG_CONFIG_HOME',str(Path.home()/'.config')))/'quickintosh/shell-config.json';self.path=Path(path) if path else self.path;self.state=None
  self.watch=C.QFileSystemWatcher(self);self.watch.fileChanged.connect(self.schedule);self.watch.directoryChanged.connect(self.schedule)
  self.debounce=C.QTimer(self);self.debounce.setSingleShot(True);self.debounce.timeout.connect(self.reload);self.reload()
 def schedule(self,*args):self.debounce.start(80)
 def reload(self):
  # On first launch even the XDG config directory may not exist yet.
  # Follow the nearest existing ancestor until the shell creates its files.
  prefs=self.path.parent/'core/settings-preferences.json'
  paths=set()
  for file in (self.path,prefs):
   if file.is_file():paths.add(str(file))
   paths.add(str(next(p for p in file.absolute().parents if p.is_dir())))
  watched=set(self.watch.files()+self.watch.directories())
  if paths-watched:self.watch.addPaths(list(paths-watched))
  if watched-paths:self.watch.removePaths(list(watched-paths))
  try:
   accessibility=json.loads(prefs.read_text()).get('accessibility',{})
  except (OSError,ValueError,AttributeError):accessibility={}
  if not isinstance(accessibility,dict):accessibility={}
  preferences=tuple(bool(accessibility.get(key)) for key in ('reduceMotion','reduceTransparency','increaseContrast'))
  accessibility_changed=getattr(self,'preferences',None)!=preferences
  self.preferences=preferences
  try:
   chrome=json.loads(self.path.read_text()).get('terminalChrome',{})
   if not isinstance(chrome,dict):chrome={}
  except (OSError,ValueError,AttributeError):chrome={}
  flags=(chrome.get('dimInactive',True),chrome.get('hoverSymbols',True))
  if getattr(self,'windowFlags',None)!=flags:
   self.windowFlags=flags
   for widget in self.app.allWidgets():
    if widget.objectName().startswith('traffic-'):widget.update()
  state=appearance(self.path) or self.state or (True,'#0a84ff','#0a84ff')
  if state==self.state:
   if accessibility_changed:self.changed.emit()
   return
  self.state=state;dark,accent,selection=state
  self.colors={'window':'#282828' if dark else '#ffffff','toolbar':'#303033' if dark else '#f7f8fc','text':'#eeeeef' if dark else '#262629','muted':'#a2a2a7' if dark else '#77777c','row':'#323234' if dark else '#f4f4f5','line':'#505053' if dark else '#d4d4d8','control':'#3b3b3e' if dark else '#ffffff','selected':'#5c5c60' if dark else '#e2e3e6','hover':'#49494c' if dark else '#e9e9ed','accent':accent,'selection':selection}
  c=self.colors;palette=G.QPalette()
  for role,key in [(G.QPalette.Window,'window'),(G.QPalette.Base,'window'),(G.QPalette.AlternateBase,'row'),(G.QPalette.WindowText,'text'),(G.QPalette.Text,'text'),(G.QPalette.ButtonText,'text'),(G.QPalette.Button,'control'),(G.QPalette.Highlight,'selection')]:palette.setColor(role,G.QColor(c[key]))
  accent_text='#18181b' if G.QColor(accent).lightnessF()>.6 else '#ffffff';selected_text='#18181b' if G.QColor(selection).lightnessF()>.6 else '#ffffff';palette.setColor(G.QPalette.HighlightedText,G.QColor(selected_text));self.app.setPalette(palette)
  self.app.setStyleSheet('''QWidget{color:TEXT;font-size:12px}QMainWindow{background:WINDOW}QWidget#surface{background:WINDOW}QWidget#toolbar{background:TOOLBAR;border-top-left-radius:20px;border-top-right-radius:20px}QPushButton{background:CONTROL;border:0;border-radius:15px;min-height:24px;padding:4px 12px}QPushButton:hover{background:HOVER}QPushButton:disabled{color:MUTED}QPushButton:default{background:ACCENT;color:ACCENTTEXT}QPlainTextEdit{background:WINDOW;color:TEXT;border:1px solid LINE;border-radius:6px;padding:8px}QLineEdit{background:CONTROL;border:1px solid LINE;border-radius:16px;padding:7px 12px;selection-background-color:SELECTION}QLineEdit:focus{border:1px solid ACCENT}QFrame#segments{background:CONTROL;border-radius:17px}QPushButton#segment{background:transparent;min-height:0;padding:0px 8px;border-radius:14px}QPushButton#segment:checked{background:SELECTED;border:0;border-radius:14px}QPushButton#segment:hover{background:HOVER}QTabBar::tab{background:CONTROL;padding:7px 16px;border:0}QTabBar::tab:selected{background:SELECTED;border-radius:14px}QTabBar::tab:first{border-top-left-radius:16px;border-bottom-left-radius:16px}QTabBar::tab:last{border-top-right-radius:16px;border-bottom-right-radius:16px}QTableView{background:WINDOW;alternate-background-color:ROW;border:0;selection-background-color:SELECTION;selection-color:SELECTTEXT}QHeaderView{background:TOOLBAR}QHeaderView::section{background:TOOLBAR;border:0;border-bottom:1px solid LINE;padding:5px;font-size:11px}QHeaderView::section:first{padding-left:20px}QLabel{background:transparent}QLabel#subtitle,QLabel#graphTitle{color:MUTED}QFrame#divider{background:LINE;border:0}QFrame#summary{border:1px solid LINE;border-radius:4px;background:WINDOW}QScrollBar:vertical{background:transparent;width:7px;margin:2px}QScrollBar::handle:vertical{background:MUTED;min-height:24px;border-radius:3px}QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}QScrollBar:horizontal{background:transparent;height:7px}QScrollBar::handle:horizontal{background:MUTED;min-width:24px;border-radius:3px}QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal{width:0}QMenu{background:CONTROL;border:1px solid LINE;padding:5px}QMenu::item{padding:6px 20px;border-radius:4px}QMenu::item:selected{background:SELECTION;color:SELECTTEXT}QToolTip{background:CONTROL;color:TEXT;border:1px solid LINE;padding:5px}'''.replace('ACCENTTEXT',accent_text).replace('SELECTTEXT',selected_text).replace('SELECTION',c['selection']).replace('SELECTED',c['selected']).replace('TOOLBAR',c['toolbar']).replace('CONTROL',c['control']).replace('WINDOW',c['window']).replace('ACCENT',c['accent']).replace('HOVER',c['hover']).replace('MUTED',c['muted']).replace('TEXT',c['text']).replace('LINE',c['line']).replace('ROW',c['row']))
  self.changed.emit()
