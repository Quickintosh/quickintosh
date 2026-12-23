// Run against the generated QML service methods, without changing user data.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const gridSource = fs.readFileSync(process.argv[2]+'/services/NotificationGrid.js','utf8')
const slots = Function(gridSource+'\nreturn {rowMap}')()
function service(name, methods, root, ShellConfig) {
    const text = fs.readFileSync(process.argv[2]+'/services/'+name+'.qml','utf8')
    for (const method of methods) {
        const start = text.indexOf('    function '+method+'(')
        assert(start >= 0)
        const body = text.slice(start, text.indexOf('\n    }', start)+6)
        root[method] = Function('root','ShellConfig','GridSlots','return '+body)(root,ShellConfig,slots)
    }
    return root
}
const widgets = service('WidgetState',['matchWidget','hasWidget','addWidget','addWidgetAt'],{
    desktop:[], notifCenter:[], freeSlot:()=>({x:1,y:1}), desktopSize:()=>({w:1,h:1}), collides:()=>false, recordOrigin(){}, areaWidth:100, areaHeight:100, snap:()=>({x:2,y:2}),
    listOf(zone){return (zone==='desktop'?this.desktop:this.notifCenter).slice()},
    setList(zone,list){this[zone==='desktop'?'desktop':'notifCenter']=list}
})
widgets.addWidget('notification','clock','s')
widgets.addWidget('notifCenter','clock','s','','auto')
assert.equal(widgets.notifCenter.length,1)
widgets.addWidget('notifCenter','clock','m')
widgets.addWidget('notifCenter','clock','s','digital')
widgets.addWidget('notifCenter','clock','s','','clear')
assert.equal(widgets.notifCenter.length,4)
for(let i=0;i<2;i++)widgets.addWidgetAt('desktop','clock','s','',0,0,'auto')
assert.equal(widgets.desktop.length,1)
widgets.desktop=[]
widgets.addWidget('desktop','clock','s')
assert.equal(widgets.desktop.length,1)
const panel={items:[],infoOf:()=>({h:1,w:1}),packedLayout:{}}
service('ControlCatalog',['compact','add','place'],panel,{
    options:{controlCenter:panel},ccWidgetVisible:type=>panel.items.some(i=>i.type===type)
})
panel.add('mic')
panel.add('mic')
panel.place(null,'mic',2,3)
assert.equal(panel.items.length,1)
panel.place(panel.items[0].uid,'mic',3,4)
assert.equal(panel.items[0].x,3)
panel.items=[]
panel.place(null,'mic',1,1)
assert.equal(panel.items.length,1)

for (const type of ['controllersWidget', 'gameModeWidget']) {
    panel.add(type)
    panel.place(null,type,0,1)
    panel.add(type)
    assert.equal(panel.items.filter(item=>item.type===type).length,1)
}
assert.equal(panel.items.length,3)
