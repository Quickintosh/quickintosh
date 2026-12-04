// Test-only browser peer: exercises the real SDK/WebRTC/permission lifecycle
// with fake audio. No ChatGPT credential, upstream server or microphone is used.
window.qaTracks=[];window.qaSessions=[];window.qaRelays=[];
const media=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
navigator.mediaDevices.getUserMedia=async constraints=>{const stream=await media(constraints);window.qaTracks.push(...stream.getTracks());return stream};
const originalFetch=window.fetch.bind(window);
window.fetch=async(input,options={})=>{
 const path=String(input);
 if(['/api/realtime/web','/api/realtime/app-server'].includes(path) && options.method==='POST'){
  const request=JSON.parse(options.body);window.qaSessions.push(request.session);const peer=new RTCPeerConnection();window.qaPeer=peer;
  let channel;if(path==='/api/realtime/web'){channel=peer.createDataChannel('',{negotiated:true,id:0});window.qaChannel=channel;channel.onopen=()=>channel.send(JSON.stringify({type:'startup_telemetry',conversation_id:'review-conversation'}))}else peer.ondatachannel=event=>{window.qaChannel=event.channel};if(channel)channel.onmessage=async event=>{try{const data=typeof event.data==='string'?event.data:event.data instanceof Blob?await event.data.text():new TextDecoder().decode(event.data);const packet=JSON.parse(data),value=packet.type==='data_message'?JSON.parse(packet.data):packet;if(value.type==='relay_message'){window.qaRelays.push(value.payload.message.content.parts.join(''));channel.send(JSON.stringify({type:'state_update',payload:{new_state:'speaking'}}));setTimeout(()=>channel.readyState==='open'&&channel.send(JSON.stringify({type:'state_update',payload:{new_state:'listening'}})),250)}}catch{}setTimeout(()=>channel.send(JSON.stringify({type:'chat_message_delta',payload:{delta:{v:{message:{id:'review-answer',author:{role:'assistant'},content:{parts:[window.qaRelays.at(-1)?.includes('The user used Music Finder') ? 'I found Fixture Song by Fixture Artist.' : 'Your **workspace** is ready. Continue at urlhttps://github.com/Quickintosh/quickintosh. citeturn_private_test']}}}}}})),80)};
  await peer.setRemoteDescription({type:'offer',sdp:request.sdp});
  await peer.setLocalDescription(await peer.createAnswer());
  if(peer.iceGatheringState!=='complete')await new Promise(resolve=>{const end=()=>{if(peer.iceGatheringState==='complete'){peer.removeEventListener('icegatheringstatechange',end);resolve()}};peer.addEventListener('icegatheringstatechange',end);setTimeout(resolve,1000)});
  return path==='/api/realtime/web'?new Response(peer.localDescription.sdp,{headers:{'content-type':'application/sdp'}}):Response.json({sessionId:'private-local-peer',sdp:peer.localDescription.sdp},{status:201});
 }
 if(path.includes('/realtime/app-server/private-local-peer/events')){
  const stream=new ReadableStream({start(controller){controller.enqueue(new TextEncoder().encode('{"type":"session.started"}\n'));options.signal?.addEventListener('abort',()=>{try{controller.close()}catch{}},{once:true})}});
  return new Response(stream,{headers:{'content-type':'application/x-ndjson'}});
 }
 if(path.includes('/realtime/app-server/private-local-peer') && options.method==='DELETE'){window.qaPeer?.close();return Response.json({closed:true})}
 return originalFetch(input,options);
};
