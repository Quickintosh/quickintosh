// One bounded audio graph per visible call. No device is opened while hidden.
export async function createAudioInput({microphone,systemAudio,signal,isSpeaking=()=>false}){
 let mic,context,source,destination,reader,closed=false;const nodes=new Set();
 const close=()=>{if(closed)return;closed=true;reader?.cancel().catch(()=>{});mic?.getTracks().forEach(track=>track.stop());destination?.stream.getTracks().forEach(track=>track.stop());for(const node of nodes){try{node.stop();node.disconnect()}catch{}}try{source?.stop()}catch{};if(context)void context.close();signal?.removeEventListener('abort',close)};
 try{
  if(microphone)mic=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:true},video:false});
  if(signal?.aborted){close();throw new DOMException('Aborted','AbortError')}
  signal?.addEventListener('abort',close,{once:true});
  if(microphone && !systemAudio)return {stream:mic,close};
  context=new AudioContext();destination=context.createMediaStreamDestination();
  if(mic)context.createMediaStreamSource(mic).connect(destination);
  // A real silent sender is required by the website voice SDP even for typing.
  source=context.createConstantSource();const gain=context.createGain();gain.gain.value=0;source.connect(gain).connect(destination);source.start();await context.resume();
  if(systemAudio){
   const response=await fetch('/api/system-audio',{signal});if(!response.ok)throw Error('System audio capture is not available');
   reader=response.body.getReader();let nextTime=context.currentTime,leftover=new Uint8Array();
   void(async()=>{try{while(!closed){const {value,done}=await reader.read();if(done)break;const data=new Uint8Array(leftover.length+value.length);data.set(leftover);data.set(value,leftover.length);const count=Math.floor(data.length/2);leftover=data.slice(count*2);
    if(isSpeaking()){nextTime=context.currentTime;continue}if(!count)continue;
    const samples=new Float32Array(count),view=new DataView(data.buffer,data.byteOffset,count*2);for(let i=0;i<count;i++)samples[i]=view.getInt16(i*2,true)/32768;
    const buffer=context.createBuffer(1,count,16000);buffer.copyToChannel(samples,0);const node=context.createBufferSource();node.buffer=buffer;node.connect(destination);nodes.add(node);node.onended=()=>{nodes.delete(node);node.disconnect()};
    if(nextTime<context.currentTime || nextTime>context.currentTime+.4)nextTime=context.currentTime+.02;node.start(nextTime);nextTime+=buffer.duration;
   }}catch(error){if(!closed)close()}})();
  }
  return {stream:destination.stream,close};
 }catch(error){close();throw error}
}
