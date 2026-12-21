// Offline contract through the packaged authentication SDK and session client.
// Replace only I/O. Nothing may reach the desktop keyring or a real account.
'use strict'
const assert = require('node:assert/strict')
const path = require('node:path')
const fs = require('node:fs')
const os = require('node:os')
const local = require('node:module').createRequire(path.resolve(process.argv[2], 'xbox-account.cjs'))
const runtime = fs.mkdtempSync(path.join(os.tmpdir(), 'quickgaming-xbox-'))
process.env.QUICKGAMING_XBOX_RUNTIME = runtime
const profile = 'ab'.repeat(16)
const file = path.join(runtime, 'session')
const credential = JSON.stringify({profile,refresh:'old'})
const calls = [], offers = [], keyring = []
const origin = 'https://example.xboxlive.com'
const owned = {titleId:'test:game~1',details:{productId:'PRODUCT',hasEntitlement:true}}
const launch = {account:profile,title:owned.titleId,product:'PRODUCT',settings:{language:'pt-BR'},
                display:{width:1920,height:1080,scale:1},chrome:'145'}
const sessionPath = '/v5/sessions/cloud/game~1'
let states = [], offerError=403, products=[owned], onStart, sessionId=sessionPath

require('node:child_process').spawnSync = (cmd,args) => {
    assert.equal(cmd,'secret-tool')
    keyring.push(args[0])
    return args[0]==='lookup' ? {status:0,stdout:credential} : {status:1,stderr:'locked'}
}
require('node:timers/promises').setTimeout = async (ms,_,opts) => {
    assert.ok([3000,1250,450].includes(ms))
    opts?.signal?.throwIfAborted()
}

const Http = local('xal-node/dist/lib/http.js').default
Http.prototype.postRequest = async (host,endpoint,headers,raw) => {
    const ok = data => ({body:()=>data})
    switch (host) {
    case 'login.microsoftonline.com':
        assert.ok(['old','updated'].includes(new URLSearchParams(raw).get('refresh_token')))
        return ok({refresh_token:'updated',access_token:'access',expires_in:3600})
    case 'user.auth.xboxlive.com': return ok({Token:'user'})
    case 'xsts.auth.xboxlive.com': return ok({Token:'grant'})
    case 'login.live.com': return ok({access_token:'transfer'})
    case 'xgpuweb.gssv-play-prod.xboxlive.com':
    case 'xgpuwebf2p.gssv-play-prod.xboxlive.com':
        offers.push(JSON.parse(raw).offeringId)
        if(offerError && offers.at(-1)==='xgpuweb') throw {statuscode:offerError}
        return ok({gsToken:'bound',market:'BR',offeringSettings:{regions:[{baseUri:origin,isDefault:true}]}})
    default: assert.fail('unknown SDK destination')
    }
}
global.fetch = async (url,opts) => {
    assert.equal(opts.redirect,'error')
    assert.equal(opts.headers.Authorization,'Bearer bound')
    assert.equal(new URL(url).origin,origin)
    const route = url.slice(origin.length)
    const body = opts.body && JSON.parse(opts.body)
    const reply = data=>Response.json(data)
    calls.push([opts.method,route,body])
    if(route==='/v2/titles') return reply({results:products})
    if(route==='/v5/sessions/cloud/play') {
        assert.equal(body.titleId,launch.title)
        assert.equal(body.settings.locale,'pt-BR')
        assert.equal(body.settings.enableOptionalDataCollection,false)
        assert.equal(JSON.parse(opts.headers['X-MS-Device-Info']).dev.os.name,'linux')
        if(onStart) await onStart()
        return reply({sessionPath:sessionId})
    }
    if(route==='/v1/waittime/test%3Agame~1') return reply({estimatedTotalWaitTimeInSeconds:61})
    if(route===sessionPath+'/state') return reply({state:states.shift()})
    if(route===sessionPath+'/connect') {
        assert.deepEqual(body,{userToken:'transfer'})
        return reply({})
    }
    if(route===sessionPath+'/keepalive') return reply({})
    if(route===sessionPath+'/sdp' || route===sessionPath+'/ice') {
        if(opts.method==='POST') return reply({})
        return reply({exchangeResponse:JSON.stringify(route.endsWith('/ice')
            ? [{candidate:'remote',sdpMid:'0',sdpMLineIndex:0},null] : {sdp:'v=0 answer'})})
    }
    if(opts.method==='DELETE' && route===sessionPath) return new Response(null,{status:204})
    assert.fail('unexpected request')
}

