import {test} from 'node:test';import assert from 'node:assert/strict';import {performance} from 'node:perf_hooks';
import '../modules/quickintosh/intelligence/server.mjs';
const {connectChatGPTRealtime}=await import('../modules/quickintosh/intelligence/vendor/core/src/realtime-browser.ts');
test('signaling starts at first usable candidate, without waiting on remaining interfaces',async()=>{
 const timers=[];let signaledAt=0;const start=performance.now();
 class Peer extends EventTarget{
  iceGatheringState='gathering';localDescription={sdp:'v=0\r\n'};
  createDataChannel(){return Object.assign(new EventTarget(),{readyState:'open',send(){},close(){}})}
  addTrack(){} async createOffer(){return {type:'offer',sdp:'v=0\r\n'}}
  async setLocalDescription(){timers.push(setTimeout(()=>{this.localDescription.sdp+='a=candidate:1 1 UDP 1 127.0.0.1 9999 typ host\r\n';this.dispatchEvent(new Event('icecandidate'))},30));timers.push(setTimeout(()=>{this.iceGatheringState='complete';this.dispatchEvent(new Event('icegatheringstatechange'));this.dispatchEvent(new Event('icecandidate'))},500))}
  async setRemoteDescription(){} close(){}
 }
 const oldPeer=globalThis.RTCPeerConnection,oldNav=Object.getOwnPropertyDescriptor(globalThis,'navigator');globalThis.RTCPeerConnection=Peer;Object.defineProperty(globalThis,'navigator',{configurable:true,value:{mediaDevices:{}}});
 try{const connection=await connectChatGPTRealtime({peerConnection:new Peer(),mediaStream:{getTracks:()=>[],getVideoTracks:()=>[],getAudioTracks:()=>[]},audioElement:{muted:false,play:async()=>{}},addVideoTransceiver:false,bargeIn:false,fetch:async()=>{signaledAt=performance.now()-start;return new Response('v=0\r\n')}});connection.close();assert.ok(signaledAt>=20 && signaledAt<300,`signaling at ${signaledAt}ms versus 500ms completion`);console.log('FIRST_CANDIDATE_SIGNAL_MS',signaledAt.toFixed(2));}
 finally{timers.forEach(clearTimeout);globalThis.RTCPeerConnection=oldPeer;if(oldNav)Object.defineProperty(globalThis,'navigator',oldNav);else delete globalThis.navigator}
});
test('waiting for the first candidate remains bounded and cancellable',async()=>{
 class Peer extends EventTarget{
  iceGatheringState='gathering';localDescription={sdp:'v=0\r\n'};closed=false;
  createDataChannel(){return Object.assign(new EventTarget(),{readyState:'open',send(){},close(){}})}
  addTrack(){} async createOffer(){return {sdp:'v=0\r\n'}}async setLocalDescription(){} close(){this.closed=true}
 }
 const oldPeer=globalThis.RTCPeerConnection,oldNav=Object.getOwnPropertyDescriptor(globalThis,'navigator');globalThis.RTCPeerConnection=Peer;Object.defineProperty(globalThis,'navigator',{configurable:true,value:{mediaDevices:{}}});
 try{
  for(const cancelled of [false,true]){const peer=new Peer(),abort=new AbortController();if(cancelled)abort.abort();let calls=0;
   await assert.rejects(connectChatGPTRealtime({peerConnection:peer,signal:abort.signal,iceGatheringTimeoutMs:25,mediaStream:{getTracks:()=>[],getVideoTracks:()=>[],getAudioTracks:()=>[]},audioElement:{muted:false},addVideoTransceiver:false,bargeIn:false,fetch:async()=>{calls++;return new Response('v=0')}}));
   assert.equal(calls,0);assert.equal(peer.closed,true);
  }
 }finally{globalThis.RTCPeerConnection=oldPeer;if(oldNav)Object.defineProperty(globalThis,'navigator',oldNav);else delete globalThis.navigator}
});
