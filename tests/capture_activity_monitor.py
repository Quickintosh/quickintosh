"""Capture both native themes without accessing the production session or config."""
import json,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 out=ROOT/'docs/reviews/activity-monitor';out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='quickintosh-monitor-capture-') as temp:
  home=Path(temp);config=home/'.config/quickintosh';config.mkdir(parents=True);runtime=home/'runtime';runtime.mkdir(mode=0o700)
  env={**os.environ,'HOME':str(home),'XDG_CONFIG_HOME':str(home/'.config'),'XDG_RUNTIME_DIR':str(runtime),'QT_QPA_PLATFORM':'offscreen','DBUS_SESSION_BUS_ADDRESS':'unix:path='+str(runtime/'private-bus')}
  for mode in ['light','dark']:
   (config/'shell-config.json').write_text(json.dumps({'appearance':{'mode':mode,'accentOverride':'#adc6ff'}}))
   subprocess.run([sys.executable,str(ROOT/'modules/quickintosh/activity-monitor/app.py'),'--capture',str(out/mode)],env=env,check=True,timeout=25)
if __name__=='__main__':main()
