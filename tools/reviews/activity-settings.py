#!/usr/bin/env python3
"""Reproduce Screen Time screenshots in an ALREADY ISOLATED compositor.

Never run in the live desktop. Set HOME, XDG_RUNTIME_DIR and D-Bus to a private
headless session, then pass the compiled source, qs runner and output directory.
The script only adds synthetic history inside that private HOME.
"""
import argparse
from datetime import date,datetime,timedelta
import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source',type=Path,required=True)
parser.add_argument('--runner',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--monitor',default='QATEST')
args=parser.parse_args()
home=Path.home();runtime=Path(os.environ.get('XDG_RUNTIME_DIR','/'))
if runtime==Path('/run/user')/str(os.getuid()) or not str(home).startswith('/tmp/') or not str(runtime).startswith('/tmp/'):
    raise SystemExit('Use a separate /tmp HOME and runtime under a private compositor.')
if not os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'):
    raise SystemExit('Private Hyprland instance required.')
prefs=home/'.config/quickintosh/core/settings-preferences.json'
if prefs.exists():raise SystemExit('Use a fresh test HOME; existing preferences are preserved.')
prefs.parent.mkdir(parents=True,exist_ok=True)
prefs.write_text(json.dumps({'activity':{'enabled':True,'categories':{'kitty':'work','firefox':'work','discord':'communication','spotify':'entertainment'}},'lastPage':'activity'}))
state=home/'.local/state/quickintosh/settings';state.mkdir(parents=True,exist_ok=True)
import importlib.util
spec=importlib.util.spec_from_file_location('activity',args.source/'settingsapp/activity.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
store=module.ActivityStore(state)
with store.connection() as db:
    for day in range(30):
        moment=datetime.combine(date.today()-timedelta(days=day),datetime.min.time()).timestamp()+8*3600
        for app,seconds in [('kitty',4800),('firefox',3600),('discord',1800),('spotify',900)]:
            duration=seconds*(1-day%3*.12)
            db.execute('INSERT INTO events(start,end,app) VALUES(?,?,?)',(moment,moment+duration,app));moment+=duration+900
args.output.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(prefix='quickintosh-activity-review-',dir=home) as temporary:
    root=Path(temporary)
    for item in args.source.iterdir():(root/item.name).symlink_to(item,target_is_directory=item.is_dir())
    (root/'review.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.settingsapp
import qs.services
ShellRoot{
 FloatingWindow{visible:true;title:'Screen Time';implicitWidth:710;implicitHeight:800;color:Theme.isLight ? '#fafafa':'#1c1c1e';ActivityPage{id:page;anchors.fill:parent}}
 IpcHandler{target:'activityReview';function period(value:int){page.period=value;page.contentItem.contentY=0}function app(value:string){page.selectApp(value);page.contentItem.contentY=0}function options(){page.preferencesOpen=true;Qt.callLater(function(){page.contentItem.contentY=page.contentItem.contentHeight-page.availableHeight})}function theme(value:string){Theme.setMode(value)}function state():string{return JSON.stringify({total:page.stats.total,error:SettingsState.error})}}
}''')
    with (args.output/'qml.log').open('w') as log:
        process=subprocess.Popen([str(args.runner),'-p',str(root/'review.qml')],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        try:
            time.sleep(3)
            def ipc(method,*values):return subprocess.run([str(args.runner),'-p',str(root/'review.qml'),'ipc','call','activityReview',method,*values],capture_output=True,text=True,check=True).stdout
            for theme in ['dark','light']:
                ipc('theme',theme)
                for name,method,values in [('day','period',['0']),('week','period',['1']),('month','period',['2']),('app','app',['kitty']),('options','options',[])]:
                    ipc(method,*values);time.sleep(.5)
                    state=json.loads(ipc('state'));assert not state['error'],state
                    subprocess.run(['grim','-o',args.monitor,str(args.output/(theme+'-'+name+'.png'))],check=True)
                ipc('app','')
        finally:
            os.killpg(process.pid,signal.SIGTERM);process.wait(timeout=5)
    log=(args.output/'qml.log').read_text()
    assert not any(error in log for error in ['TypeError','ReferenceError','Binding loop','recursive rearrange','Failed to load configuration']),log[-3000:]
print('Native Screen Time review screenshots completed.')
