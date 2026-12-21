// Run with node tests/controller-layouts.cjs. No Qt or photo downloads needed.
const fs = require("node:fs")
const vm = require("node:vm")
const assert = require("node:assert/strict")
const dir = __dirname + "/../modules/quickintosh/controllers/"
const source = file => fs.readFileSync(dir+file,"utf8")
const geometry = {}
vm.runInNewContext(source("PadGeometry.js").replace(".pragma library",""),geometry)
const layouts = JSON.parse(source("Controllers.qml").split("property var layouts: ")[1].split(/\n\s*function\s+/)[0])
const native = source("native/settings.h").split("> layouts{")[1].split("};")[0]
const catalog = JSON.parse(source("photos/catalog.json"))
const photos = new Set([...Object.keys(catalog),"joyPair"])
const modelSources = {asymmetric:"xbox",switch:"switchPro",f310:"symmetric"}
const used = new Set()
const ids = new Set()
let regions=0

function check(name,mini=false) {
    const anchors = geometry.anchors(name,mini)
    assert.ok(anchors.length>=4,name)
    const coords = new Map()
    for(const [code,x,y,w,h,tag] of anchors) {
        assert(!coords.has(code),name+" duplicate input "+code)
        assert(Number.isInteger(code) && code>=-4 && code<26)
        assert(x>0 && x<1 && y>0 && y<1,name+" out of frame "+code)
        assert(!w || w>0 && w<=1)
        assert(!h || h>0 && h<=1)
        if(tag && tag.length)assert([0,1].includes(tag[0]) && tag[1]>0 && tag[1]<1)
        coords.set(code,{x,y})
        regions++
    }
    for(const [n,{x,y}] of coords)
        for(const [i,c] of coords)
            if(i!==n)assert(Math.hypot(c.x-x,c.y-y)>.018,name+" overlaps "+n+" and "+i)
    const directions = [11,12,13,14].filter(i=>coords.has(i))
    if(directions.length)assert.equal(directions.length,4)
    return coords
}
for (const [key,title,family] of layouts.slice(1)) {
    assert(!ids.has(key))
    ids.add(key)
    assert(native.includes('{"'+key+'","'+family+'"}'),title)
    const photo = modelSources[key]||key
    used.add(photo)
    assert(photos.has(photo),title)
    check(key)
}
assert.deepEqual(used,photos)
assert.equal((native.match(/\{"/g)||[]).length,ids.size)
assert.equal(ids.size,26)
assert(geometry.anchors("unknown").length===0)
assert(check("joyRight",true).get(0).x>.6)
assert(check("joyLeft",true).get(0).x<.4)
assert(check("dualshock").get(0).y>.40)
assert(check("xbox360").get(5).y>.24)
for (const {url,sha256,page} of Object.values(catalog)) {
    assert(url.startsWith("https://") && page.startsWith("https://"))
    assert(/^[a-f0-9]{64}$/.test(sha256))
}
console.log("PASS "+ids.size+" layouts, "+photos.size+" photos, "+regions+" region checks")
