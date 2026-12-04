import {connectChatGPTRealtimeAppServer} from '/sdk/realtime-app-server-browser.ts';
const $=id=>document.getElementById(id),lang=new URLSearchParams(location.search).get('lang') || 'en';
const translations={pt:{signIn:'Iniciar sessão com ChatGPT',intro:'Use sua conta do ChatGPT neste computador.',type:'Digitar para Intelligence',speak:'Falar com Intelligence',placeholder:'Pergunte alguma coisa…',send:'Enviar',clear:'Nova conversa',connecting:'Conectando…',listening:'Estou ouvindo…',thinking:'Pensando…',speaking:'Falando…',closed:'Microfone desligado',error:'Não foi possível conectar. Tente novamente ou use texto.',signinTitle:'Conectar ao ChatGPT',description:'Conecte sua conta nas Settings ou inicie sessão aqui. O acesso por voz é experimental.'},es:{signIn:'Iniciar sesión con ChatGPT',intro:'Usa tu cuenta de ChatGPT en este equipo.',type:'Escribir a Intelligence',speak:'Hablar con Intelligence',placeholder:'Pregunta lo que quieras…',send:'Enviar',clear:'Nueva conversación',connecting:'Conectando…',listening:'Te escucho…',thinking:'Pensando…',speaking:'Hablando…',closed:'Micrófono apagado',error:'No se pudo conectar. Inténtalo de nuevo o usa texto.',signinTitle:'Conectar con ChatGPT',description:'Conecta tu cuenta en Settings o inicia sesión aquí. La voz es experimental.'},en:{signIn:'Sign in with ChatGPT',intro:'Use your ChatGPT account on this computer.',type:'Type to Intelligence',speak:'Speak to Intelligence',placeholder:'Ask anything…',send:'Send',clear:'New conversation',connecting:'Connecting…',listening:'Listening…',thinking:'Thinking…',speaking:'Speaking…',closed:'Microphone off',error:'Unable to connect. Try again or use text.',signinTitle:'Connect to ChatGPT',description:'Connect your account in Settings or sign in here. Voice access is experimental.'}};
const t=translations[lang] || translations.en;
$('signin').textContent=t.signIn;$('signinTitle').textContent=t.signinTitle;$('signinDescription').textContent=t.description;$('input').placeholder=t.placeholder;$('send').textContent=t.send;$('clear').textContent=t.clear;$('switch').textContent=t.speak;
let native,live,connectionPending,voiceAbort,textAbort,preferences={},voiceTurn,mode='text',wantedMode=new URLSearchParams(location.search).get('mode') || 'voice',history=[],busy=false,loginPoll,closing=false;
let resizePending=false,lastHeight=0;const resize=()=>{if(resizePending)return;resizePending=true;requestAnimationFrame(()=>{resizePending=false;const height=$('surface').offsetHeight+6;if(native && height!==lastHeight){lastHeight=height;native.resize(height)}})};
new ResizeObserver(resize).observe($('surface'));new QWebChannel(qt.webChannelTransport,channel=>{native=channel.objects.native;resize()});
const api=async(path,body)=>{const r=await fetch('/api/'+path,{method:body===undefined ? 'GET':'POST',headers:body===undefined ? {}:{'content-type':'application/json'},body:body===undefined ? undefined:JSON.stringify(body)});const data=await r.json();if(!r.ok)throw Error(data.message || data.error || t.error);return data};
function error(message){$('error').textContent=message;$('error').hidden=!message;resize()}
function message(role,text){const node=document.createElement('div');node.className='message '+role;node.textContent=text;$('messages').append(node);while($('messages').children.length>24)$('messages').firstElementChild.remove();$('messages').scrollTop=$('messages').scrollHeight;resize();return node}
function state(value){$('state').textContent=t[value] || (value.startsWith('listening') ? t.listening:t.connecting);document.body.dataset.listening=String(['listening','listening_intently','speaking'].includes(value))}
async function stopVoice(){voiceAbort?.abort();voiceAbort=undefined;const current=live;live=undefined;if(current){current.close();await current.closeServer().catch(()=>{})}document.body.dataset.listening='false'}
async function setMode(next){
 if(closing)return;if(next==='voice')textAbort?.abort();mode=next==='voice' ? 'voice':'text';error('');$('voice').hidden=mode!=='voice';$('messages').hidden=mode==='voice';$('composer').hidden=mode==='voice';$('switch').textContent=mode==='voice' ? t.type:t.speak;
 await stopVoice();
 if(mode==='text'){$('input').focus();return}
 voiceTurn=undefined;$('caption').textContent='';state('connecting');const abort=new AbortController();voiceAbort=abort;
 try{
  const model=$('models').value;if(!model)throw Error(t.error);
  await api('context',{messages:history.slice(-12).map(m=>({role:m.role,content:m.content.slice(-16000)}))});if(abort.signal.aborted)return;
  connectionPending=connectChatGPTRealtimeAppServer({session:{model,voice:preferences.voice || 'vale'},signal:abort.signal,audioElement:$('audio'),onBridgeEvent:event=>{if(event.type==='session.closed'){stopVoice();state('closed')}},onStateChange:state,onTranscript:transcript=>{if(abort.signal.aborted)return;$('caption').textContent=transcript.text;
   const role=transcript.kind==='user_transcript' ? 'user':'assistant';
   if(voiceTurn?.role===role){voiceTurn.node.textContent=transcript.text;history[history.length-1].content=transcript.text}
   else{voiceTurn={role,node:message(role,transcript.text)};history.push({role,content:transcript.text});history=history.slice(-12)}
   resize()},onError:()=>{if(!abort.signal.aborted)error(t.error)}});
  const connection=await connectionPending;connectionPending=undefined;
  if(abort.signal.aborted || mode!=='voice'){connection.close();await connection.closeServer();return}live=connection;
 }catch(e){connectionPending=undefined;if(!abort.signal.aborted){state('closed');error(t.error)}}
}
window.quickintoshMode=setMode;
window.quickintoshClose=async()=>{if(closing)return;closing=true;textAbort?.abort();clearInterval(loginPoll);await stopVoice();await api('context',{messages:[]}).catch(()=>{});native?.close()};
$('close').onclick=window.quickintoshClose;$('handle').onpointerdown=e=>{if(e.target.closest('button'))return;native?.drag()};
$('switch').onclick=()=>setMode(mode==='voice' ? 'text':'voice');
$('clear').onclick=async()=>{textAbort?.abort();await stopVoice();history=[];$('messages').replaceChildren();$('caption').textContent='';await setMode(mode)};
$('models').onchange=async()=>{await api('preferences',{model:$('models').value});if(mode==='voice')setMode('voice')};
$('input').onkeydown=e=>{if(e.key==='Enter' && !e.shiftKey){e.preventDefault();$('composer').requestSubmit()}};
document.onkeydown=e=>{if(e.key==='Escape')window.quickintoshClose()};
$('composer').onsubmit=async event=>{
 event.preventDefault();const text=$('input').value.trim();if(!text || busy)return;busy=true;$('send').disabled=true;textAbort=new AbortController();error('');$('input').value='';history.push({role:'user',content:text});message('user',text);const output=message('assistant','…');let answer='';
 try{
  const response=await fetch('/api/responses',{signal:textAbort.signal,method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({model:$('models').value,input:history.slice(-12),stream:true,store:false,instructions:'You are Quickintosh Intelligence. Answer concisely in the user’s language. Do not claim to have accessed files or performed system actions.'})});
  if(!response.ok)throw Error(t.error);
  const reader=response.body.getReader(),decoder=new TextDecoder();let buffer='';
  while(true){const {value,done}=await reader.read();if(done)break;buffer+=decoder.decode(value,{stream:true});let end;while((end=buffer.indexOf('\n'))>=0){const line=buffer.slice(0,end).replace(/\r$/,'');buffer=buffer.slice(end+1);if(!line.startsWith('data:'))continue;const json=line.slice(5).trim();if(!json || json==='[DONE]')continue;let data;try{data=JSON.parse(json)}catch{continue}if(data.type==='response.output_text.delta'){answer+=data.delta || '';output.textContent=answer;resize()}if(data.type==='error' || data.type==='response.failed')throw Error(t.error)}}
  if(!answer)throw Error(t.error);history.push({role:'assistant',content:answer});history=history.slice(-12);
 }catch(e){output.remove();if(history.at(-1)?.content===text)history.pop();if(e.name!=='AbortError')error(t.error)}finally{busy=false;$('send').disabled=false;$('input').focus()}
};
async function ready(){const session=await api('status');if(session.status!=='authenticated'){ $('account').hidden=false;$('conversation').hidden=true;resize();return false}
 $('account').hidden=true;$('conversation').hidden=false;const data=await api('models');$('models').replaceChildren(...data.models.map(name=>{const option=document.createElement('option');option.value=name;option.textContent=name;return option}));preferences=await api('preferences');if(data.models.includes(preferences.model))$('models').value=preferences.model;await setMode(wantedMode);return true}
$('signin').onclick=async()=>{try{const data=await api('login',{});$('code').textContent=data.userCode;$('signin').disabled=true;
 // The system browser handles identity; the embedded view never receives credentials.
 native?.openLogin(data.verificationUrl);
 loginPoll=setInterval(async()=>{try{if(await ready()){clearInterval(loginPoll);$('code').textContent=''}}catch(e){error(t.error)}},Math.max(2,data.interval || 5)*1000)
 }catch(e){error(t.error);$('signin').disabled=false}};
if(wantedMode==='voice'){mode='voice';$('voice').hidden=false;$('composer').hidden=true;$('messages').hidden=true;$('switch').textContent=t.type;state('connecting')}
ready().catch(()=>error(t.error));
