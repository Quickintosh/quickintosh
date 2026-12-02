"""Compose real Tahoe reference and isolated Quickintosh captures at equal scale."""
import argparse,os
from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen'
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage,QPainter,QColor
parser=argparse.ArgumentParser();parser.add_argument('reference',type=Path);args=parser.parse_args();app=QApplication([]);root=Path(__file__).resolve().parents[1]/'docs/reviews/activity-monitor'
reference=QImage(str(args.reference))
if reference.isNull():raise SystemExit('Reference image could not be loaded')
reference=reference.copy(58,39,1102,528)
for theme in ['light','dark']:
 current=QImage(str(root/theme/'cpu.png'));out=QImage(2244,600,QImage.Format_RGB32);out.fill(QColor('#171719'));p=QPainter(out);p.setPen(QColor('white'));p.drawText(20,30,'macOS Tahoe reference');p.drawText(1142,30,'Quickintosh — '+theme);p.drawImage(10,50,reference);p.drawImage(1132,50,current);p.end();out.save(str(root/('comparison-'+theme+'.png')))
