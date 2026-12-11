"""Actual Activity Monitor buttons driven only inside a private compositor."""
import json
import os
from pathlib import Path
import sys
from PySide6 import QtCore as C, QtWidgets as W, QtTest as T

sys.path.insert(0, sys.argv[1])
from app import Monitor

directory = Path(sys.argv[2])
app = W.QApplication([])
app.setDesktopFileName('org.quickintosh.ActivityMonitor')
window = Monitor()
window.show()
sibling = W.QWidget()
sibling.setWindowTitle('Activity sibling focus fixture')
sibling.resize(280, 160)
sibling.show()
window.tabs.setCurrentIndex(1)
window.search.setText('python')
original = id(window.model)


def tick():
    command = directory/'command'
    if command.exists():
        text = command.read_text(); command.unlink()
        if text == 'focus-sibling':
            sibling.raise_(); sibling.activateWindow()
        elif text == 'red':
            sibling.close()
            T.QTest.mouseClick(window.trafficButtons[0], C.Qt.LeftButton)
        elif text in ('yellow', 'green'):
            T.QTest.mouseClick(window.trafficButtons[1 if text == 'yellow' else 2], C.Qt.LeftButton)
        elif text == 'close-hidden':
            sibling.close()
        elif text == 'activate':
            window.nativeWindow.activate()
        elif text == 'quit':
            sibling.close(); window.close(); app.quit()
    state = dict(pid=os.getpid(), token=window.nativeWindow.token, visible=window.isVisible(),
                 hidden=window.nativeWindow.hidden, pending=window.nativeWindow.pending,
                 query=window.search.text(), tab=window.model.tab, sameModel=id(window.model) == original,
                 sampling=window.thread.isRunning(), timer=window.timer.isActive(),
                 error=window.statusBar().currentMessage())
    temporary = directory/'next-state'
    temporary.write_text(json.dumps(state)); temporary.replace(directory/'state')


timer = C.QTimer(); timer.timeout.connect(tick); timer.start(35)
sys.exit(app.exec())
