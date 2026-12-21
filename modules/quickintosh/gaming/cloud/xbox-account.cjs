// Adapted from Greenlight's authentication, title manager and gamepass
// controller. See Greenlight.LICENSE. No OAuth or streaming token is passed
// to QML, the playback renderer, logs, a command line, or the library cache.
'use strict'
const fs = require('node:fs')
const path = require('node:path')
const { randomBytes } = require('node:crypto')
const { spawnSync } = require('node:child_process')
const { setTimeout: delay } = require('node:timers/promises')
const { Msal, TokenStore, TokenRefreshError } = require('xal-node')
const UserToken = require('xal-node/dist/lib/tokens/usertoken.js').default

const args = ['application','org.quickintosh.QuickGaming','service','xbox']
class StreamingError extends Error {}
function fail(code) { throw new StreamingError(code) }
function secret(operation, input) {
    const action = operation==='store' ? ['store','--label=QuickGaming · Xbox'] : [operation]
    return spawnSync('secret-tool', [...action,...args],
        {input:input || '',encoding:'utf8',timeout:12000,maxBuffer:65536,stdio:['pipe','pipe','pipe']})
}

function fallback() {
    const dir = process.env.QUICKGAMING_XBOX_RUNTIME
    if(!dir || !path.isAbsolute(dir)) fail('storage')
    const st = fs.lstatSync(dir)
    if(!st.isDirectory() || st.uid!==process.getuid() || (st.mode & 0o077)) fail('storage')
    return path.join(dir,'session')
}

function decode(data) {
    const row = JSON.parse(data)
    if(!/^[0-9a-f]{32}$/.test(row.profile) || typeof row.refresh!=='string' || !row.refresh) fail('account')
    return row
}

function load() {
    const file = fallback()
    if(fs.existsSync(file)) {
        const st=fs.lstatSync(file)
        if(!st.isFile() || st.uid!==process.getuid() || (st.mode&0o077) || st.size>65536) fail('storage')
        return {...decode(fs.readFileSync(file,'utf8')),temporary:true}
    }
    const saved=secret('lookup')
    if(saved.status!==0 || !saved.stdout) fail(saved.status===1 && !saved.stderr?'account':'storage')
    return {...decode(saved.stdout),temporary:false}
}

function store(profile,refresh,temporary) {
    if(!refresh) fail('account')
    const file = fallback()
    const blob = JSON.stringify({profile,refresh})
    if(temporary!==true && secret('store',blob).status===0) {
        fs.rmSync(file,{force:true})
        return false
    }
    // Keep the storage choice stable when rotating an existing sign-in.
    if(temporary===false) fail('storage')
    // Without an unlocked Secret Service the sign-in lasts for the current
    // login session only. The runtime directory is owned by this user.
    const tmp = file+'-'+randomBytes(8).toString('hex')
    try {
        fs.writeFileSync(tmp,blob,{mode:0o600,flag:'wx'})
        fs.renameSync(tmp,file)
    } finally {
        fs.rmSync(tmp,{force:true})
    }
    return true
}

function logout(temporary) {
    if(!temporary) {
        const saved=secret('clear')
        if(saved.status!==0) {
            const check=secret('lookup')
            if(saved.status!==1 || check.status!==1 || check.stderr || check.stdout) fail('storage')
        }
    }
    fs.rmSync(fallback(),{force:true})
}

// Greenlight's TokenStore only lives for this process. Refresh rotation
// persists one refresh token via libsecret, never the entire store.
class SessionStore extends TokenStore {
    constructor(loaded) {
        super()
        this.profile=loaded?.profile || randomBytes(16).toString('hex')
        this.temporary=loaded?.temporary
        if(loaded) this.loadJson(JSON.stringify({userToken:{refresh_token:loaded.refresh,expires_in:0,
            expires_on:'1970-01-01T00:00:00.000Z'}}))
    }
    save() { this.temporary=store(this.profile,this.getUserToken()?.data.refresh_token,this.temporary) }
    clear() { this._userToken=undefined }
    removeAll() { this.clear() }
}

