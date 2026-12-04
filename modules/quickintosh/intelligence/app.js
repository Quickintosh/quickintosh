import {connectChatGPTRealtime} from '/sdk/realtime-browser.ts';
import {captionDelta} from '/web-captions.js';
import {renderAnswerInto} from '/answer-renderer.js';
const $=id=>document.getElementById(id),lang=new URLSearchParams(location.search).get('lang') || 'en';
const strings={
 en:{type:'Type to Inteligence',talk:'Talk to Inteligence',connecting:'Connecting…',thinking:'Thinking…',error:'Inteligence could not connect. Please try again.',limit:'Your ChatGPT usage limit has been reached. Try again after your limit resets.',rate:'ChatGPT is busy. Please wait a moment and try again.',auth:'Sign in to ChatGPT again in Settings.',model:'This model is not available for your account. Choose another in Settings.',noModels:'No conversation model is available for your account.',timeout:'Voice did not connect. You can type your request or try again.',microphone:'The microphone is unavailable. Check your input device and microphone permission.',errorTitle:'Unable to complete your request',limitTitle:'ChatGPT limit reached',retry:'Try Again',typeInstead:'Type Instead',signinTitle:'Sign in to ChatGPT',description:'Connect your account in Settings or continue in your browser.',signIn:'Sign In…',clear:'New request',enterCode:'Enter this code in your browser'},
 pt:{type:'Digite para Inteligence',talk:'Fale com Inteligence',connecting:'Conectando…',thinking:'Pensando…',error:'Inteligence não conseguiu conectar. Tente novamente.',limit:'Você atingiu o limite de uso do ChatGPT. Tente novamente quando seu limite for renovado.',rate:'O ChatGPT está ocupado. Aguarde um momento e tente novamente.',auth:'Entre novamente no ChatGPT nas Settings.',model:'Este modelo não está disponível para sua conta. Escolha outro nas Settings.',noModels:'Nenhum modelo de conversa está disponível para sua conta.',timeout:'A voz não conectou. Você pode digitar seu pedido ou tentar novamente.',microphone:'O microfone está indisponível. Verifique o dispositivo de entrada e a permissão do microfone.',errorTitle:'Não foi possível concluir o pedido',limitTitle:'Limite do ChatGPT atingido',retry:'Tentar novamente',typeInstead:'Digitar',signinTitle:'Entrar no ChatGPT',description:'Conecte sua conta nas Settings ou continue pelo navegador.',signIn:'Iniciar sessão…',clear:'Novo pedido',enterCode:'Digite este código no navegador'},
 es:{type:'Escribe a Inteligence',talk:'Habla con Inteligence',connecting:'Conectando…',thinking:'Pensando…',error:'Inteligence no pudo conectar. Inténtalo de nuevo.',limit:'Has alcanzado el límite de ChatGPT. Inténtalo cuando se restablezca tu límite.',rate:'ChatGPT está ocupado. Espera un momento e inténtalo de nuevo.',auth:'Inicia sesión otra vez en ChatGPT en Settings.',model:'Este modelo no está disponible para tu cuenta. Elige otro en Settings.',noModels:'No hay modelos de conversación disponibles para tu cuenta.',timeout:'La voz no se conectó. Puedes escribir tu solicitud o intentarlo de nuevo.',microphone:'El micrófono no está disponible. Revisa el dispositivo de entrada y el permiso del micrófono.',errorTitle:'No se pudo completar tu solicitud',limitTitle:'Límite de ChatGPT alcanzado',retry:'Reintentar',typeInstead:'Escribir',signinTitle:'Conectar con ChatGPT',description:'Conecta tu cuenta en Settings o continúa en el navegador.',signIn:'Iniciar sesión…',clear:'Nueva solicitud',enterCode:'Introduce este código en el navegador'}
};
const t=strings[lang] || strings.en;
let native,live,voiceAbort,textAbort,mode=new URLSearchParams(location.search).get('mode')==='voice' ? 'voice':'text',history=[],voiceTurn,preferences={},conversation={},model='',busy=false,poll,closing=false,lastText='',transition=0,resizePending=false,lastHeight=0,voiceTimer;
const resize=()=>{if(resizePending)return;resizePending=true;requestAnimationFrame(()=>{resizePending=false;const height=$('surface').offsetHeight+12;if(native && height!==lastHeight){lastHeight=height;native.resize(height)}})};
new ResizeObserver(resize).observe($('surface'));
const bridgeReady=new Promise(resolve=>new QWebChannel(qt.webChannelTransport,channel=>{native=channel.objects.native;resize();resolve()}));
function resultVisibility(){$('result').hidden=$('account').hidden && $('error').hidden && !$('messages').children.length;resize()}
function errorCode(error){return error?.code || (['NotAllowedError','NotFoundError','NotReadableError'].includes(error?.name)?'microphone_unavailable':'service_unavailable')}
function showError(error){const code=errorCode(error);if(code==='authentication_required' || code==='web_authentication_required'){model='';$('account').hidden=false;$('signinDescription').textContent=t.auth;$('signin').disabled=false;$('error').hidden=true;setState('idle');resultVisibility();return}$('errorTitle').textContent=code==='usage_limit_reached' ? t.limitTitle:t.errorTitle;$('errorMessage').textContent=({usage_limit_reached:t.limit,rate_limit:t.rate,authentication_required:t.auth,model_unavailable:t.model,no_models:t.noModels,voice_timeout:t.timeout,microphone_unavailable:t.microphone})[code] || t.error;$('retry').hidden=code==='usage_limit_reached';$('typeInstead').hidden=mode==='text';$('error').hidden=false;setState('idle');resultVisibility()}
function clearError(){$('error').hidden=true;resultVisibility()}
async function api(path,body){const response=await fetch('/api/'+path,{method:body===undefined?'GET':'POST',headers:body===undefined?{}:{'content-type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});let value;try{value=await response.json()}catch{value={}};if(!response.ok){const error=Error(value.message || t.error);error.code=value.error;throw error}return value}
function setState(state){if(['listening','speaking','connected','listening_intently'].includes(state)){clearTimeout(voiceTimer);voiceTimer=undefined}document.body.dataset.state=state;$('state').textContent=state==='thinking' ? t.thinking:state==='connecting' ? t.connecting:t.talk}
function showMode(){document.body.dataset.mode=mode;$('voiceLabel').hidden=mode!=='voice';$('input').hidden=mode==='voice';$('input').placeholder=t.type;$('input').setAttribute('aria-label',t.type);$('switch').setAttribute('aria-label',mode==='voice'?t.type:t.talk);$('switch').removeAttribute('title')}
let answerFrame=0,pendingAnswer='';
function renderAnswer(text){pendingAnswer=text;if(answerFrame)return;answerFrame=requestAnimationFrame(()=>{answerFrame=0;if(closing)return;let answer=$('messages').lastElementChild;if(!answer){answer=document.createElement('p');answer.className='message assistant';$('messages').append(answer)}renderAnswerInto(answer,pendingAnswer,url=>native?.openLink(url));resultVisibility()})}

function clearAnswer(){if(answerFrame)cancelAnimationFrame(answerFrame);answerFrame=0;pendingAnswer='';$('messages').replaceChildren()}

async function stopVoice(){clearTimeout(answerTimer);busy=false;clearTimeout(voiceTimer);voiceTimer=undefined;voiceAbort?.abort();voiceAbort=undefined;const connection=live;live=undefined;if(connection){connection.close()}setState('idle')}
async function setMode(next){if(closing)return;const turn=++transition;const wanted=next==='voice'?'voice':'text';if(wanted==='voice')textAbort?.abort();mode=wanted;showMode();clearError();await stopVoice();if(turn!==transition || closing)return;if(mode==='text'){if(!$('account').hidden)return;$('input').focus();return}
 if(!$('account').hidden)return;
 voiceTurn=undefined;$('caption').textContent='';setState('connecting');const abort=new AbortController();voiceAbort=abort;
 voiceTimer=setTimeout(()=>{if(turn!==transition || closing)return;stopVoice().finally(()=>showError({code:'voice_timeout'}))},18000);
 let signalingFailure;
 try{
  const connection=await openWebConnection(abort,turn,false,error=>{signalingFailure=error});
  if(abort.signal.aborted || mode!=='voice' || turn!==transition){connection.close();return}live=connection;
 }catch(error){if(!abort.signal.aborted && turn===transition){await stopVoice();showError(signalingFailure || error)}}
}
async function openWebConnection(abort,turn,textOnly,onFailure=()=>{}){
 let captions={};$('audio').muted=textOnly;
 const peer=textOnly?new RTCPeerConnection({bundlePolicy:'max-bundle'}):undefined;
 if(peer)peer.addTransceiver('audio',{direction:'recvonly'});
 try{return await connectChatGPTRealtime({endpoint:'/api/realtime/web',session:{voice:preferences.voice || 'vale',language:lang,...conversation},signal:abort.signal,audioElement:$('audio'),peerConnection:peer,mediaStream:textOnly?new MediaStream():undefined,addVideoTransceiver:false,bargeIn:!textOnly,
 fetch:async(input,options)=>{const response=await fetch(input,options);if(!response.ok){let value={};try{value=await response.clone().json()}catch{};const error=Error(t.error);error.code=value.error;onFailure(error);throw error}return response},
 onStateChange:state=>{if(turn===transition && !abort.signal.aborted){if(textOnly)$('audio').muted=true;setState(state);if(['listening','idle'].includes(state)){busy=false;clearTimeout(answerTimer)}}},
 onTranscript:value=>{if(!abort.signal.aborted && turn===transition)receiveTranscript(value.kind==='user_transcript'?'user':'assistant',value.text)},
 onEvent:event=>{if(abort.signal.aborted || turn!==transition)return;const payload=event.payload || event;if(['startup_telemetry','conversation_update'].includes(event.type)){if(typeof payload.conversation_id==='string')conversation.conversationId=payload.conversation_id;if(typeof payload.parent_message_id==='string')conversation.parentMessageId=payload.parent_message_id;}const next=captionDelta(captions,event);if(next!==captions){captions=next;if(next.id)conversation.parentMessageId=next.id;receiveTranscript(next.role,next.text)}if(['goodbye','close_ready'].includes(event.type)){stopVoice();showError({code:'voice_unavailable'})}},
 onError:error=>{if(!abort.signal.aborted && turn===transition){stopVoice().finally(()=>showError(error))}}
 })}catch(error){peer?.close();throw error}
}
let answerTimer;
function receiveTranscript(role,text){
 if(!text)return;
 if(role==='user')$('caption').textContent=text;else{renderAnswer(text);busy=false;clearTimeout(answerTimer)}
 if(voiceTurn?.role===role)history[history.length-1].content=text;else{voiceTurn={role};history.push({role,content:text});history=history.slice(-12)}
 $('clear').hidden=false;
}
async function submit(text){if(busy || !text || closing)return;lastText=text;clearError();busy=true;clearAnswer();setState('thinking');
 const turn=transition;
 try{
  if(!live){const abort=new AbortController();voiceAbort=abort;voiceTimer=setTimeout(()=>abort.abort(),20000);live=await openWebConnection(abort,turn,true);if(abort.signal.aborted || closing || turn!==transition){live?.close();live=undefined;return}}
  clearTimeout(voiceTimer);voiceTimer=undefined;live.setOutputMuted(true);voiceTurn={role:'user'};history.push({role:'user',content:text});history=history.slice(-12);
  live.relayMessage(text);$('input').value='';setState('thinking');busy=true;
  clearTimeout(answerTimer);answerTimer=setTimeout(()=>{busy=false;stopVoice();showError({code:'voice_timeout'})},45000);
 }catch(error){busy=false;await stopVoice();showError(error)}
}
async function ready(){const [session,prefs]=await Promise.all([api('web-account'),api('preferences')]);preferences=prefs;if(session.status!=='authenticated'){$('account').hidden=false;resultVisibility();return false}
 $('account').hidden=true;model='chatgpt-web';await setMode(mode);resultVisibility();return true;
}
$('input').placeholder=t.type;$('signinTitle').textContent=t.signinTitle;$('signinDescription').textContent=t.description;$('signin').textContent=t.signIn;$('clear').setAttribute('aria-label',t.clear);$('retry').textContent=t.retry;$('typeInstead').textContent=t.typeInstead;
$('composer').onsubmit=event=>{event.preventDefault();submit($('input').value.trim())};
$('switch').onclick=()=>setMode(mode==='voice'?'text':'voice');$('voiceLabel').onclick=()=>setMode('text');

$('clear').onclick=async()=>{textAbort?.abort();await stopVoice();history=[];conversation={};lastText='';$('input').value='';$('caption').textContent='';clearAnswer();$('clear').hidden=true;await setMode(mode);resultVisibility()};
$('retry').onclick=async()=>{try{if(!model)await ready();if(!model)return;if(mode==='voice')await setMode('voice');else if(lastText)await submit(lastText)}catch(error){showError(error)}};
$('typeInstead').onclick=()=>setMode('text');
window.quickintoshMode=setMode;
window.quickintoshToggle=()=>window.quickintoshClose();
window.quickintoshClose=async()=>{if(closing)return;closing=true;const turn=++transition;native?.hide();textAbort?.abort();clearInterval(poll);await stopVoice();if(turn!==transition || !closing)return;if(turn===transition && closing){history=[];conversation={};lastText='';clearAnswer();$('input').value='';$('caption').textContent='';$('clear').hidden=true;clearError();native?.close()}};
window.quickintoshReopen=async next=>{closing=false;transition++;history=[];conversation={};lastText='';clearAnswer();$('caption').textContent='';$('clear').hidden=true;if(model){try{preferences=await api('preferences');await setMode(next)}catch(error){showError(error)}}else{mode=next;showMode();ready().catch(showError)}};

$('signin').onclick=async()=>{await bridgeReady;native.openWebLogin();$('signin').disabled=true;clearInterval(poll);poll=setInterval(async()=>{try{if(await ready()){clearInterval(poll);$('signin').disabled=false}}catch(error){showError(error)}},2500);setTimeout(()=>{clearInterval(poll);$('signin').disabled=false},300000)};
showMode();setState(mode==='voice'?'connecting':'idle');ready().catch(showError);
