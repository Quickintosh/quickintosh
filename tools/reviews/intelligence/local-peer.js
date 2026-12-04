// Test-only browser peer: exercises the real SDK/WebRTC/permission lifecycle
// with fake audio. No ChatGPT credential, upstream server or microphone is used.
window.qaTracks=[];
const media=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
navigator.mediaDevices.getUserMedia=async constraints=>{const stream=await media(constraints);window.qaTracks.push(...stream.getTracks());return stream};
const originalFetch=window.fetch.bind(window);
window.fetch=async(input,options={})=>{
 const path=String(input);
 if(path==='/api/realtime/app-server' && options.method==='POST'){
  const request=JSON.parse(options.body),peer=new RTCPeerConnection();window.qaPeer=peer;
  peer.ondatachannel=event=>{window.qaChannel=event.channel};
  await peer.setRemoteDescription({type:'offer',sdp:request.sdp});
  await peer.setLocalDescription(await peer.createAnswer());
  if(peer.iceGatheringState!=='complete')await new Promise(resolve=>{const end=()=>{if(peer.iceGatheringState==='complete'){peer.removeEventListener('icegatheringstatechange',end);resolve()}};peer.addEventListener('icegatheringstatechange',end);setTimeout(resolve,1000)});
  return Response.json({sessionId:'private-local-peer',sdp:peer.localDescription.sdp},{status:201});
 }
 if(path.includes('/realtime/app-server/private-local-peer/events')){
  const stream=new ReadableStream({start(controller){controller.enqueue(new TextEncoder().encode('{"type":"session.started"}\n'));options.signal?.addEventListener('abort',()=>{try{controller.close()}catch{}},{once:true})}});
  return new Response(stream,{headers:{'content-type':'application/x-ndjson'}});
 }
 if(path.includes('/realtime/app-server/private-local-peer') && options.method==='DELETE'){window.qaPeer?.close();return Response.json({closed:true})}
 return originalFetch(input,options);
};