async function timed(task,ms=30000) {
    let timer
    try {
        return await Promise.race([task,new Promise((_,reject)=>{
            timer=setTimeout(()=>reject(new StreamingError('network')),ms)
        })])
    } finally { clearTimeout(timer) }
}

async function jsonResponse(response,limit=16*1024*1024) {
    const chunks=[]
    let bytes=0
    if(!response.body) return null
    for await (const chunk of response.body) {
        bytes+=chunk.length
        if(bytes>limit) fail('protocol')
        chunks.push(chunk)
    }
    return bytes ? JSON.parse(Buffer.concat(chunks).toString('utf8')):null
}

async function authorize(msal,vault,emit) {
    const device=await timed(msal.doDeviceCodeAuth())
    if(!device.user_code || !device.device_code || !device.verification_uri) fail('account')
    const expires=Date.now()+Math.min(1200, Number(device.expires_in)||900)*1000
    emit({type:'device',url:device.verification_uri,code:device.user_code})
    // Follow the grant interval, stop on explicit refusal, and back off on
    // slow_down instead of continually restarting a failed sign-in.
    let interval=Math.max(5,Number(device.interval)||5)
    while(Date.now()<expires) {
        await delay(interval*1000)
        const answer=await fetch('https://login.microsoftonline.com/consumers/oauth2/v2.0/token',{
            method:'POST',redirect:'error',signal:AbortSignal.timeout(20000),
            body:new URLSearchParams({client_id:msal._clientId,
                grant_type:'urn:ietf:params:oauth:grant-type:device_code',device_code:device.device_code})})
        const data=await jsonResponse(answer,65536)
        if(data?.error==='authorization_pending') continue
        if(data?.error==='slow_down') {interval+=5;continue}
        if(data?.error==='expired_token') fail('expired')
        if(['authorization_declined','access_denied'].includes(data?.error)) fail('denied')
        if(!answer.ok || !data?.refresh_token || !data?.access_token) fail('account')
        vault.setUserToken(new UserToken(data))
        vault.save()
        return
    }
    fail('expired')
}

function accessError(error) {
    if(error instanceof StreamingError) throw error
    if(error instanceof TokenRefreshError || error?.statuscode===401) fail('account')
    if(error?.statuscode===403) fail('subscription')
    if(error?.statuscode===429) fail('limited')
    fail('network')
}

async function access(login,emit,expected='') {
    const vault=new SessionStore(login?null:load())
    if(expected && vault.profile!==expected) fail('account')
    const msal=new Msal(vault)
    if(login) await authorize(msal,vault,emit)
    else {
        try { await timed(msal.refreshUserToken()) }
        catch(e) { accessError(e) }
    }
    emit({type:'authorized',account:vault.profile,temporary:vault.temporary})
    const grant=await timed(msal.getGssvToken()).catch(accessError)
    if(!grant?.data?.Token) fail('account')
    let token
    for(const product of ['xgpuweb','xgpuwebf2p']) {
        try { token=await timed(msal.getStreamToken(grant.data.Token,product));break }
        catch(e) {
            // Only retry the free offering when the subscription was declined.
            if(product!=='xgpuweb' || ![400,403,404].includes(e?.statuscode)) accessError(e)
        }
    }
    const region=token?.data?.offeringSettings?.regions?.find(row=>row.isDefault===true)
    if(!region || !token.data.gsToken) fail('subscription')
    const server=new URL(region.baseUri)
    if(server.protocol!=='https:' || server.username || server.password || server.port ||
       !server.hostname.endsWith('.xboxlive.com')) fail('protocol')
    const market=/^[A-Z]{2}$/.test(token.data.market)?token.data.market:'US'
    return {msal,origin:server.origin,bearer:token.data.gsToken,market}
}

