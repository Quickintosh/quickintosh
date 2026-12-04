// Single-account ChatGPT web transport. No Codex fallback or browser-profile access.
import {randomUUID} from 'node:crypto';
export const voices=['arbor','breeze','cove','ember','juniper','maple','sol','spruce','vale'];
export function webVoiceSession(options={}){
 const context={};for(const [key,value] of [['conversation_id',options.conversationId],['parent_message_id',options.parentMessageId]])if(typeof value==='string' && /^[a-zA-Z0-9_-]{1,128}$/.test(value))context[key]=value;
 const id=randomUUID(),voice=voices.includes(options.voice)?options.voice:'vale';
 return {...context,backend_reasoning_effort:'instant',language_code:['en','pt','es'].includes(options.language)?options.language:'auto',requested_default_model:'',voice:({arbor:'fathom',sol:'glimmer',spruce:'orbit'})[voice] || voice,voice_session_id:id,voice_status_request_id:id,timezone_offset_min:Number.isInteger(options.timezoneOffsetMinutes)&&Math.abs(options.timezoneOffsetMinutes)<=1440?options.timezoneOffsetMinutes:0,timezone:typeof options.timezone==='string'&&options.timezone.length<100?options.timezone:'UTC',voice_mode:'wingman',model_slug:'',model_slug_advanced:'',client_tools:[],history_and_training_disabled:false,conversation_mode:{kind:'primary_assistant'},enable_message_streaming:true};
}
export async function signalWebVoice({token,sdp,session,deviceId,fetchImpl=fetch,signal}){
 if(typeof sdp!=='string'||!sdp.startsWith('v=0')||sdp.length>131072) return Response.json({error:'invalid_offer'},{status:400});
 const form=new FormData();form.set('sdp',sdp);form.set('session',JSON.stringify(webVoiceSession(session)));
 let response;try{response=await fetchImpl('https://chatgpt.com/realtime/wm?dcid=0',{method:'POST',headers:{authorization:'Bearer '+token,accept:'application/sdp',origin:'https://chatgpt.com',referer:'https://chatgpt.com/','oai-device-id':deviceId || randomUUID(),'oai-language':['en','pt','es'].includes(session?.language)?session.language:'en','oai-session-id':randomUUID(),'oai-client-version':'prod-fb4a8a2a751dfec391053cfd7b01c52699ccf78c','oai-client-build-number':'8370486'},body:form,signal:signal?AbortSignal.any([signal,AbortSignal.timeout(20000)]):AbortSignal.timeout(20000)})}catch(error){if(signal?.aborted)throw error;return Response.json({error:'voice_unavailable'},{status:502})}
 if(!response.ok)return Response.json({error:response.status===401?'web_authentication_required':response.status===429?'usage_limit_reached':'voice_unavailable'},{status:response.status===401?401:response.status===429?429:502});
 const answer=await response.text();if(!answer.trimStart().startsWith('v=0'))return Response.json({error:'voice_unavailable'},{status:502});
 return new Response(answer,{headers:{'content-type':'application/sdp'}});
}
