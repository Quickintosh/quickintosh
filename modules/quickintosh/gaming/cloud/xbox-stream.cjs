// Greenlight-compatible cloud session state machine and channel contracts.
// Based on packages/desktop/main/helpers/{xcloudapi,streammanager}.ts and
// packages/player/src/server/index.ts. See Greenlight.LICENSE.
'use strict'
const { setTimeout: delay } = require('node:timers/promises')
const { access, request, titles, fail, timed } = require('./xbox-account.cjs')

function channel(maxVersion) { return {minVersion:1,maxVersion} }
const configuration = {
    chatConfiguration:{bytesPerSample:2,expectedClipDurationMs:20,format:{codec:'opus',container:'webm'},
        numChannels:1,sampleFrequencyHz:24000},
    chat:channel(1),control:channel(3),input:channel(8),message:channel(1)
}

class XboxSession {
    constructor(launch,notify) {
        this.launch=launch
        this.notify=notify
        this.abort=new AbortController()
        this.path=''
        this.active=false
        this.closing=false
    }

    async start() {
        this.notify('access')
        const {title,product,account,settings}=this.launch
        this.access=await access(false,()=>{},account)
        const eligible=(await titles(this.access)).find(item=>item.titleId===title && item.details.productId===product)
        if(!eligible) fail('ownership')
        if(this.closing) return
        this.notify('starting')
        // Request a standard web stream. Resolution and FPS are negotiated
        // by Xbox. Do not override the region, device or account tier.
        const payload={clientSessionId:'',titleId:title,systemUpdateGroup:'',serverId:'',fallbackRegionNames:[],
            settings:{nanoVersion:'V3;WebrtcTransport.dll',enableOptionalDataCollection:false,
                enableTextToSpeech:false,highContrast:0,locale:settings.language,
                useIceConnection:false,timezoneOffsetMinutes:-new Date().getTimezoneOffset(),
                sdkType:'web',osName:'linux'}}
        const {display,chrome}=this.launch
        const headers={}
        if(display && chrome) {
            headers['X-MS-Device-Info']=JSON.stringify({
                appInfo:{env:{clientAppId:'org.quickintosh.QuickGaming',clientAppType:'browser',
                    clientAppVersion:'1.0.0',clientSdkVersion:'0.2.11',httpEnvironment:'prod',sdkInstallId:''}},
                dev:{hw:{make:'unknown',model:'unknown',sdktype:'web'},
                    os:{name:'linux',platform:'desktop'},
                    displayInfo:{dimensions:{widthInPixels:display.width,heightInPixels:display.height},
                        pixelDensity:{dpiX:display.scale,dpiY:display.scale}},
                    browser:{browserName:'chrome',browserVersion:chrome}}
            })
        }
        const started=await request(this.access,'/v5/sessions/cloud/play','POST',payload,headers)
        const path='/'+String(started?.sessionPath || '').replace(/^\/+/,'')
        if(!/^\/v5\/sessions\/cloud\/[A-Za-z0-9._~-]{1,160}$/.test(path)) fail('protocol')
        if(path.endsWith('/.') || path.endsWith('/..')) fail('protocol')
        this.path=path
        if(this.closing) {await this.stop();return}
        let waiting=0,transferred=false
        while(!this.closing) {
            const result=await this.send('state')
            switch(result?.state) {
            case 'Provisioned':
                this.active=true
                this.notify('linking')
                return
            case 'WaitingForResources':
                if((waiting++%20)===0) {
                    let seconds=0
                    try {
                        const info=await request(this.access,'/v1/waittime/'+encodeURIComponent(title))
                        seconds=Number(info?.estimatedTotalWaitTimeInSeconds)
                    } catch { /* Queue estimates are optional. */ }
                    this.notify('waiting',Number.isFinite(seconds) && seconds>0 ? Math.ceil(seconds/60):0)
                }
                break
            case 'ReadyToConnect':
                if(!transferred) {
                    const proof=await timed(this.access.msal.getMsalToken())
                    if(!proof?.data?.lpt) fail('account')
                    await this.send('connect',{userToken:proof.data.lpt})
                    transferred=true
                }
                this.notify('linking')
                break
            case 'Provisioning':
            case 'Pending':
                this.notify('starting')
                break
            case 'Failed':
            case 'Terminated':
                fail('unavailable')
                break
            default:
                // Unknown states can require new agreements or interstitials.
                // Only the service can authorize those.
                fail('unsupported')
            }
            await delay(result.state==='WaitingForResources'?3000:1250,undefined,{signal:this.abort.signal})
        }
    }

    send(part,body) {
        if(!this.path || this.closing) fail('unavailable')
        return request(this.access,this.path+'/'+part,body===undefined?'GET':'POST',body,{},this.abort.signal)
    }

    async exchange(name,value) {
        if(!this.active) fail('unavailable')
        const ice=name==='ice'
        if(!['sdp','chat','ice'].includes(name)) fail('command')
        const channel=ice?'ice':'sdp'
        if(ice) {
            if(!Array.isArray(value) || value.length>128 || value.some(v=>
                !v || typeof v.candidate!=='string' || v.candidate.length>4096)) fail('protocol')
            await this.send(channel,{messageType:'iceCandidate',candidate:value})
        } else {
            if(typeof value!=='string' || value.length>262144 || !value.startsWith('v=0')) fail('protocol')
            await this.send(channel,{messageType:'offer',sdp:value,configuration:
                name==='chat'?{isMediaStreamsChatRenegotiation:true}:configuration})
        }
        for(let n=0;n<35;++n) {
            const answer=await this.send(channel)
            if(answer?.exchangeResponse) {
                const reply=JSON.parse(answer.exchangeResponse)
                if(ice && Array.isArray(reply)) return reply.filter(v=>v && typeof v.candidate==='string')
                    .map(v=>({candidate:v.candidate,sdpMid:v.sdpMid,sdpMLineIndex:v.sdpMLineIndex}))
                if(!ice && typeof reply.sdp==='string') return reply.sdp
                fail('protocol')
            }
            if(answer?.errorDetails) fail('unavailable')
            await delay(450,undefined,{signal:this.abort.signal})
        }
        fail('network')
    }

    async keepalive() {
        if(!this.active || this.closing || this.polling) return
        this.polling=true
        try { await this.send('keepalive',{}) } finally { this.polling=false }
    }

    async stop() {
        this.active=false
        this.closing=true
        this.abort.abort()
        const target=this.path
        this.path=''
        // Never send DELETE for any other session, or on focus loss.
        if(target) await timed(request(this.access,target,'DELETE'),4000).catch(()=>{})
    }
}

module.exports=XboxSession
