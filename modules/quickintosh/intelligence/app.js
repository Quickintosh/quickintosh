import {voiceOutput} from '/voice-output.mjs';
import {watchVoiceNetwork} from '/voice-network.mjs';
import {relayEchoes} from '/relay-echo.mjs';
import {connectWithRecovery} from '/connection-retry.mjs';
import {microphoneInput} from '/microphone-input.mjs';
import {popupHeightMotion} from '/popup-motion.mjs';
import {utteranceIdentity} from '/utterance-id.mjs';
import {speechQueue} from '/speech-queue.mjs';
import {liveUserMessage} from '/live-input.mjs';
import {observationRequest,observationSummary} from '/observation.mjs';
import {requestRoute} from '/request-route.mjs';
import {userIntent} from '/user-intent.mjs';
import {connectChatGPTRealtime} from '/sdk/realtime-browser.ts';
import {createAudioInput} from '/audio-input.js';
import {captionDelta} from '/web-captions.js';
import {taskUI} from '/task-ui.js';
import {cleanAnswer,renderAnswerInto} from '/answer-renderer.js';
const $=id=>document.getElementById(id),lang=new URLSearchParams(location.search).get('lang') || 'en';
const strings={
 en:{type:'Type to Inteligence',talk:'Talk to Inteligence',connecting:'Connecting…',thinking:'Thinking…',error:'Inteligence could not connect. Please try again.',limit:'Your ChatGPT usage limit has been reached. Try again after your limit resets.',rate:'ChatGPT is busy. Please wait a moment and try again.',auth:'Sign in to ChatGPT again in Settings.',model:'This model is not available for your account. Choose another in Settings.',noModels:'No conversation model is available for your account.',timeout:'Voice did not connect. You can type your request or try again.',microphone:'The microphone is unavailable. Check your input device and microphone permission.',approval:'Approval required',errorTitle:'Unable to complete your request',limitTitle:'ChatGPT limit reached',retry:'Try Again',typeInstead:'Type Instead',signinTitle:'Sign in to ChatGPT',description:'Connect your account in Settings or continue in your browser.',signIn:'Sign In…',clear:'New request',enterCode:'Enter this code in your browser'},
 pt:{type:'Digite para Inteligence',talk:'Fale com Inteligence',connecting:'Conectando…',thinking:'Pensando…',error:'Inteligence não conseguiu conectar. Tente novamente.',limit:'Você atingiu o limite de uso do ChatGPT. Tente novamente quando seu limite for renovado.',rate:'O ChatGPT está ocupado. Aguarde um momento e tente novamente.',auth:'Entre novamente no ChatGPT nas Settings.',model:'Este modelo não está disponível para sua conta. Escolha outro nas Settings.',noModels:'Nenhum modelo de conversa está disponível para sua conta.',timeout:'A voz não conectou. Você pode digitar seu pedido ou tentar novamente.',microphone:'O microfone está indisponível. Verifique o dispositivo de entrada e a permissão do microfone.',approval:'Permissão necessária',errorTitle:'Não foi possível concluir o pedido',limitTitle:'Limite do ChatGPT atingido',retry:'Tentar novamente',typeInstead:'Digitar',signinTitle:'Entrar no ChatGPT',description:'Conecte sua conta nas Settings ou continue pelo navegador.',signIn:'Iniciar sessão…',clear:'Novo pedido',enterCode:'Digite este código no navegador'},
 es:{type:'Escribe a Inteligence',talk:'Habla con Inteligence',connecting:'Conectando…',thinking:'Pensando…',error:'Inteligence no pudo conectar. Inténtalo de nuevo.',limit:'Has alcanzado el límite de ChatGPT. Inténtalo cuando se restablezca tu límite.',rate:'ChatGPT está ocupado. Espera un momento e inténtalo de nuevo.',auth:'Inicia sesión otra vez en ChatGPT en Settings.',model:'Este modelo no está disponible para tu cuenta. Elige otro en Settings.',noModels:'No hay modelos de conversación disponibles para tu cuenta.',timeout:'La voz no se conectó. Puedes escribir tu solicitud o intentarlo de nuevo.',microphone:'El micrófono no está disponible. Revisa el dispositivo de entrada y el permiso del micrófono.',approval:'Permiso requerido',errorTitle:'No se pudo completar tu solicitud',limitTitle:'Límite de ChatGPT alcanzado',retry:'Reintentar',typeInstead:'Escribir',signinTitle:'Conectar con ChatGPT',description:'Conecta tu cuenta en Settings o continúa en el navegador.',signIn:'Iniciar sesión…',clear:'Nueva solicitud',enterCode:'Introduce este código en el navegador'}
};
const t=strings[lang] || strings.en;
let startup,native,live,voiceAbort,textAbort,mode=new URLSearchParams(location.search).get('mode')==='voice' ? 'voice':'text',history=[],voiceTurn,preferences={},features={replySpeech:true,microphone:true,history:true},activeChat=null,conversation={},liveTask=null,model='',busy=false,poll,closing=false,lastText='',voiceState='idle',transition=0,resizePending=false,lastHeight=0,voiceTimer;
const popupMotion=popupHeightMotion({apply:height=>{if(native && height!==lastHeight){lastHeight=height;if(!$('result').hidden)$('result').style.height=Math.max(0,height-59)+'px';native.resize(height)}},reduced:()=>matchMedia('(prefers-reduced-motion: reduce)').matches});
const resize=()=>{if(resizePending)return;resizePending=true;requestAnimationFrame(()=>{resizePending=false;const pane=$('result-scroll');const height=$('result').hidden?52:59+Math.min(452,pane.scrollHeight+32);if(native)popupMotion.set(height)})};
new ResizeObserver(resize).observe($('result-scroll'));
new MutationObserver(resize).observe($('result-scroll'),{subtree:true,childList:true,characterData:true});
let scrollIdle;const scrollPane=$('result-scroll');scrollPane.addEventListener('scroll',()=>{scrollPane.classList.add('scrolling');clearTimeout(scrollIdle);scrollIdle=setTimeout(()=>scrollPane.classList.remove('scrolling'),700)},{passive:true});
const bridgeReady=new Promise(resolve=>new QWebChannel(qt.webChannelTransport,channel=>{native=channel.objects.native;resize();resolve()}));
function resultVisibility(){$('result').hidden=$('account').hidden && $('error').hidden && $('text-section').hidden && $('speech-section').hidden && $('task')?.hidden!==false;resize()}
function errorCode(error){return error?.code || (['NotAllowedError','NotFoundError','NotReadableError'].includes(error?.name)?'microphone_unavailable':'service_unavailable')}
function showError(error){if(closing || error?.name==='AbortError')return;const code=errorCode(error);if(code==='authentication_required' || code==='web_authentication_required'){model='';$('account').hidden=false;$('signinDescription').textContent=t.auth;$('signin').disabled=false;$('error').hidden=true;setState('idle');resultVisibility();return}$('errorTitle').textContent=code==='usage_limit_reached' ? t.limitTitle:t.errorTitle;$('errorMessage').textContent=({usage_limit_reached:t.limit,rate_limit:t.rate,authentication_required:t.auth,model_unavailable:t.model,no_models:t.noModels,voice_timeout:t.timeout,microphone_unavailable:t.microphone})[code] || t.error;$('retry').hidden=code==='usage_limit_reached';$('typeInstead').hidden=mode==='text';$('error').hidden=false;setState('idle');resultVisibility()}
function clearError(){$('error').hidden=true;resultVisibility()}
async function api(path,body){const response=await fetch('/api/'+path,{method:body===undefined?'GET':'POST',headers:body===undefined?{}:{'content-type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});let value;try{value=await response.json()}catch{value={}};if(!response.ok){const error=Error(value.message || t.error);error.code=value.error;throw error}return value}
function setState(state){if(['listening','speaking','connected','listening_intently'].includes(state)){clearTimeout(voiceTimer);voiceTimer=undefined}document.body.dataset.state=state;if(!$('input').value)$('input').placeholder=state==='connecting'?t.connecting:state==='approval'?t.approval:state==='thinking'?t.thinking:mode==='voice'?t.talk:t.type;$('state').textContent=state==='thinking' ? t.thinking:state==='connecting' ? t.connecting:t.talk}
function showMode(){document.body.dataset.mode=mode;$('voiceLabel').hidden=mode!=='voice';$('input').hidden=false;$('input').placeholder=mode==='voice'?t.talk:t.type;$('input').setAttribute('aria-label',t.type);$('switch').setAttribute('aria-label',mode==='voice'?t.type:t.talk);$('switch').removeAttribute('title');updateTaskButton()}
let answerFrame=0,pendingAnswer='';
function displayResponses(){const choice=features.responseDisplay || 'both';$('speech-section').hidden=choice==='text' || !$('speech-caption').textContent;$('text-section').hidden=choice==='captions' || !$('messages').children.length;resultVisibility()}
function renderSpoken(text){$('speech-caption').textContent=cleanAnswer(text);displayResponses()}
function renderAnswer(text){pendingAnswer=text;if(answerFrame)return;answerFrame=requestAnimationFrame(()=>{answerFrame=0;if(closing)return;let answer=$('messages').lastElementChild;if(!answer){answer=document.createElement('p');answer.className='message assistant';$('messages').append(answer)}renderAnswerInto(answer,pendingAnswer,url=>native?.openLink(url));displayResponses()})}

function clearAnswer(){if(answerFrame)cancelAnimationFrame(answerFrame);answerFrame=0;pendingAnswer='';$('messages').replaceChildren();$('speech-caption').textContent='';displayResponses()}

async function stopVoice(){liveTask=null;clearTimeout(answerTimer);busy=false;clearTimeout(voiceTimer);voiceTimer=undefined;voiceAbort?.abort();voiceAbort=undefined;const connection=live;live=undefined;if(connection){connection.close()}setState('idle')}
async function ensureLive(textOnly=false){
 if(live)return live;if(liveTask)return liveTask;
 const turn=transition,abort=new AbortController();voiceAbort=abort;setState('connecting');
 voiceTimer=setTimeout(()=>abort.abort(),20000);
 const task=connectWithRecovery(()=>openWebConnection(abort,turn,textOnly),{signal:abort.signal,retryable:error=>!['microphone_unavailable','web_authentication_required','authentication_required','usage_limit_reached','rate_limit'].includes(errorCode(error))}).then(connection=>{
  if(abort.signal.aborted || closing || turn!==transition){connection.close();throw new DOMException('Aborted','AbortError')}
  live=connection;clearTimeout(voiceTimer);voiceTimer=undefined;return connection;
 }).catch(error=>{if(liveTask===task)liveTask=null;throw error});
 liveTask=task;return task;
}
async function setMode(next){
 if(closing)return;if(live){const requested=next==='voice' && features.microphone!==false;try{await live.setMicrophone(requested);mode=requested?'voice':'text';showMode();clearError();$('input').focus()}catch(error){mode='text';showMode();showError(error)}return}const turn=++transition;mode=next==='voice'?'voice':'text';showMode();clearError();await stopVoice();
 if(turn!==transition || closing)return;$('input').focus();if(!$('account').hidden)return;
 voiceTurn=undefined;$('caption').textContent='';
 try{await ensureLive(mode!=='voice' || features.microphone===false)}catch(error){
  if(turn!==transition || closing)return;
  if(errorCode(error)==='microphone_unavailable'){mode='text';showMode();await stopVoice();try{await ensureLive(true)}catch(fallback){if(turn===transition && !closing)showError(fallback);return}}
  if(turn===transition && !closing)showError(error)
 }
}
async function openWebConnection(abort,turn,textOnly,onFailure=()=>{}){
 const connectionStarted=performance.now();const connectedAt=Date.now();let captions={},signalingFailure,established=false;$('audio').muted=features.replySpeech===false;
 const input=await microphoneInput({enabled:false,signal:abort.signal});
 const microphoneReady=input.setEnabled(!textOnly).catch(error=>{if(!abort.signal.aborted && turn===transition){mode='text';showMode();showError(error)}});
 const peer=new RTCPeerConnection({bundlePolicy:'max-bundle'});
 let stopNetwork=()=>{};
 try{const connection=await connectChatGPTRealtime({endpoint:'/api/realtime/web',session:{voice:preferences.voice || 'vale',language:lang,...conversation},signal:abort.signal,audioElement:$('audio'),peerConnection:peer,mediaStream:input.stream,addVideoTransceiver:false,bargeIn:true,
 fetch:async(input,options)=>{const response=await fetch(input,options);if(!response.ok){let value={};try{value=await response.clone().json()}catch{};const error=Error(t.error);error.code=value.error;signalingFailure=error;onFailure(error);throw error}return response},
 onStateChange:state=>{if(turn===transition && !abort.signal.aborted){voiceState=state;if(taskSpeech.state(state)){agentSpeaking=false;speechRelay='';if(tasks.active && !taskConversation)live?.setOutputMuted(true)}setState(tasks.active?(tasks.approval?'approval':'thinking'):state);if(['listening','idle'].includes(state) && !tasks.active){busy=false;clearTimeout(answerTimer)}}},
 onTranscript:value=>{if(!abort.signal.aborted && turn===transition)receiveTranscript(value.kind==='user_transcript'?'user':'assistant',value.text,undefined,value.kind==='user_transcript',value.kind==='assistant_caption')},
 onEvent:event=>{if(abort.signal.aborted || turn!==transition)return;const payload=event.payload || event;if(['startup_telemetry','conversation_update'].includes(event.type)){if(typeof payload.conversation_id==='string')conversation.conversationId=payload.conversation_id;if(typeof payload.parent_message_id==='string')conversation.parentMessageId=payload.parent_message_id;}const next=captionDelta(captions,event);if(next!==captions){captions=next;if(next.id)conversation.parentMessageId=next.id;receiveTranscript(next.role,next.text,next.id,liveUserMessage(event,connectedAt,next))}if(['goodbye','close_ready'].includes(event.type)){stopVoice();showError({code:'voice_unavailable'})}},
 onError:error=>{if(established && !abort.signal.aborted && turn===transition){stopVoice().finally(()=>{if(turn===transition && !closing)showError(signalingFailure || error)})}}
 });established=true;stopNetwork=watchVoiceNetwork(peer,{signal:abort.signal,report:value=>api('voice-diagnostics',{...value,connectedMs:Math.round(performance.now()-connectionStarted-value.elapsedMs)})});void microphoneReady;const originalClose=connection.close;connection.close=()=>{stopNetwork();originalClose();input.close()};connection.setMicrophone=enabled=>input.setEnabled(enabled);return connection;}catch(error){stopNetwork();peer.close();input.close();throw signalingFailure || error}
}
let voiceGain;
let taskConversation=false,taskReplySuppressed=false,lastSpokenTaskText='',taskSpeech= speechQueue({send:sendSpeech,onTimeout:()=>{agentSpeaking=false;live?.stopSpeaking()}});
let answerTimer,voiceIntentTimer,voiceIntentId='',voiceIntentSerial=0,saveTimer,agentSpeechTimer,agentSpeaking=false,agentVoiceText='',agentVoiceId='',speechRelay='',lastSubmitted=null;
const relayedInputs=relayEchoes();
function relayInput(text){relayedInputs.add(text);live.relayMessage(text,{quickintosh_origin:'quickintosh'})}
let voiceInputIdentity;
const savedTurns=new Map();let historyPending=Promise.resolve();
function persistTurn(role,text,id){if(!features.history || !activeChat?.id || !text)return;const key=activeChat.id+':'+role+':'+id;savedTurns.set(key,{id:activeChat.id,role,text:cleanAnswer(text),turnId:id});clearTimeout(saveTimer);saveTimer=setTimeout(flushHistory,500)}
function flushHistory(){clearTimeout(saveTimer);const batch=[...savedTurns.values()];savedTurns.clear();const chat=activeChat?.id,conversationId=conversation.conversationId;
 historyPending=historyPending.catch(()=>{}).then(async()=>{for(const item of batch)await api('history/append',item);if(chat && features.history && conversationId)await api('history/update',{id:chat,conversation_id:conversationId,parent_message_id:conversation.parentMessageId || ''})});return historyPending.catch(()=>{})}
function speak(text,approval=false){return taskSpeech.enqueue(text,approval)}
async function sendSpeech(text,approval=false){await startup;if(closing || !model || (approval?features.speakApprovals===false:features.replySpeech===false))return false;try{agentSpeaking=true;speechRelay=typeof text==='object'?text.message:'Read this message aloud in the user’s language, without adding anything or taking actions: '+text;await ensureLive(mode!=='voice');live.setInputMuted(false);live.setOutputMuted(false);relayInput(speechRelay)}catch(error){showError(error)}}
async function handleIntent(text){const intent=userIntent(text);if(!intent)return false;
 if(intent.kind==='approval'){if(!tasks.approval)return false;await tasks.decide(intent.allow);return true}
 if(intent.kind==='stop'){if(!tasks.active)return false;await tasks.stop();busy=false;await speak(lang==='pt'?'Tarefa interrompida.':lang==='es'?'Tarea detenida.':'Task stopped.');return true}
 if(intent.kind==='mode'){const patch={accessMode:intent.mode,agentEnabled:true};if(intent.mode==='full')Object.assign(patch,{screen:true,control:true,backgroundDesktop:true});features=await api('features',patch);await speak(lang==='pt'?({full:'Controle total ativado.',auto:'Aprovação automática ativada dentro da pasta do projeto.',ask:'Aprovação manual ativada.'})[intent.mode]:lang==='es'?({full:'Control total activado.',auto:'Aprobación automática activada dentro de la carpeta del proyecto.',ask:'Aprobación manual activada.'})[intent.mode]:({full:'Full control enabled.',auto:'Automatic approval enabled within your project folder.',ask:'Manual approval enabled.'})[intent.mode]);return true}
 if(intent.kind==='model'){const catalog=await api('web-catalog');const model=catalog.models.find(model=>[model.id,model.name].some(value=>value.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()===intent.name));if(!model)throw Error(lang==='pt'?'Escolha um dos modelos disponíveis nas Settings.':lang==='es'?'Elige un modelo disponible en Settings.':'Choose an available model in Settings.');features=await api('features',{agentModel:model.id,agentEffort:model.defaultEffort});await speak(lang==='pt'?'Modelo atualizado para a próxima tarefa.':lang==='es'?'Modelo actualizado para la próxima tarea.':'Model updated for the next task.');return true}
 if(intent.kind==='voice'){preferences=await api('preferences',{voice:intent.voice});await setMode(mode);await speak(lang==='pt'?'Voz atualizada.':lang==='es'?'Voz actualizada.':'Voice updated.');return true}
 if(intent.kind==='features'){features=await api('features',intent.patch);if('microphone' in intent.patch || 'systemAudio' in intent.patch)await setMode(features.microphone?'voice':'text');await speak(lang==='pt'?'Configuração atualizada.':lang==='es'?'Configuración actualizada.':'Setting updated.');return true}
 return false;
}
function replyWhileWorking(text){taskConversation=true;const current=tasks.snapshot;return taskSpeech.enqueue({message:'Respond briefly and naturally to the user in their language. A separate local executor is working on the task; you are its conversational voice. Current status: '+JSON.stringify({phase:current?.phase || current?.state,latestConfirmedUpdate:current?.updates?.at(-1)?.text || ''})+'. Do not claim an action completed without a confirmed result. Do not request internal tokens. You may explain the actual current status and answer ordinary conversation now. User message: '+JSON.stringify(text)})}
function updateTaskButton(){const active=!!tasks.active;$('switch').classList.toggle('is-stop',active);$('switch').setAttribute('aria-label',active?(lang==='pt'?'Parar tarefa':lang==='es'?'Detener tarea':'Stop task'):(mode==='voice'?t.type:t.talk));document.body.dataset.working=String(active)}
const tasks=taskUI({api,openVerification:()=>native?.openVerification(),isCurrent:job=>job?.chatId===activeChat?.id,openLink:url=>native?.openLink(url),root:$('result-scroll'),render:renderAnswer,onApproval:approval=>{const detail=approval.command?approval.command:approval.reason || (lang==='pt'?'Esta ação precisa da sua permissão.':'This action needs your permission.');speak((lang==='pt'?'Permissão necessária. ':lang==='es'?'Permiso requerido. ':'Approval required. ')+detail+(lang==='pt'?'. Posso continuar?':lang==='es'?'. ¿Puedo continuar?':'. May I continue?'),true)},onState:state=>{setState(state);updateTaskButton();if(state==='idle'){busy=false;taskReplySuppressed=false;live?.setInputMuted(false);live?.setOutputMuted(features.replySpeech===false)}resultVisibility()},onError:error=>{taskSpeech.cancel();live?.stopSpeaking();busy=false;void speak(error.message || t.error).catch(()=>{});showError(error);$('errorMessage').textContent=error.message || t.error},onProgress:update=>{taskConversation=false;if(!update.text || update.text===lastSpokenTaskText)return;lastSpokenTaskText=update.text;speak(update.text).catch(showError)},onComplete:async job=>{
 busy=false;activeChat.threadId=job.threadId;renderAnswer(job.text);setState('idle');
 if(features.replySpeech && !closing && model && job.text!==lastSpokenTaskText){lastSpokenTaskText=job.text;await speak(job.text.slice(0,24000))}
},labels:lang==='pt'?{allow:'Permitir uma vez',deny:'Recusar',stop:'Parar',approval:'Permissão necessária',reason:'Permitir esta ação na tarefa atual?',open:'Abrir conexão…',complete:'Preencha os campos obrigatórios antes de continuar.',unsupported:'O conector solicitou um formulário incompatível. Recuse e configure-o nas Settings.',working:'Executando seu pedido…',verify:'Verificar ChatGPT…',phases:{verification:'Verifique o ChatGPT…',connecting:'Iniciando conexão…',tunnel:'Conectando túnel…',preparing:'Preparando ferramentas…',waiting:'Aguardando o ChatGPT…',executing:'Executando ações…',observing:'Consultando a tela…',answering:'Respondendo…'}}:lang==='es'?{allow:'Permitir una vez',deny:'Rechazar',stop:'Detener',approval:'Permiso requerido',reason:'¿Permitir esta acción en la tarea actual?',open:'Abrir conexión…',complete:'Completa los campos obligatorios antes de continuar.',unsupported:'El conector solicitó un formulario incompatible. Rechaza y configúralo en Settings.',working:'Ejecutando tu solicitud…',verify:'Verificar ChatGPT…',phases:{verification:'Verifica ChatGPT…',connecting:'Iniciando conexión…',tunnel:'Conectando túnel…',preparing:'Preparando herramientas…',waiting:'Esperando a ChatGPT…',executing:'Ejecutando acciones…',observing:'Observando la pantalla…',answering:'Respondiendo…'}}:{phases:{verification:'Verify ChatGPT…',connecting:'Starting connection…',tunnel:'Connecting tunnel…',preparing:'Preparing tools…',waiting:'Waiting for ChatGPT…',executing:'Running actions…',observing:'Observing your screen…',answering:'Responding…'}}});
function clearTyped(text){if($('input').value.trim()===text)$('input').value=''}
let projectStarting=false;
async function runProject(text,turnId=crypto.randomUUID()){if(projectStarting || tasks.active || closing)return;projectStarting=true;try{return await dispatchProject(text,turnId)}finally{projectStarting=false}}
async function dispatchProject(text,turnId){if(closing)return;taskSpeech.cancel();lastSpokenTaskText='';taskConversation=false;taskReplySuppressed=true;live?.setOutputMuted(true);live?.stopSpeaking();const observation=observationRequest(text);if(observation)return runObservation(text,observation,turnId);busy=true;clearError();clearAnswer();clearTyped(text);persistTurn('user',text,turnId);await flushHistory();agentSpeaking=false;taskReplySuppressed=true;live?.stopSpeaking();live?.setInputMuted(false);live?.setOutputMuted(true);try{await tasks.start({chatId:activeChat.id,threadId:activeChat.threadId || undefined,prompt:text});void speak(lang==='pt'?'Pedido recebido. A execução está em andamento.':lang==='es'?'Solicitud recibida. La ejecución está en curso.':'Request received. The task is running.').catch(showError)}catch(error){busy=false;showError(error);$('errorMessage').textContent=error.message || t.error}}

async function runObservation(text,request,turnId){
 busy=true;clearError();clearAnswer();clearTyped(text);persistTurn('user',text,turnId);live?.stopSpeaking();
 try{const value=await api('computer/observe',request);if(closing)return;const answer=observationSummary(value,lang);taskReplySuppressed=false;renderAnswer(answer);persistTurn('assistant',answer,crypto.randomUUID());busy=false;setState('idle');void speak(answer).catch(showError)}
 catch(error){busy=false;taskReplySuppressed=false;live?.setOutputMuted(features.replySpeech===false);showError(error)}
}

function receiveTranscript(role,text,messageId,directSpeech=false,spoken=false){
 if(!text)return;
 if(role==='user' && relayedInputs.has(text))return;
 if(role==='user' && directSpeech)voiceInputIdentity=utteranceIdentity({id:messageId,text},voiceInputIdentity,()=>crypto.randomUUID());
 const ident=(role==='user' && directSpeech?voiceInputIdentity.id:null) || (role==='user' && lastSubmitted?.text===text?lastSubmitted.id:null) || messageId || (voiceTurn?.role===role?voiceTurn.id:null) || conversation.parentMessageId || crypto.randomUUID();
 if(role==='user'){
  if(speechRelay && (text===speechRelay || speechRelay.startsWith(text)))return;
  const intent=directSpeech?userIntent(text):null;
  if(intent){taskSpeech.cancel();live?.stopSpeaking();live?.setOutputMuted(true);clearTimeout(voiceIntentTimer);const serial=++voiceIntentSerial;voiceIntentTimer=setTimeout(async()=>{if(closing || serial!==voiceIntentSerial || voiceIntentId===ident+':'+text)return;voiceIntentId=ident+':'+text;try{await handleIntent(text)}catch(error){showError(error)}},1100);return}
  clearTimeout(voiceIntentTimer);speechRelay='';agentSpeaking=false;if(directSpeech && !agentSpeechTimer && requestRoute(text,{enabled:features.agentEnabled})==='conversation'){taskSpeech.cancel();taskConversation=true;taskReplySuppressed=false;live?.setOutputMuted(features.replySpeech===false)}
 }
 if(directSpeech && role==='user' && requestRoute(text,{enabled:features.agentEnabled})==='task'){
  taskConversation=false;taskReplySuppressed=true;clearAnswer();live?.setOutputMuted(true);agentVoiceText=text;clearTimeout(agentSpeechTimer);
  if(ident!==agentVoiceId)agentSpeechTimer=setTimeout(()=>{agentSpeechTimer=undefined;agentVoiceId=ident;if(tasks.active){api('harness/steer',{text:agentVoiceText}).catch(showError);void replyWhileWorking(agentVoiceText).catch(showError)}else runProject(agentVoiceText,ident)},1200);
 }
 if(role==='assistant' && tasks.approval && !agentSpeaking)return;
 if((taskReplySuppressed || (tasks.active && !taskConversation)) && role==='assistant' && !agentSpeaking)return;
 if(!(role==='assistant' && agentSpeaking))persistTurn(role,text,ident);
 if(role==='user')$('caption').textContent=text;else{if(spoken)renderSpoken(text);else if(!agentSpeaking || taskConversation)renderAnswer(text);busy=false;clearTimeout(answerTimer)}
 if(voiceTurn?.role===role && voiceTurn.id===ident)history[history.length-1].content=text;else{voiceTurn={role,id:ident};history.push({role,content:text});history=history.slice(-12)}
 $('clear').hidden=false;
}
async function submit(text){if(!text || closing)return;await startup;if(closing)return;if(await handleIntent(text)){clearTyped(text);return}if(!model && !tasks.active)return;if(tasks.active && requestRoute(text,{enabled:features.agentEnabled})==='task'){await api('harness/steer',{text});void replyWhileWorking(text).catch(showError);persistTurn('user',text,crypto.randomUUID());clearTyped(text);return}if(busy && !tasks.active)return;lastText=text;if(requestRoute(text,{enabled:features.agentEnabled})==='task'){await runProject(text);return}taskConversation=true;taskReplySuppressed=false;lastSubmitted={text,id:crypto.randomUUID()};persistTurn('user',text,lastSubmitted.id);clearError();busy=true;clearAnswer();setState('thinking');
 const turn=transition;
 try{
  await ensureLive(mode!=='voice' || features.microphone===false);if(closing || turn!==transition)return;
  live.setOutputMuted(features.replySpeech===false);voiceTurn={role:'user',id:lastSubmitted.id};history.push({role:'user',content:text});history=history.slice(-12);
  relayInput(text);clearTyped(text);setState('thinking');busy=true;
  clearTimeout(answerTimer);answerTimer=setTimeout(()=>{busy=false;stopVoice();showError({code:'voice_timeout'})},45000);
 }catch(error){busy=false;await stopVoice();showError(error)}
}
async function ready(){
 const [session,prefs,options,chat]=await Promise.all([api('web-account'),api('preferences'),api('features'),api('history/active')]);preferences=prefs;features=options;activeChat=chat;
 if(chat.conversationId)conversation.conversationId=chat.conversationId;if(chat.parentMessageId)conversation.parentMessageId=chat.parentMessageId;
 updateTaskButton();
 if(session.status!=='authenticated'){model='';$('account').hidden=false;resultVisibility();return false}
 document.body.dataset.edgeGlow=String(features.edgeGlow!==false);document.body.style.setProperty('--intelligence-glow-opacity',String(features.edgeIntensity ?? .7));$('account').hidden=true;model='chatgpt-web';resultVisibility();if(!voiceGain)try{voiceGain=await voiceOutput($('audio'),features.voiceVolume ?? 150)}catch{}else voiceGain.setLevel(features.voiceVolume ?? 150);await setMode(features.microphone===false?'text':'voice');updateTaskButton();void tasks.resume().catch(showError);return true;
}
$('speech-title').textContent=lang==='pt'?'Fala':lang==='es'?'Voz':'Speech';$('text-title').textContent=lang==='pt'?'Resposta':lang==='es'?'Respuesta':'Response';
$('input').placeholder=mode==='voice'?t.talk:t.type;$('signinTitle').textContent=t.signinTitle;$('signinDescription').textContent=t.description;$('signin').textContent=t.signIn;$('clear').setAttribute('aria-label',t.clear);$('retry').textContent=t.retry;$('typeInstead').textContent=t.typeInstead;
$('composer').onsubmit=event=>{event.preventDefault();submit($('input').value.trim()).catch(error=>{showError(error);$('errorMessage').textContent=error.message || t.error})};
$('switch').onclick=()=>tasks.active?tasks.stop().catch(showError):setMode(mode==='voice'?'text':'voice');$('voiceLabel').onclick=()=>setMode('text');

$('clear').onclick=async()=>{textAbort?.abort();await stopVoice();history=[];conversation={};lastText='';$('input').value='';$('caption').textContent='';clearAnswer();$('clear').hidden=true;await setMode(mode);resultVisibility()};
$('retry').onclick=async()=>{try{if(!model)await ready();if(!model)return;if(mode==='voice')await setMode('voice');else if(lastText)await submit(lastText)}catch(error){showError(error)}};
$('typeInstead').onclick=()=>setMode('text');
window.quickintoshRefresh=async()=>{await flushHistory();const [options,prefs]=await Promise.all([api('features'),api('preferences')]);const microphoneChanged=options.microphone!==features.microphone;features=options;preferences=prefs;document.body.dataset.edgeGlow=String(features.edgeGlow!==false);document.body.style.setProperty("--intelligence-glow-opacity",String(features.edgeIntensity ?? .7));voiceGain?.setLevel(features.voiceVolume ?? 150);displayResponses();if(microphoneChanged)await setMode(features.microphone?'voice':'text')};
window.quickintoshMode=setMode;
window.quickintoshToggle=()=>window.quickintoshClose();
window.quickintoshClose=async()=>{if(closing)return;closing=true;popupMotion.cancel();taskSpeech.cancel();clearTimeout(agentSpeechTimer);clearTimeout(voiceIntentTimer);tasks.close();const turn=++transition;native?.hide();await flushHistory();textAbort?.abort();clearInterval(poll);await stopVoice();if(turn!==transition || !closing)return;if(turn===transition && closing){history=[];conversation={};lastText='';clearAnswer();$('input').value='';$('caption').textContent='';$('clear').hidden=true;clearError();native?.close()}};
window.quickintoshReopen=async next=>{closing=false;transition++;history=[];conversation={};lastText='';clearAnswer();$('caption').textContent='';$('clear').hidden=true;const opening=transition;startup=ready().catch(error=>{if(opening===transition && !closing)showError(error)});await startup;if(opening===transition && !closing)await tasks.resume()};

$('signin').onclick=async()=>{await bridgeReady;native.openWebLogin();$('signin').disabled=true;clearInterval(poll);poll=setInterval(async()=>{try{if(await ready()){clearInterval(poll);$('signin').disabled=false}}catch(error){showError(error)}},2500);setTimeout(()=>{clearInterval(poll);$('signin').disabled=false},300000)};
showMode();$('input').focus();setState('connecting');startup=ready().catch(showError);
window.quickintoshQueuedType=(text,send)=>{ $('input').value=text;$('input').focus();if(send)startup.then(()=>submit(text)) };bridgeReady.then(()=>native.inputReady());

window.quickintoshMusic=async track=>{await startup;if(closing)return;const title=String(track.title || '').slice(0,300),artist=String(track.artist || '').slice(0,300);const answer=lang==='pt'?`Hmm, parece que a música que você está querendo descobrir é ${title}${artist?' de '+artist:''}.`:lang==='es'?`Hmm, parece que la canción que quieres descubrir es ${title}${artist?' de '+artist:''}.`:`Hmm, it sounds like the song you want to identify is ${title}${artist?' by '+artist:''}.`;const id=crypto.randomUUID();persistTurn('user',lang==='pt'?'Que música está tocando?':lang==='es'?'¿Qué canción está sonando?':'What song is playing?',id);persistTurn('assistant',answer,id);renderAnswer(answer);await flushHistory();void speak(answer).catch(showError)};
