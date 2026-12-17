const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const modules=path.join(__dirname,'../modules/quickintosh');
// QML resolves the .import; here both libraries are loaded side by side.
const load=(file,scope={})=>{
  vm.createContext(scope);
  vm.runInContext(fs.readFileSync(path.join(modules,file),'utf8').replace(/^\.(import|pragma).*$/gm,''),scope);
  return scope;
};
const Policy=load('workspace-indicators/WorkspacePolicy.js');
const overview=load('workspace-overview/OverviewModel.js',{Policy});
const plain=value=>JSON.parse(JSON.stringify(value));
const client=(address,id,extra={})=>({address,class:'kitty',title:address,mapped:true,hidden:false,
  workspace:{id,name:String(id),type:'normal'},at:[0,0],size:[800,600],monitor:0,focusHistoryID:0,...extra});

// All workspaces with windows, plus the empty current one, in numeric order.
const clients=[client('0xa',3,{focusHistoryID:2}),client('0xb',1,{focusHistoryID:1}),client('0xc',3,{focusHistoryID:0}),
  client('0xmin',0,{workspace:{name:'special:hidden_qimin_1',type:'special'}}),
  client('0xhid',1,{hidden:true}),client('0xunmapped',1,{mapped:false})];
let rows=plain(overview.desktops(clients,{id:2,name:'2'}));
assert.deepEqual(rows.map(r=>[r.target,r.active,r.windows.map(w=>w.address)]),
  [[1,false,['0xb']],[2,true,[]],[3,false,['0xc','0xa']]],'most recently used first; minimized and hidden skipped');
assert.deepEqual(plain(overview.desktops([],null)),[]);
rows=plain(overview.desktops([client('0xg',0,{workspace:{id:-1337,name:'gaming',type:'normal'}})],{id:1,name:'1'}));
assert.deepEqual(rows.map(r=>[r.target,r.windows.length]),[['name:gaming',1],[1,0]]);

// The extra slot opens the lowest unused number, never an existing workspace.
assert.equal(overview.freeNumber([{id:1},{id:2},{id:4}]),3);
assert.equal(overview.freeNumber([{id:-1337}]),1);
assert.equal(overview.freeNumber([]),1);

// The button label: numbers stay whole, names shrink to an initial.
assert.equal(overview.label({id:3,name:'3'}),'3');
assert.equal(overview.label({id:12,name:'12'}),'12');
assert.equal(overview.label({id:0,name:'name:mail'}),'M');
assert.equal(overview.label(null),'');

// Previews stay inside the area, never overlap, keep their aspect and never enlarge.
const overlaps=(a,b)=>a.x<b.x+b.width-.01 && b.x<a.x+a.width-.01 && a.y<b.y+b.height-.01 && b.y<a.y+a.height-.01;
for (const sizes of [[[800,600]],[[1920,1168],[1920,1168]],[[300,900],[1600,400],[800,600]],Array(7).fill([1000,760]),Array(30).fill([1000,760]),[[0,0],[800,600]]]) {
  for (const [w,h] of [[1800,800],[1000,1400]]) {
    const rects=plain(overview.arrange(sizes,w,h,24,30));
    assert.equal(rects.length,sizes.length);
    rects.forEach((r,i)=>{
      assert(r.width>0 && r.height>0);
      assert(r.x>=-.01 && r.y>=-.01 && r.x+r.width<=w+.01 && r.y+r.height+30<=h+.01,JSON.stringify([sizes,w,h,r]));
      const [sw,sh]=sizes[i][0] ? sizes[i]:[4,3];
      assert(Math.abs(r.width/r.height-sw/sh)<.01);
      if (sizes[i][0]) assert(r.width<=sw+.01);
      rects.forEach((other,j)=>{if(i!==j)assert(!overlaps(r,other))});
    });
  }
}
assert.deepEqual(plain(overview.arrange([],100,100,10,10)),[]);

// Miniatures are relative to the monitor that owns the window, not the global origin.
assert.deepEqual(plain(overview.miniature({at:[1920,60],size:[960,540]},{x:1920,y:0,width:3840,height:2160,scale:2},192,108)),
  {x:0,y:6,width:96,height:54});
assert.deepEqual(plain(overview.miniature({at:[0,0],size:[1080,960]},{x:0,y:0,width:1920,height:1080,scale:1,transform:1},108,192)),
  {x:0,y:0,width:108,height:96},'rotated monitors swap their axes');

// Arrow keys pick the nearest preview in that direction, and stay put at an edge.
const grid=[{x:0,y:0,width:10,height:10},{x:20,y:0,width:10,height:10},{x:0,y:20,width:10,height:10}];
assert.equal(overview.move(grid,0,1,0),1);
assert.equal(overview.move(grid,0,0,1),2);
assert.equal(overview.move(grid,1,-1,0),0);
assert.equal(overview.move(grid,0,-1,0),0);
assert.equal(overview.move(grid,-1,1,0),0,'first key selects the first preview');
assert.equal(overview.move([],-1,1,0),-1);