async function request(session,endpoint,method='GET',body,headers={},signal) {
    if(!/^\/v[1256]\/[A-Za-z0-9/_~.%-]+$/.test(endpoint) ||
       new URL(endpoint,session.origin).pathname!==endpoint) fail('protocol')
    const bound=AbortSignal.timeout(25000)
    const response=await fetch(session.origin+endpoint,{
        method,redirect:'error',signal:signal?AbortSignal.any([bound,signal]):bound,
        headers:{'Content-Type':'application/json','Authorization':'Bearer '+session.bearer,...headers},
        body:body===undefined?undefined:JSON.stringify(body)})
    if(!response.ok) fail(({401:'account',403:'subscription',404:'unavailable',409:'busy',429:'limited'})[response.status]||'network')
    return jsonResponse(response)
}

function entitled(rows) {
    if(!Array.isArray(rows) || rows.length>20000) fail('library')
    return rows.filter(row=>row?.details && (row.details.hasEntitlement===true || row.details.isFreeInStore===true) &&
        typeof row.titleId==='string' && /^[a-zA-Z0-9_.:~-]{1,256}$/.test(row.titleId) &&
        typeof row.details.productId==='string' && /^[a-zA-Z0-9]{1,48}$/.test(row.details.productId))
}

async function titles(session) {
    const library=await request(session,'/v2/titles')
    return entitled(library?.results)
}

async function enrich(session,rows,language) {
    const query=new URLSearchParams({hydration:'RemoteHighSapphire0',market:session.market,language})
    const reply=await fetch('https://catalog.gamepass.com/v3/products?'+query,{
        method:'POST',redirect:'error',signal:AbortSignal.timeout(25000),
        headers:{'Content-Type':'application/json','ms-cv':'0.0','calling-app-name':'QuickGaming','calling-app-version':'1.0.0'},
        body:JSON.stringify({Products:[...new Set(rows.map(v=>v.details.productId))]})})
    if(!reply.ok) fail('library')
    const info=(await jsonResponse(reply,32*1024*1024))?.Products
    if(!info || typeof info!=='object') fail('library')
    const products=new Map(Object.values(info).filter(Boolean).map(x=>[x.StoreId,x]))
    const batch=[]
    for(const game of rows) {
        const product=products.get(game.details.productId) || info[game.details.productId]
        if(!product?.ProductTitle || (product.StoreId && product.StoreId!==game.details.productId)) continue
        const field=(x,cap=200)=>typeof x==='string'?x.slice(0,cap):''
        batch.push({game:game.titleId,variant:game.details.productId,name:field(product.ProductTitle),
            studio:field(product.DeveloperName||product.PublisherName),summary:field(product.ProductDescriptionShort,512),
            image:field((product.Image_Poster || product.Image_Tile)?.URL,2048),banner:field(product.Image_Hero?.URL,2048)})
    }
    return batch
}

async function sync(action,emit) {
    if(action.op==='logout') {logout(action.temporary);return}
    if(!['login','sync'].includes(action.op)) fail('command')
    const session=await access(action.op==='login',emit,action.account)
    const list=await titles(session)
    let complete=0
    for(let i=0;i<list.length;i+=100) {
        const batch=await enrich(session,list.slice(i,i+100),action.language)
        complete+=batch.length
        emit({type:'batch',games:batch})
    }
    if(list.length && !complete) fail('library')
}

function reason(error) { return error instanceof StreamingError ? error.message:'network' }

module.exports={access,entitled,request,titles,reason,fail,timed,StreamingError}
if(require.main===module) {
    const emit=msg=>process.stdout.write(JSON.stringify(msg)+'\n')
    console.log=console.warn=console.error=console.debug=()=>{}
    let raw=''
    process.stdin.setEncoding('utf8')
    process.stdin.on('data',data=>{raw+=data;if(raw.length>8192)process.exit(1)})
    process.stdin.on('end',async()=>{
        try { await sync(JSON.parse(raw),emit);emit({type:'done'}) }
        catch (e) { emit({type:'error',error:reason(e)}) }
        process.stdout.write('',()=>process.exit(0))
    })
}
