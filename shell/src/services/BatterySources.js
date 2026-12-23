.pragma library

// Match a hardware address exactly, never names, player slots or vendors.
// Tags live for one manager session and are never returned in diagnostics.
function tag(prefix, value) {
    const digits=String(value || "").toLowerCase().replace(/[:_-]/g,"")
    if (!prefix || !/^[0-9a-f]{12}$/.test(digits) || digits==="000000000000" || digits==="ffffffffffff") return ""
    return Qt.md5(prefix+digits)
}

function deviceTag(prefix, device) {
    return tag(prefix,device?.address) || pathTag(prefix,device?.dbusPath)
}

// Unambiguous live match only. Names, inactive pairing records, and a
// second interface exposing the same tag are unsafe for device actions.
function pairedController(pad, pads, devices, prefix) {
    if(!pad?.link || pad.connection!=="Bluetooth" || !prefix)return null
    const endpoints=pads.filter(p=>p.link===pad.link)
    if(endpoints.length!==1 || endpoints[0].id!==pad.id)return null
    const found=devices.filter(d=>d?.connected && d.paired && !d.pairing && deviceTag(prefix,d)===pad.link)
    return found.length===1?found[0]:null
}

function pathTag(prefix,path) {
    const match=String(path || "").match(/(?:^|\/dev_|hid[-_]|battery[-_])([a-f\d]{2}(?:[:_-]?[a-f\d]{2}){5})(?=$|[-_\/])/i)
    return match ? tag(prefix,match[1]) : ""
}

function percent(fraction) {
    return typeof fraction==="number" && fraction>=0 && fraction<=1 ? Math.round(fraction*100) : -1
}

function resolve(pads,blue,power) {
    // Rebuild from the live lists, including disconnected BlueZ keys. A late
    // UPower object must not bring a disconnected Bluetooth device back.
    const sources=[]
    const taken=new Set()
    const offline=new Set()
    for (const item of blue) {
        if (item.connected) sources.push(Object.assign({source:"Bluetooth"},item))
        else if(item.link) offline.add(item.link)
    }
    for (const item of power) {
        const peer=item.link && sources.find(d=>d.link===item.link)
        if(!peer && (item.bluetooth || offline.has(item.link))) continue
        if(!peer) {
            sources.push(Object.assign({source:"UPower"},item))
            continue
        }
        if(peer.battery<0 && item.battery>=0) {
            peer.battery=item.battery
            peer.source="UPower"
        }
        if(item.charging || item.full) {
            peer.charging=!!item.charging
            peer.full=!!item.full
        }
        if(item.gamepad) peer.gamepad=true
    }
    const devices=pads.map(d=>{
        const peer=d.link && sources.find(s=>s.link===d.link && !taken.has(s))
        const measured=Number.isInteger(d.battery) && d.battery>=0 && d.battery<=100
        const state=Object.assign({},d,{
            gamepad:true, battery:measured ? d.battery : -1, source:measured ? "SDL" : "",
            charging:!!d.charging, full:!!d.full
        })
        if(peer) {
            taken.add(peer)
            if(!measured && peer.battery>=0) {
                state.battery=peer.battery
                state.source=peer.source
            }
            if(!measured && !state.full && !state.charging) {
                state.charging=!!peer.charging
                state.full=!!peer.full
            }
            if(!state.connection || state.connection==="Wireless") state.connection=peer.connection || state.connection
            state.paired=!!peer.paired
        }
        return state
    })
    const pending=sources.filter(s=>!taken.has(s))
    const list=devices.slice().sort((a,b)=>a.player-b.player)
        .concat(pending.sort((a,b)=>(a.battery<0)-(b.battery<0)))
    return {pads:devices,accessories:list}
}
