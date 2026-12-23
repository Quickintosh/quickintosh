"""Before/after real popup openings, isolated and with identical shader/settings."""
import os,json,time,subprocess,shutil,statistics,re
from pathlib import Path
r=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);own=Path(os.environ['QUICKINTOSH_REVIEW_SOURCE']);qs=os.environ['QUICKINTOSH_TEST_QS'];here=Path(__file__).parent;results={}
for kind,source in [('before',Path(os.environ['QUICKINTOSH_GLOW_BEFORE'])),('after',own)]:
 root=r/('popup-'+kind);(root/'services').mkdir(parents=True);(root/'components').mkdir();(root/'intelligence').mkdir()
 shutil.copyfile(source.parent/'components/IntelligenceEdgeGlow.qml',root/'components/IntelligenceEdgeGlow.qml');shutil.copyfile(own/'edge-glow.frag.qsb',root/'intelligence/edge-glow.frag.qsb');shutil.copyfile(own/'popup_state_init.py',root/'intelligence/popup_state_init.py')
 (root/'components/qmldir').write_text('module qs.components\nIntelligenceEdgeGlow IntelligenceEdgeGlow.qml\n')
 (root/'services/qmldir').write_text('module qs.services\nsingleton IntelligenceState IntelligenceState.qml\nsingleton IntelligencePopupState IntelligencePopupState.qml\n')
 (root/'services/IntelligenceState.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property var features:({edgeGlow:true,edgeDuration:1600,edgeIntensity:.7})}')
 (root/'services/IntelligencePopupState.qml').write_text((own.parent/'services/IntelligencePopupState.qml').read_text().replace('"@@activityMonitorPython@@/bin/python3"',json.dumps(os.environ['QUICKINTOSH_TEST_PYSIDE'])))
 (root/'shell.qml').write_text('import QtQuick\nimport Quickshell\nimport qs.components\nShellRoot{IntelligenceEdgeGlow{}}')
 log=r/('popup-'+kind+'.log');glow=subprocess.Popen([qs,'-p',str(root),'--no-duplicate'],env=os.environ,stdout=(r/('glow-'+kind+'.log')).open('w'),stderr=subprocess.STDOUT)
 try:
  time.sleep(.6)
  e=dict(os.environ,QUICKINTOSH_REVIEW_IDLE_MS='20000')
  with log.open('w') as output:subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'glow-popup-window.py')],env=e,stdout=output,stderr=subprocess.STDOUT,check=True,timeout=35)
  text=log.read_text();match=re.search(r'POPUP_TIMINGS (\[.*\])',text);assert match,text[-3000:];samples=json.loads(match[1]);warm=samples[1:];results[kind]={'samples_ms':samples,'cold_frame_ms':samples[0],'warm_median_ms':statistics.median(warm),'warm_max_ms':max(warm)}
 finally:glow.terminate();glow.wait(timeout=5)
print('POPUP_GLOW_BENCHMARK',json.dumps(results),flush=True);(r/'popup-glow-benchmark.json').write_text(json.dumps(results,indent=2))
