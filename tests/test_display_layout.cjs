// Pure geometry of the display arrangement: magnet, collisions and resizing.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path')
const file=path.join(__dirname,'../modules/quickintosh/display-wallpaper/DisplayLayout.js')
const source=fs.readFileSync(file,'utf8').replace('.pragma library','')
const L=new Function(source+';return {intersects,effectiveScale,magnet,separate,resize}')()
const r=(id,x,y,w=1920,h=1080)=>({id,x,y,w,h})
const at=(list,id)=>{const m=list.find(s=>s.id===id);return [m.x,m.y]}
const clean=list=>list.forEach((a,i)=>list.slice(i+1).forEach(b=>assert(!L.intersects(a,b),JSON.stringify([a,b]))))

// Touching edges are not a collision.
assert(!L.intersects(r('a',0,0),r('b',1920,0)))
assert(L.intersects(r('a',0,0),r('b',1919,0)))

// The magnet joins nearby edges and leaves distant displays alone.
const a=r('a',0,0)
assert.deepEqual(L.magnet(r('b',1985,40),[a],100),{x:1920,y:0})
assert.deepEqual(L.magnet(r('b',-1870,-30),[a],100),{x:-1920,y:0})
assert.deepEqual(L.magnet(r('b',60,1130),[a],100),{x:0,y:1080})
assert.deepEqual(L.magnet(r('b',2400,500),[a],100),{x:2400,y:500})
assert.deepEqual(L.magnet(r('b',1985,400),[a],100),{x:1920,y:400})
// Smaller displays also align by center and by the far edge.
assert.deepEqual(L.magnet(r('b',1930,150,1280,800),[a],30),{x:1920,y:140})
assert.deepEqual(L.magnet(r('b',1930,270,1280,800),[a],30),{x:1920,y:280})

// A drop on top of another display goes to the nearest free edge.
assert.deepEqual(L.separate(r('b',1500,100),[a]),{x:1920,y:100})
assert.deepEqual(L.separate(r('b',100,900),[a]),{x:100,y:1080})
assert.deepEqual(L.separate(r('b',2400,500),[a]),{x:2400,y:500})
const row=[a,r('b',1920,0)]
const c=r('c',1000,200);Object.assign(c,L.separate(c,row));clean([...row,c])

// Growing pushes neighbours, shrinking pulls them back, gaps are preserved.
const desk=[r('e',0,0,1280,800),r('h',1280,0),r('d',3200,0)]
const grown=L.resize(desk,'e',1920,1200)
assert.deepEqual([at(grown,'e'),at(grown,'h'),at(grown,'d')],[[0,0],[1920,0],[3840,0]]);clean(grown)
const back=L.resize(grown,'e',1280,800)
assert.deepEqual([at(back,'h'),at(back,'d')],[[1280,0],[3200,0]])
assert.deepEqual(at(L.resize([a,r('b',2500,0)],'a',2560,1440),'b'),[3140,0])
assert.deepEqual(at(L.resize([a,r('b',0,1080)],'a',1280,720),'b'),[0,720])
assert.deepEqual(at(L.resize([a,r('b',-1920,0)],'a',2560,1440),'b'),[-1920,0])
assert.deepEqual(desk.map(s=>s.x),[0,1280,3200],'input untouched')
// Shrinking must not pull one neighbour into another, and old overlaps heal.
clean(L.resize([a,r('top',0,-1080),r('side',1920,-500)],'a',1280,720))
clean(L.resize([a,r('b',600,0),r('c',700,10)],'a',2560,1440))
// Pseudo-random layouts never overlap after an operation.
let seed=7;const rnd=n=>(seed=seed*16807%2147483647)%n
for(let i=0;i<3000;i++){
 const list=[]
 for(let j=0;j<2+rnd(4);j++){const s=r('m'+j,rnd(6000)-3000,rnd(4000)-2000,800+rnd(3000),600+rnd(1600));Object.assign(s,L.separate(s,list));list.push(s)}
 clean(list);clean(L.resize(list,'m0',800+rnd(3000),600+rnd(1600)))
}

// Same scale correction as Hyprland, otherwise the drawn and real sizes differ.
assert.equal(L.effectiveScale(1920,1080,1),1)
assert.equal(L.effectiveScale(1920,1200,1.5),1.5)
assert.equal(L.effectiveScale(1920,1080,1.25),1.25)
assert.equal(L.effectiveScale(1920,1080,.85),100/120)
assert.equal(L.effectiveScale(1920,1080,1.1),1.2)
console.log('DISPLAY_LAYOUT_OK')
