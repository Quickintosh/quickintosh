import test from 'node:test';import assert from 'node:assert/strict';import vm from 'node:vm';import {readFileSync} from 'node:fs';
const code=readFileSync(new URL('../modules/quickintosh/finder-menus/DesktopInputGeometry.js',import.meta.url),'utf8');const context=vm.createContext({});vm.runInContext(code,context);const occlusions=(...args)=>JSON.parse(JSON.stringify(context.occlusions(...args)));
const monitor={x:0,y:0,width:1920,height:1080,scale:1,activeWorkspace:{id:1,name:'1'},specialWorkspace:{id:-99,name:'special:D'}};
const ardia={mapped:true,workspace:{id:1},at:[100,50],size:[1100,800]};
test('regular app underneath special workspace blocks desktop input only inside its bounds',()=>{assert.deepEqual(occlusions(monitor,[ardia]),[{x:100,y:50,width:1100,height:800}]);assert.deepEqual(occlusions(monitor,[]),[]);assert.deepEqual(occlusions({...monitor,specialWorkspace:{id:0}},[ardia]),[])});
test('special, hidden and other-workspace apps do not hide exposed desktop',()=>{assert.deepEqual(occlusions(monitor,[{...ardia,workspace:{id:-99}},{...ardia,hidden:true},{...ardia,workspace:{id:2}}]),[])});
test('scaled and offset monitors clip global logical window coordinates',()=>{const m={...monitor,x:-960,width:1920,height:1080,scale:2};assert.deepEqual(occlusions(m,[{...ardia,at:[-1000,100],size:[500,300]}]),[{x:0,y:100,width:460,height:300}])});
