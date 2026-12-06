// A stable sender survives microphone changes, preserving incoming speech.
export async function microphoneInput({enabled,signal,systemAudio=false}){
 const context=new AudioContext(),destination=context.createMediaStreamDestination();let mic,node,closed=false,serial=0;
 const silent=context.createConstantSource(),gain=context.createGain();gain.gain.value=0;silent.connect(gain).connect(destination);silent.start();void context.resume().catch(()=>{});
 function release(){node?.disconnect();node=null;mic?.getTracks().forEach(track=>track.stop());mic=null}
 async function setEnabled(value){const version=++serial;release();if(!value || closed)return;const stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:!systemAudio,noiseSuppression:!systemAudio,autoGainControl:!systemAudio},video:false});if(closed || version!==serial || signal?.aborted){stream.getTracks().forEach(track=>track.stop());return}mic=stream;node=context.createMediaStreamSource(stream);node.connect(destination)}
 async function setSystemAudio(value){systemAudio=!!value;for(const track of mic?.getAudioTracks() || [])await track.applyConstraints({echoCancellation:!systemAudio,noiseSuppression:!systemAudio,autoGainControl:!systemAudio})}
 function close(){if(closed)return;closed=true;serial++;release();silent.stop();destination.stream.getTracks().forEach(track=>track.stop());void context.close();signal?.removeEventListener('abort',close)}
 signal?.addEventListener('abort',close,{once:true});try{if(signal?.aborted)throw new DOMException('Aborted','AbortError');await setEnabled(enabled);return {stream:destination.stream,setEnabled,setSystemAudio,close}}catch(error){close();throw error}
}
