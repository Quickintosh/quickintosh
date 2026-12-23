const fs=require('fs'),vm=require('vm'),assert=require('assert');
const qml=fs.readFileSync('shell/src/services/LayeredIcons.qml','utf8');
const body=qml.slice(qml.indexOf(' function resolve('),qml.indexOf(' function request('));
function setup(appearance,native='') {
 const jobs=[];
 const root={customIcon:()=>'',importedIcon:()=>'',origins:{},requested:{},bank:{vectors:{}},lookup:()=>native,request:job=>jobs.push(job)};
 const scope={root,appearance,customStore:"",lookup:root.lookup,signature:'test',files:{},colors:{container:'#333333',ink:'#eeeeee'},
  WallpaperFiles:{forSource:()=>'',resolve:()=>''},AppearanceState:{iconDark:true,strength:1},Qt:{callLater:callback=>callback()}};
 vm.createContext(scope);vm.runInContext(body,scope);
 return {scope,jobs};
}
for(const mode of ['light','dark','tinted','clear']) {
 const imported=setup(mode,'/user/icon.png');
 imported.scope.customStore='/user/icon.png';
 assert.equal(imported.scope.resolve('','app-store',true),'file:///user/icon.png');
 assert.equal(imported.jobs.length,0);
 const {scope,jobs}=setup(mode);
 scope.resolve('file:///tmp/unmapped.png','unknown-app',true);
 assert.equal(jobs.length,1);assert.equal(jobs[0].applicationFallback,true);
 scope.files[jobs[0].key]='/tmp/cached.png';
 assert.equal(scope.resolve('file:///tmp/unmapped.png','unknown-app',true),'file:///tmp/cached.png');
}
for(const mode of ['light','dark']) {
 const {scope,jobs}=setup(mode);
 assert.equal(scope.resolve('file:///tmp/folder.png','folder',false),'file:///tmp/folder.png');
 assert.equal(jobs.length,0);
 const known=setup(mode,'/theme/authored.png');
 assert.equal(known.scope.resolve('file:///tmp/known.png','known',true),'file:///theme/authored.png');
 assert.equal(known.jobs.length,0);
}
const symbol=setup('dark');symbol.scope.resolve('file:///icons/status/network-symbolic.png','network',true);
assert.equal(symbol.jobs.length,0);
console.log('APPLICATION_FALLBACK_FLOW_OK');
{
 const {scope,jobs}=setup('tinted');
 scope.resolve('org.test.App','custom',true);
 scope.resolve('file:///tmp/logo.svg?v=42','custom',true);
 scope.resolve('image://icon/network-wireless-symbolic','wireless',false);
 assert.deepEqual(jobs.map(j=>j.source),['image://icon/org.test.App','file:///tmp/logo.svg?v=42']);
 const cached='file:///tmp/icon-materials-v2/previous.png';
 scope.root.origins[cached]='file:///tmp/logo.svg?v=42';
 scope.files[jobs[1].key]='/tmp/icon-materials-v2/current.png';
 assert.equal(scope.resolve(cached,'custom',true),'file:///tmp/icon-materials-v2/current.png');
}

// Overrides follow desktop IDs, even for empty or symbolic theme icons. A
// removed or replaced file must not keep winning while Qt retires its image.
{
 const {scope,jobs}=setup('tinted');
 const key=qml.slice(qml.indexOf(' function applicationKey('),qml.indexOf(' readonly property var overrides:'));
 const custom=qml.slice(qml.indexOf(' function customIcon('),qml.indexOf(' function notificationIcon('));
 const app='app:org.test.editor';
 scope.overrides={[app]:'/logo.png'};
 scope.validIcons={[app]:'file:///logo.png'};
 scope.importedIcon=path=>'file://'+path;
 vm.runInContext(key+custom,scope);
 scope.root.customIcon=scope.customIcon;
 assert.equal(scope.resolve('','org.test.Editor.desktop',true),'file:///logo.png');
 assert.equal(scope.resolve('image://icon/editor-symbolic','org.test.Editor',true),'file:///logo.png');
 assert.equal(scope.resolve('image://icon/editor-symbolic','org.test.Editor',false),'image://icon/editor-symbolic');
 assert.equal(scope.customIcon('org.test.Editor2'),'');
 scope.overrides[app]='/replacement.png';
 assert.equal(scope.customIcon('org.test.Editor'),'');
 delete scope.overrides[app];
 assert.equal(scope.customIcon('org.test.Editor'),'');
 assert.equal(jobs.length,0);
}

for(const mode of ['light','dark','clear','tinted']) {
 const {scope,jobs}=setup(mode);
 scope.Quickshell={shellDir:'/shell'};
 for(const source of ['', 'image://icon/image-missing', 'image://icon/image-missing?size=100'])
  assert.equal(scope.resolve(source,'unavailable',true),'file:///shell/assets/icons/settings-png/launchpad.png');
 assert.equal(jobs.length,0);
}
