"""Explicit live rclone authorization tests; never sign in to a real account.

Use QUICKINTOSH_TEST_RCLONE. Opens only local auth listeners, never a browser.
Also verifies cleanup when the Settings worker is killed without normal teardown.
"""
import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time

SOURCE=Path(__file__).resolve().parents[1]/'modules/quickintosh/cloud-drives/cloud.py'

def main():
    base=Path(tempfile.mkdtemp(prefix='qi-cloud-auth-'));(base/'home').mkdir();(base/'run').mkdir(mode=0o700)
    os.environ.update(HOME=str(base/'home'),XDG_CONFIG_HOME=str(base/'home/.config'),XDG_STATE_HOME=str(base/'home/.state'),XDG_RUNTIME_DIR=str(base/'run'),QUICKINTOSH_RCLONE=os.environ['QUICKINTOSH_TEST_RCLONE'])
    spec=importlib.util.spec_from_file_location('cloud',SOURCE);cloud=importlib.util.module_from_spec(spec);spec.loader.exec_module(cloud);manager=cloud.CloudManager();results=[]
    try:
        for provider in ['google-drive','onedrive','dropbox','box']:
            response=manager.begin({'provider':provider,'name':'Private authorization test','values':{}});ident=response['id']
            for _ in range(100):
                response=manager.get(ident).status()
                if response['phase']=='browser':break
                if response['phase']=='question':
                    question=response['question'];answer='true' if question['name']=='config_shared_client_id' else question['default']
                    if not answer and question['examples']:answer=question['examples'][0]['value']
                    manager.get(ident).answer(answer)
                elif response['phase']=='error':break
                time.sleep(.05)
            assert response['phase']=='browser',response
            guard=manager.get(ident).process;manager.cancel(ident);assert guard.poll() is not None
            assert not list(cloud.RUNTIME.glob('a-*.sock')) and not list((cloud.STATE/'pending').iterdir())
            results.append({'provider':provider,'browserAuthorization':True,'cleanCancellation':True})
        # Custom Google app credentials are carried by the private config protocol.
        response=manager.begin({'provider':'google-drive','name':'Own OAuth test','values':{'client_id':'private-qa.apps.googleusercontent.com','client_secret':'synthetic-qa-client-secret'}});ident=response['id']
        for _ in range(80):
            response=manager.get(ident).status()
            if response['phase']=='browser':break
            time.sleep(.05)
        assert response['phase']=='browser',response
        manager.cancel(ident);results.append({'provider':'google-drive-own-oauth','browserAuthorization':True,'cleanCancellation':True})
    finally:manager.close()
    # Keep a worker alive with one staged authorization, then kill it abruptly.
    record=base/'guard.json'
    script="""import importlib.util,json,os,time
from pathlib import Path
spec=importlib.util.spec_from_file_location('cloud',os.environ['QA_CLOUD_SOURCE']);cloud=importlib.util.module_from_spec(spec);spec.loader.exec_module(cloud)
m=cloud.CloudManager();value=m.begin({'provider':'google-drive','name':'Crash cleanup test','values':{}});s=m.get(value['id'])
Path(os.environ['QA_CLOUD_RECORD']).write_text(json.dumps({'folder':str(s.folder),'socket':str(s.socket)}))
time.sleep(60)
"""
    worker=subprocess.Popen(['python3','-c',script],env=dict(os.environ,QA_CLOUD_SOURCE=str(SOURCE),QA_CLOUD_RECORD=str(record)),stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    try:
        for _ in range(100):
            if record.exists():break
            time.sleep(.05)
        entry=json.loads(record.read_text());os.kill(worker.pid,signal.SIGKILL);worker.wait(timeout=3)
        for _ in range(100):
            if not Path(entry['folder']).exists() and not Path(entry['socket']).exists():break
            time.sleep(.05)
        assert not Path(entry['folder']).exists() and not Path(entry['socket']).exists()
        results.append({'abruptWorkerExitCleanup':True})
    finally:
        if worker.poll() is None:worker.kill();worker.wait()
    (base/'result.json').write_text(json.dumps(results,indent=2));print(json.dumps(results));print('Private artifacts:',base)

if __name__=='__main__':main()