// Addresses become dispatcher arguments: anything but a real address is refused.
assert.equal(overview.selector('0x55d62c788bf0'),'address:0x55d62c788bf0');
assert.equal(overview.selector('55d62c788bf0'),'address:0x55d62c788bf0');
assert.equal(overview.selector('0x1" })os.exit()'),'');
assert.equal(overview.selector(undefined),'');

// Workspace hints survive ordinary events but not workspaces moving between monitors.
let hints=plain(overview.track({},'workspacev2','4,4','DP-1'));
assert.equal(hints['DP-1'].id,4);
assert.deepEqual(plain(overview.track(hints,'openwindow','x','DP-1')),hints);
assert.deepEqual(plain(overview.track(hints,'moveworkspacev2','4,4,HDMI-A-1','DP-1')),{});
assert.deepEqual(plain(overview.track(hints,'renameworkspace','4,mail','DP-1')),{});
console.log('PASS workspace overview model');

// A Stage Manager group is local to its original desktop. Other special
// workspaces, minimized clients and sticky windows must never be adopted.
const stageModel = load('workspace-overview/StageModel.js')
const staged = [
  client('0xa',1), client('0xb',1,{workspace:{id:-21,name:'special:qistage_1'}}),
  client('0xc',2), client('0xd',1,{pinned:true}),
  client('0xe',-2,{workspace:{id:-2,name:'special:hidden_qimin_10_1'}})
]
assert.equal(stageModel.groups(staged,1,{},true,[]).length,1)
const split = stageModel.groups(staged,1,{},false,['0xb'])
assert.equal(split.length,2)
assert.equal(split[0].active,false)
assert.equal(stageModel.origin(split[0].windows[0]),1)
assert.equal(stageModel.groups(staged,1,{'0xb':'0xa'},false,[]).length,1)
assert.equal(stageModel.groups(staged,2,{},false,[]).length,1)
for (const bad of [[1,1028],[940,1],[0,0],[NaN,600],[32,4000]]) {
  assert.equal(stageModel.frameRatio(...bad),0)
  assert.equal(stageModel.cardRatio(0,bad),4/3)
}
assert.equal(stageModel.cardRatio(940/1028,[1,1028]),940/1028)
assert.equal(stageModel.cardRatio(0,[940,1028]),940/1028)

for (const n of [5, 12, 30, 60]) {
  const windows = Array.from({length:n}, (_,i) => client('0x'+(100+i),1,{at:[i*1900,42]}))
  const recent = windows.map(w=>w.address).reverse()
  const rows = stageModel.groups(windows,1,{},false,recent)
  assert.deepEqual(plain(rows.map(r=>r.key)), recent)
  assert.deepEqual(plain(stageModel.snapshotAddresses(rows)), recent.slice(0,24).sort())
  assert.equal(stageModel.groups(windows,1,{},true,recent).length,1)
  assert.equal(Math.min(rows.length-1,stageModel.railCapacity(908,116)), n === 5 ? 4 : 6)
  const moved = [recent.at(-1), ...recent.slice(0,-1)]
  assert.equal(stageModel.groups(windows,1,{},false,moved)[0].key,moved[0])
}
assert.equal(stageModel.railCapacity(548,116),4)
assert.equal(stageModel.railCapacity(628,116),5)
assert.equal(stageModel.railCapacity(1988,116),6)

// Explicitly created desktops survive focus changes and occupied IDs merge once.
const pinned = plain(overview.desktops(clients,{id:1,name:'1'},[2,3,4]));
assert.deepEqual(pinned.map(row=>row.id),[1,2,3,4]);
assert.deepEqual(pinned.map(row=>row.windows.length),[1,0,2,0]);
assert.equal(overview.freeNumber(pinned),5);
assert.deepEqual(plain(overview.desktops(clients,{id:1,name:'1'},[4])).map(row=>row.id),[1,3,4]);

const left=client('0xbb',1,{at:[20,50],focusHistoryID:1});
const right=client('0xaa',1,{at:[980,45],focusHistoryID:0});
for (const order of [[right,left],[left,right]]) {
  assert.deepEqual(plain(overview.spatial(order)).map(c=>c.address),['0xbb','0xaa']);
}

// A fullscreen client gets its own destination. Maximize remains a normal window.
const spaces = plain(overview.spaces([client('0xa',1,{fullscreen:2}),client('0xb',1,{fullscreen:1})],
    {id:1,name:'1'},[2,3],['3','1','full:0xa','2']))
assert.deepEqual(spaces.map(r=>r.key),['3','1','full:0xa','2'])
assert.deepEqual(spaces.filter(r=>r.active).map(r=>r.key),['full:0xa'])
assert.deepEqual(spaces[1].windows.map(w=>w.address),['0xb'])
assert.equal(spaces[2].owner,'1')
assert.deepEqual(plain(overview.reorder(spaces,'2','1')),['3','2','1','full:0xa'])
assert.equal(overview.neighbor(spaces,'2').key,'1')
assert.equal(overview.neighbor(spaces,'3').key,'1')
assert.equal(overview.neighbor(spaces.slice(1,3),'1'),null)
assert.equal(overview.identity('Org.Browser.desktop'),'org.browser')
