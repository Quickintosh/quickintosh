// Read only numeric transport totals. Never collect candidate IPs, URLs, SDP,
// account information or audio. A single timer exists only during the call.
export function transportTotals(stats){const totals={sentBytes:0,receivedBytes:0,roundTripMs:0};for(const row of stats.values())if(row.type==='transport'){totals.sentBytes+=row.bytesSent || 0;totals.receivedBytes+=row.bytesReceived || 0}else if(row.type==='candidate-pair' && row.nominated && row.state==='succeeded')totals.roundTripMs=Math.round((row.currentRoundTripTime || 0)*1000);return totals}
export function watchVoiceNetwork(peer,{signal,report,interval=3000}){
 let timer,closed=false;const started=performance.now();
 async function sample(){if(closed)return;try{const totals=transportTotals(await peer.getStats());if(!closed)await report({...totals,elapsedMs:Math.round(performance.now()-started)})}catch{}if(!closed)timer=setTimeout(sample,interval)}
 function close(){closed=true;clearTimeout(timer);signal?.removeEventListener('abort',close)}
 signal?.addEventListener('abort',close,{once:true});if(!signal?.aborted)void sample();return close;
}
