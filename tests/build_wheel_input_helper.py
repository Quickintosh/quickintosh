"""Build a test-only Qt event sender against the viewer's matching Qt version."""
from pathlib import Path
import argparse,os,subprocess


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['qt-base','qt-quick','output']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();module=a.output/'QuickintoshTestInput';module.mkdir(parents=True,exist_ok=True)
 env=dict(os.environ,PKG_CONFIG_LIBDIR=str(a.qt_base/'lib/pkgconfig')+':'+str(a.qt_quick/'lib/pkgconfig'))
 cflags=subprocess.check_output(['pkg-config','--cflags','Qt6Quick','Qt6Qml'],env=env,text=True).split();libs=subprocess.check_output(['pkg-config','--libs','Qt6Quick','Qt6Qml'],env=env,text=True).split()
 source=Path(__file__).with_name('fixtures')/'wheel_input.cpp'
 subprocess.run([str(a.qt_base/'libexec/moc'),*cflags,str(source),'-o',str(module/'wheel-input.moc')],check=True)
 subprocess.run(['c++','-std=c++17','-shared','-fPIC','-I'+str(module),str(source),'-o',str(module/'libwheelinput.so'),*cflags,*libs],check=True)
 (module/'qmldir').write_text('module QuickintoshTestInput\nplugin wheelinput\n');print(a.output)
if __name__=='__main__':main()