const xbox = local('./xbox-account.cjs')
const XboxSession = local('./xbox-stream.cjs')
const observed = (method,suffix) => calls.filter(([m,p])=>m===method && p.endsWith(suffix))
async function check() {
    fs.writeFileSync(file,credential,{mode:0o600})
    const events=[]
    const session = new XboxSession(launch,(...args)=>events.push(args))
    states=['WaitingForResources','Provisioning','ReadyToConnect','ReadyToConnect','Provisioned']
    await session.start()
    assert.ok(session.active)
    assert.deepEqual(offers,['xgpuweb','xgpuwebf2p'])
    assert.deepEqual(keyring,[])
    assert.deepEqual(JSON.parse(fs.readFileSync(file)),{profile,refresh:'updated'})
    assert.equal(fs.statSync(file).mode & 0o777,0o600)
    assert.equal(observed('POST','/connect').length,1)
    assert.deepEqual(events.find(e=>e[0]==='waiting'),['waiting',2])
    for(const channel of ['sdp','chat']) assert.equal(await session.exchange(channel,'v=0 offer'),'v=0 answer')
    const sdp=observed('POST','/sdp')
    assert.equal(sdp[0][2].configuration.input.maxVersion,8)
    assert.equal(sdp[1][2].configuration.isMediaStreamsChatRenegotiation,true)
    assert.deepEqual(await session.exchange('ice',[{candidate:'local'}]),
        [{candidate:'remote',sdpMid:'0',sdpMLineIndex:0}])
    await assert.rejects(session.exchange('ice',[{}]),/protocol/)
    await Promise.all([session.keepalive(),session.keepalive()])
    assert.equal(observed('POST','/keepalive').length,1)
    assert.equal(observed('DELETE',sessionPath).length,0)
    await Promise.all([session.stop(),session.stop()])
    assert.equal(observed('DELETE',sessionPath).length,1)
    await assert.rejects(session.exchange('chat','v=0 test'),/unavailable/)

    const create=()=>new XboxSession(launch,()=>{})
    calls.length=0
    products=[{...owned,details:{productId:'PRODUCT'}},{...owned,details:{productId:'OTHER',isFreeInStore:true}}]
    await assert.rejects(create().start(),/ownership/)
    await assert.rejects(new XboxSession({...launch,account:'aa'.repeat(16)},()=>{}).start(),/account/)
    assert.equal(observed('POST','/play').length,0)
    products=[{...owned,details:{productId:'PRODUCT',isFreeInStore:true}}]
    offerError=0
    for(const [state,reason] of [['Failed',/unavailable/],['Agreement',/unsupported/]]) {
        const current=create()
        states=[state]
        await assert.rejects(current.start(),reason)
        await current.stop()
    }
    calls.length=0
    const cancelled=create()
    onStart=()=>cancelled.stop()
    await cancelled.start()
    await cancelled.stop()
    assert.equal(observed('DELETE',sessionPath).length,1)
    assert.equal(observed('GET','/state').length,0)
    onStart=null
    sessionId='/v5/sessions/cloud/..'
    await assert.rejects(create().start(),/protocol/)
    offers.length=0
    offerError=503
    await assert.rejects(create().start(),/network/)
    assert.deepEqual(offers,['xgpuweb'])
    assert.deepEqual(keyring,[])
    fs.unlinkSync(file)
    await assert.rejects(create().start(),/storage/)
    assert.deepEqual(keyring,['lookup','store'])
    assert.equal(fs.existsSync(file),false)
    console.log('Xbox offline session, entitlement, storage, queue, negotiation and cancellation OK')
}
check().finally(()=>fs.rmSync(runtime,{recursive:true,force:true})).catch(error=>{
    console.error(error)
    process.exitCode=1
})
