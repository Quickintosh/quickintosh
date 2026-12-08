// Local queue metadata only: no credentials, playback tokens or external requests.
(async function quickintoshQueue(){
 if(globalThis.__quickintoshQueueBridge)return;
 globalThis.__quickintoshQueueBridge=true;
 function readQueue(){
  const api=globalThis.Spicetify;
  const native=api?.Platform?.PlayerAPI?._queue;
  // Some Spotify versions populate PlayerAPI before the public Player.origin
  // alias. Read the same queue controller used by Spicetify's public getter.
  return [api?.Queue,native?._state,native?._queue].find(q=>Array.isArray(q?.nextTracks));
 }
 while(!globalThis.Spicetify?.Player || !readQueue())await new Promise(r=>setTimeout(r,500));
 const endpoint='http://127.0.0.1:43891/queue';
 const key='@LOCAL_BRIDGE_KEY@';let busy=false;
 function row(provided){
  const track=provided?.contextTrack || provided?.track || provided;
  const meta=track?.metadata || {};const uri=track?.uri || provided?.uri || '';
  let art=meta.image_xlarge_url || meta.image_large_url || meta.image_url || '';
  if(art.startsWith('spotify:image:'))art='https://i.scdn.co/image/'+art.split(':').pop();
  return {uri,title:meta.title || track?.name || '',artist:meta.artist_name || track?.artists?.map(a=>a.name).join(', ') || '',art,length:Number(meta.duration || meta.duration_ms || track?.duration?.milliseconds || 0)/1000};
 }
 async function send(){
  if(busy)return;busy=true;
  try{const queue=readQueue();if(!Array.isArray(queue?.nextTracks))return;const items=queue.nextTracks.slice(0,200).map(row);
   await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json','X-Quickintosh-Key':key},body:JSON.stringify({items}),signal:AbortSignal.timeout(1500)});
  }catch(_){}finally{busy=false;}
 }
 Spicetify.Player.addEventListener('songchange',send);
 setInterval(send,3000);send();
})();
