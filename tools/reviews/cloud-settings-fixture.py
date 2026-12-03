"""Attach mouse/keyboard review hooks to actual compiled Settings, in a private compositor.

Environment: QUICKINTOSH_PRIVATE_REVIEW (/tmp dir with qt-env.json),
QUICKINTOSH_REVIEW_SOURCE, QUICKINTOSH_TEST_QS. No personal settings are copied.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
p=Path(os.environ['QUICKINTOSH_PRIVATE_REVIEW']).resolve();assert str(p).startswith('/tmp/') and p!=Path('/tmp')
e=json.loads((p/'qt-env.json').read_text());assert str(e['HOME']).startswith(str(p)+'/') and str(e['XDG_RUNTIME_DIR']).startswith(str(p)+'/');assert e['HYPRLAND_INSTANCE_SIGNATURE']!=os.environ.get('HYPRLAND_INSTANCE_SIGNATURE')
source=Path(os.environ['QUICKINTOSH_REVIEW_SOURCE']);root=p/'review';root.mkdir()
import shlex,sys
runner=p/'cloud-runner';runner.write_text('#!/bin/sh\nexec '+shlex.quote(sys.executable)+' '+shlex.quote(str(source/'settingsapp/cloud.py'))+' \"$@\"\n');runner.chmod(0o700);e['QUICKINTOSH_CLOUD_COMMAND']=str(runner)
(p/'qt-env.json').write_text(json.dumps(e));(p/'qt-env.json').chmod(0o600)
for name in source.iterdir():
 if name.name not in ['settings.qml','settingsapp']:(root/name.name).symlink_to(name)
(root/'settingsapp').mkdir()
for name in (source/'settingsapp').iterdir():
 if name.name=='CloudDrivesPage.qml':
  s=name.read_text().replace(' id:root',' id:root\n property alias reviewSheet:connectionLoader.item\n property alias reviewDetails:details\n property alias reviewDisconnect:disconnectDialog',1)
  (root/'settingsapp'/name.name).write_text(s)
 else:(root/'settingsapp'/name.name).symlink_to(name)
s=(source/'settings.qml').read_text().replace('import QtQuick\n','import QtQuick\nimport QtTest\n',1)
s=s.replace(' id:window',''' id:window
 TestCase{id:qaInput;name:'Cloud drives review';when:false}
 function qaFind(name,root){
  const visited=[]
  function walk(item){if(!item || visited.includes(item))return null;visited.push(item);if(item.objectName===name)return item;for(const child of item.children || []){const value=walk(child);if(value)return value}if(item.contentItem){const value=walk(item.contentItem);if(value)return value}if(item.item){const value=walk(item.item);if(value)return value}return null}
  return walk(root || loader.item?.reviewSheet?.contentItem) || walk(loader.item?.reviewDetails?.contentItem) || walk(loader.item?.reviewDisconnect?.contentItem) || walk(loader.item) || walk(window.contentItem)
 }
 function qaControl(item){if(item.clicked!==undefined || item.textEdited!==undefined)return item;for(const child of item.children || []){const value=qaControl(child);if(value)return value}return null}
 function qaReveal(item){let parent=item.parent;while(parent){if(parent.contentY!==undefined){const point=item.mapToItem(parent,0,0);parent.contentY=Math.max(0,Math.min(parent.contentHeight-parent.height,parent.contentY+point.y-parent.height*.45));return}parent=parent.parent}}
''',1)
s=s.replace("  target:'settingsWindow'",'''  target:'settingsWindow'
  function qaState():string{const sheet=loader.item?.reviewSheet;return JSON.stringify({loaded:loader.status===Loader.Ready,page:window.route,language:I18n.lang,theme:Theme.mode,error:SettingsState.error,cloudError:loader.item?.error,providers:SettingsState.data.cloud?.providers?.length,accounts:SettingsState.data.cloud?.accounts || [],stage:sheet?.stage,valid:sheet?.valid,question:sheet?.question?.name,sheetError:sheet?.error,answerValid:sheet?.answerValid,phase:SettingsState.data['cloud-auth']?.phase})}
  function qaClick(name:string):void{const item=window.qaFind(name);if(!item)throw new Error('Missing control '+name);const control=window.qaControl(item) || item;window.qaReveal(control);qaInput.mouseMove(control,control.width/2,control.height/2);qaInput.mouseClick(control,control.width/2,control.height/2)}
  function qaHover(name:string):void{const item=window.qaFind(name);if(!item)throw new Error('Missing control '+name);qaInput.mouseMove(item,item.width/2,item.height/2)}
  function qaType(name:string,value:string):void{const item=window.qaFind(name);if(!item)throw new Error('Missing field '+name);function find(item){if(item.textEdited!==undefined)return item;for(const child of item.children || []){const value=find(child);if(value)return value}return null}const input=find(item);if(!input)throw new Error('Field is not editable '+name);window.qaReveal(input);input.forceActiveFocus();qaInput.mouseClick(input,input.width/2,input.height/2);qaInput.keyClick(Qt.Key_A,Qt.ControlModifier);qaInput.keyClick(Qt.Key_Backspace);for(const letter of value)qaInput.keyClick(letter)}
  function qaSearch(value:string):void{const search=window.qaFind('cloud-provider-search');search.text=value}
  function qaChoice(name:string,value:string):void{const field=window.qaFind('cloud-field-'+name);function find(item){if(item.popup && item.activateModelIndex)return item;for(const child of item.children || []){const result=find(child);if(result)return result}return null}const control=find(field);const index=field.examples.findIndex(v=>v.value===value);control.popup.open();const position=control.popupOrder.indexOf(index);control.popup.contentItem.positionViewAtIndex(position,ListView.Contain);control.popup.contentItem.forceLayout();const option=control.popup.contentItem.itemAtIndex(position);qaInput.mouseMove(option,option.width/2,option.height/2);qaInput.mouseClick(option,option.width/2,option.height/2)}
  function qaButton(label:string):void{function find(item){if(!item)return null;if(item.visible && item.text===I18n.tr(label) && item.clicked!==undefined)return item;for(const child of item.children || []){const value=find(child);if(value)return value}if(item.contentItem){const value=find(item.contentItem);if(value)return value}return null}const item=find(loader.item?.reviewDetails?.contentItem) || find(loader.item?.reviewDisconnect?.contentItem) || find(loader.item?.reviewSheet?.contentItem);if(!item)throw new Error('Missing button '+label);window.qaReveal(item);qaInput.mouseMove(item,item.width/2,item.height/2);qaInput.mouseClick(item,item.width/2,item.height/2)}
  function qaEscape():void{qaInput.keyClick(Qt.Key_Escape)}
  function qaLanguage(value:string):void{ShellConfig.options.general.language=value}
  function qaTheme(value:string):void{Theme.setMode(value)}
  function qaDetails(id:string):void{loader.item.selected=loader.item.drives.find(v=>v.id===id);loader.item.reviewDetails.open()}
  function qaResize(width:int,height:int):void{window.implicitWidth=width;window.implicitHeight=height}
  function qaQuestion():void{const sheet=loader.item.reviewSheet;sheet.question={name:'config_2fa',label:'Verification Code',secret:true,required:true,type:'string',default:'',examples:[],exclusive:false};sheet.stage='question';sheet.answer='';sheet.error=''}
''',1)
(root/'settings.qml').write_text(s)
log=(p/'review.log').open('w');app=subprocess.Popen([os.environ['QUICKINTOSH_TEST_QS'],'-p',str(root/'settings.qml'),'--no-duplicate'],env=e,stdout=log,stderr=log,start_new_session=True)
(p/'settings.pid').write_text(str(app.pid));print('Private native cloud Settings fixture started.')
