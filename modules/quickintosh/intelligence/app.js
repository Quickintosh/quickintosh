import {connectChatGPTRealtimeAppServer} from '/sdk/realtime-app-server-browser.ts';
const $=id=>document.getElementById(id),lang=new URLSearchParams(location.search).get('lang') || 'en';
const strings={
 en:{type:'Type to Inteligence',talk:'Talk to Inteligence',connecting:'Connecting…',thinking:'Thinking…',error:'Inteligence could not connect. Please try again.',limit:'Your ChatGPT usage limit has been reached. Try again after your limit resets.',rate:'ChatGPT is busy. Please wait a moment and try again.',auth:'Sign in to ChatGPT again in Settings.',model:'This model is not available for your account. Choose another in Settings.',noModels:'No conversation model is available for your account.',timeout:'Voice did not connect. You can type your request or try again.',microphone:'The microphone is unavailable. Check your input device and microphone permission.',errorTitle:'Unable to complete your request',limitTitle:'ChatGPT limit reached',retry:'Try Again',typeInstead:'Type Instead',signinTitle:'Sign in to ChatGPT',description:'Connect your account in Settings or continue in your browser.',signIn:'Sign In…',clear:'New request',enterCode:'Enter this code in your browser'},
 pt:{type:'Digite para Inteligence',talk:'Fale com Inteligence',connecting:'Conectando…',thinking:'Pensando…',error:'Inteligence não conseguiu conectar. Tente novamente.',limit:'Você atingiu o limite de uso do ChatGPT. Tente novamente quando seu limite for renovado.',rate:'O ChatGPT está ocupado. Aguarde um momento e tente novamente.',auth:'Entre novamente no ChatGPT nas Settings.',model:'Este modelo não está disponível para sua conta. Escolha outro nas Settings.',noModels:'Nenhum modelo de conversa está disponível para sua conta.',timeout:'A voz não conectou. Você pode digitar seu pedido ou tentar novamente.',microphone:'O microfone está indisponível. Verifique o dispositivo de entrada e a permissão do microfone.',errorTitle:'Não foi possível concluir o pedido',limitTitle:'Limite do ChatGPT atingido',retry:'Tentar novamente',typeInstead:'Digitar',signinTitle:'Entrar no ChatGPT',description:'Conecte sua conta nas Settings ou continue pelo navegador.',signIn:'Iniciar sessão…',clear:'Novo pedido',enterCode:'Digite este código no navegador'},
 es:{type:'Escribe a Inteligence',talk:'Habla con Inteligence',connecting:'Conectando…',thinking:'Pensando…',error:'Inteligence no pudo conectar. Inténtalo de nuevo.',limit:'Has alcanzado el límite de ChatGPT. Inténtalo cuando se restablezca tu límite.',rate:'ChatGPT está ocupado. Espera un momento e inténtalo de nuevo.',auth:'Inicia sesión otra vez en ChatGPT en Settings.',model:'Este modelo no está disponible para tu cuenta. Elige otro en Settings.',noModels:'No hay modelos de conversación disponibles para tu cuenta.',timeout:'La voz no se conectó. Puedes escribir tu solicitud o intentarlo de nuevo.',microphone:'El micrófono no está disponible. Revisa el dispositivo de entrada y el permiso del micrófono.',errorTitle:'No se pudo completar tu solicitud',limitTitle:'Límite de ChatGPT alcanzado',retry:'Reintentar',typeInstead:'Escribir',signinTitle:'Conectar con ChatGPT',description:'Conecta tu cuenta en Settings o continúa en el navegador.',signIn:'Iniciar sesión…',clear:'Nueva solicitud',enterCode:'Introduce este código en el navegador'}
};
const t=strings[lang] || strings.en;
let native,live,voiceAbort,textAbort,mode=new URLSearchParams(location.search).get('mode')==='voice' ? 'voice':'text',history=[],voiceTurn,preferences={},model='',busy=false,poll,closing=false,lastText='',transition=0,resizePending=false,lastHeight=0,voiceTimer;
const resize=()=>{if(resizePending)return;resizePending=true;requestAnimationFrame(()=>{resizePending=false;const height=$('surface').offsetHeight+12;if(native && height!==lastHeight){lastHeight=height;native.resize(height)}})};
new ResizeObserver(resize).observe($('surface'));
const bridgeReady=new Promise(resolve=>new QWebChannel(qt.webChannelTransport,channel=>{native=channel.objects.native;resize();resolve()}));
function resultVisibility(){$('result').hidden=$('account').hidden && $('error').hidden && !$('messages').children.length;resize()}
function errorCode(error){return error?.code || (['NotAllowedError','NotFoundError','NotReadableError'].includes(error?.name)?'microphone_unavailable':'service_unavailable')}
function showError(error){const code=errorCode(error);if(code==='authentication_required'){model='';$('account').hidden=false;$('signinDescription').textContent=t.auth;$('signin').disabled=false;$('error').hidden=true;setState('idle');resultVisibility();return}$('errorTitle').textContent=code==='usage_limit_reached' ? t.limitTitle:t.errorTitle;$('errorMessage').textContent=({usage_limit_reached:t.limit,rate_limit:t.rate,authentication_required:t.auth,model_unavailable:t.model,no_models:t.noModels,voice_timeout:t.timeout,microphone_unavailable:t.microphone})[code] || t.error;$('retry').hidden=code==='usage_limit_reached';$('typeInstead').hidden=mode==='text';$('error').hidden=false;setState('idle');resultVisibility()}
function clearError(){$('error').hidden=true;resultVisibility()}
async function api(path,body){const response=await fetch('/api/'+path,{method:body===undefined?'GET':'POST',headers:body===undefined?{}:{'content-type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});let value;try{value=await response.json()}catch{value={}};if(!response.ok){const error=Error(value.message || t.error);error.code=value.error;throw error}return value}
function setState(state){if(['listening','speaking','connected','listening_intently'].includes(state)){clearTimeout(voiceTimer);voiceTimer=undefined}document.body.dataset.state=state;$('state').textContent=state==='thinking' ? t.thinking:state==='connecting' ? t.connecting:t.talk}
function showMode(){document.body.dataset.mode=mode;$('voiceLabel').hidden=mode!=='voice';$('input').hidden=mode==='voice';$('input').placeholder=t.type;$('input').setAttribute('aria-label',t.type);$('switch').setAttribute('aria-label',mode==='voice'?t.type:t.talk);$('switch').removeAttribute('title')}
function renderAnswer(text){let answer=$('messages').lastElementChild;if(!answer){answer=document.createElement('p');answer.className='message assistant';$('messages').append(answer)}answer.textContent=text;resultVisibility()}
async function stopVoice(){clearTimeout(voiceTimer);voiceTimer=undefined;voiceAbort?.abort();voiceAbort=undefined;const connection=live;live=undefined;if(connection){connection.close();await connection.closeServer().catch(()=>{})}setState('idle')}
async function setMode(next){if(closing)return;const turn=++transition;const wanted=next==='voice'?'voice':'text';if(wanted==='voice')textAbort?.abort();mode=wanted;showMode();clearError();await stopVoice();if(turn!==transition || closing)return;if(mode==='text'){if(!$('account').hidden)return;$('input').focus();return}
 if(!$('account').hidden)return;if(!model){showError({code:'no_models'});return}
 voiceTurn=undefined;$('caption').textContent='';setState('connecting');const abort=new AbortController();voiceAbort=abort;
 voiceTimer=setTimeout(()=>{if(turn!==transition || closing)return;stopVoice().finally(()=>showError({code:'voice_timeout'}))},18000);
 let signalingFailure;
 try{
  await api('context',{messages:history.slice(-12).map(m=>({role:m.role,content:m.content.slice(-16000)}))});if(abort.signal.aborted)return;
  const connection=await connectChatGPTRealtimeAppServer({endpoint:'/api/realtime/app-server',session:{model,voice:preferences.voice || 'vale'},signal:abort.signal,audioElement:$('audio'),fetch:async(input,options)=>{const response=await fetch(input,options);if(!response.ok){try{const value=await response.clone().json();signalingFailure={code:value.error}}catch{}}return response},onStateChange:state=>{if(turn===transition && !abort.signal.aborted)setState(state)},onTranscript:transcript=>{
   if(abort.signal.aborted)return;const role=transcript.kind==='user_transcript'?'user':'assistant';
   if(role==='user')$('caption').textContent=transcript.text;else renderAnswer(transcript.text);
   if(voiceTurn?.role===role)history[history.length-1].content=transcript.text;else{voiceTurn={role};history.push({role,content:transcript.text});history=history.slice(-12)}
   $('clear').hidden=false;
  },onBridgeEvent:event=>{if(event.type==='session.closed' && !abort.signal.aborted){stopVoice();showError({code:'voice_unavailable'})}},onError:error=>{if(!abort.signal.aborted && turn===transition){stopVoice().finally(()=>showError(signalingFailure || error))}}});
  if(abort.signal.aborted || mode!=='voice' || turn!==transition){connection.close();await connection.closeServer();return}live=connection;
 }catch(error){if(!abort.signal.aborted && turn===transition){await stopVoice();showError(signalingFailure || error)}}
}
async function submit(text){if(busy || !text || closing)return;lastText=text;clearError();busy=true;const abort=new AbortController();textAbort=abort;$('messages').replaceChildren();$('clear').hidden=true;setState('thinking');history.push({role:'user',content:text});let answer='';
 try{
  if(!model){const failure=Error(t.noModels);failure.code='no_models';throw failure}
  const response=await fetch('/api/responses',{signal:abort.signal,method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({model,input:history.slice(-12),stream:true,store:false,instructions:'You are Inteligence, a concise desktop assistant. Answer in the user’s language. Do not claim to have performed an action or accessed files.'})});
  if(!response.ok){let value;try{value=await response.json()}catch{}const failure=Error(value?.message || t.error);failure.code=value?.error;throw failure}
  const reader=response.body.getReader(),decoder=new TextDecoder();let buffer='';
  while(true){const part=await reader.read();if(part.done)break;buffer+=decoder.decode(part.value,{stream:true});if(buffer.length>262144)throw Error(t.error);let end;
   while((end=buffer.indexOf('\n'))>=0){const line=buffer.slice(0,end).trim();buffer=buffer.slice(end+1);if(!line.startsWith('data:'))continue;const json=line.slice(5).trim();if(!json || json==='[DONE]')continue;let event;try{event=JSON.parse(json)}catch{continue}
    if(event.type==='response.output_text.delta'){answer+=event.delta || '';renderAnswer(answer)}
    if(event.type==='error' || event.type==='response.failed'){const failure=Error(t.error);failure.code=event.code || event.response?.error?.type || event.response?.error?.code;throw failure}
   }
  }
  if(!answer)throw Error(t.error);history.push({role:'assistant',content:answer});history=history.slice(-12);$('input').value='';$('clear').hidden=false;
 }catch(error){if(history.at(-1)?.role==='user' && history.at(-1)?.content===text)history.pop();if(error.name!=='AbortError'){if(!answer)$('messages').replaceChildren();showError(error)}}finally{busy=false;setState('idle');if(mode==='text' && !closing)$('input').focus();resultVisibility()}
}
async function ready(){const session=await api('status');if(session.status!=='authenticated'){$('account').hidden=false;resultVisibility();return false}
 $('account').hidden=true;const data=await api('models');preferences=await api('preferences');model=data.models.includes(preferences.model)?preferences.model:(data.models[0] || '');
 if(!model){showError({code:'no_models'});return true}if(preferences.model!==model)await api('preferences',{model});await setMode(mode);resultVisibility();return true;
}
$('input').placeholder=t.type;$('signinTitle').textContent=t.signinTitle;$('signinDescription').textContent=t.description;$('signin').textContent=t.signIn;$('clear').setAttribute('aria-label',t.clear);$('retry').textContent=t.retry;$('typeInstead').textContent=t.typeInstead;
$('composer').onsubmit=event=>{event.preventDefault();submit($('input').value.trim())};
$('switch').onclick=()=>setMode(mode==='voice'?'text':'voice');$('voiceLabel').onclick=()=>setMode('text');

$('clear').onclick=async()=>{textAbort?.abort();await stopVoice();history=[];lastText='';$('input').value='';$('caption').textContent='';$('messages').replaceChildren();$('clear').hidden=true;await setMode(mode);resultVisibility()};
$('retry').onclick=async()=>{try{if(!model)await ready();if(!model)return;if(mode==='voice')await setMode('voice');else if(lastText)await submit(lastText)}catch(error){showError(error)}};
$('typeInstead').onclick=()=>setMode('text');
window.quickintoshMode=setMode;
window.quickintoshToggle=next=>{if(next===mode)window.quickintoshClose();else setMode(next)};
window.quickintoshClose=async()=>{if(closing)return;closing=true;const turn=++transition;native?.hide();textAbort?.abort();clearInterval(poll);await stopVoice();if(turn!==transition || !closing)return;await api('context',{messages:[]}).catch(()=>{});if(turn===transition && closing){history=[];lastText='';$('messages').replaceChildren();$('input').value='';$('caption').textContent='';$('clear').hidden=true;clearError();native?.close()}};
window.quickintoshReopen=async next=>{closing=false;transition++;history=[];lastText='';$('messages').replaceChildren();$('caption').textContent='';$('clear').hidden=true;if(model){try{preferences=await api('preferences');model=preferences.model || model;await setMode(next)}catch(error){showError(error)}}else{mode=next;showMode();ready().catch(showError)}};
document.onkeydown=event=>{if(event.key==='Escape')window.quickintoshClose()};
$('signin').onclick=async()=>{try{const data=await api('login',{});$('code').textContent=data.userCode;$('signinDescription').textContent=t.enterCode;$('signin').disabled=true;await bridgeReady;native.openLogin(data.verificationUrl);clearInterval(poll);poll=setInterval(async()=>{try{if(await ready()){clearInterval(poll);$('code').textContent=''}}catch(error){showError(error)}},Math.max(2,data.interval || 5)*1000)}catch(error){$('signin').disabled=false;showError(error)}};
showMode();setState(mode==='voice'?'connecting':'idle');ready().catch(showError);
