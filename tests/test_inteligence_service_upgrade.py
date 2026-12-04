import os,tempfile,subprocess,json,time,importlib.util,signal
from pathlib import Path
with tempfile.TemporaryDirectory(prefix='qi-upgrade-') as d:
 root=Path(d);runtime=root/'runtime';runtime.mkdir();os.environ.update(HOME=d,XDG_RUNTIME_DIR=str(runtime),XDG_STATE_HOME=str(root/'state'))
 own=root/'intelligence';own.mkdir();target=runtime/'quickintosh-intelligence';target.mkdir();active=root/'active';active.write_text('true')
 script=own/'server.mjs';script.write_text('''import http from 'node:http';import fs from 'node:fs';const dir=process.argv[2],active=process.argv[3];const server=http.createServer((req,res)=>{res.setHeader('content-type','application/json');res.end(JSON.stringify(req.url==='/health'?{ready:true,pid:process.pid}:{active:fs.readFileSync(active,'utf8')==='true'}))});server.listen(0,'127.0.0.1',()=>fs.writeFileSync(dir+'/connection.json',JSON.stringify({port:server.address().port,access:'fixture-only'})));process.on('SIGTERM',()=>server.close(()=>process.exit(0)));''')
 old=subprocess.Popen(['node',str(script),str(target),str(active)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);new=None
 try:
  for _ in range(100):
   if (target/'connection.json').exists():break
   time.sleep(.05)
  spec=importlib.util.spec_from_file_location('qi_control',str(Path(__file__).resolve().parents[1]/'modules/quickintosh/intelligence/control.py'));control=importlib.util.module_from_spec(spec);spec.loader.exec_module(control)
  c=control.ensure();assert control.request(c,'/health')['pid']==old.pid;assert old.poll() is None
  active.write_text('false');c=control.ensure();health=control.request(c,'/health');new=health['pid'];assert new!=old.pid;assert health['revision']==control.runtime_revision()
  print('PASS stale service retained during active task, replaced while idle; loaded revision verified')
 finally:
  old.terminate() if old.poll() is None else None;old.wait(timeout=5)
  if new:
   os.kill(new,signal.SIGTERM);time.sleep(.5)
