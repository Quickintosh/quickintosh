// Local music metadata and explicit queue moves only; no Spotify credentials.
(async function quickintoshQueue(){
 if(globalThis.__quickintoshQueueBridge)return;
 globalThis.__quickintoshQueueBridge=true;
 function readQueue(){
  const api=globalThis.Spicetify,native=api?.Platform?.PlayerAPI?._queue;
  return [api?.Queue,native?._state,native?._queue].find(q=>Array.isArray(q?.nextTracks));
 }
 function controller(){
  const api=globalThis.Spicetify?.Platform?.PlayerAPI;
  return typeof api?.reorderQueue==='function' ? api:typeof api?._queue?.reorderQueue==='function' ? api._queue:null;
 }
 while(!globalThis.Spicetify?.Player || !readQueue())await new Promise(r=>setTimeout(r,500));
 const endpoint='http://127.0.0.1:43891/queue',key='@LOCAL_BRIDGE_KEY@';
 let busy=false,completed=[];const processed=new Map();
 function identity(provided){const track=provided?.contextTrack || provided?.track || provided;return {uid:String(track?.uid || provided?.uid || ''),uri:track?.uri || provided?.uri || ''};}
 function row(provided){
  const track=provided?.contextTrack || provided?.track || provided,meta=track?.metadata || {};
  let art=meta.image_xlarge_url || meta.image_large_url || meta.image_url || '';
  if(art.startsWith('spotify:image:'))art='https://i.scdn.co/image/'+art.split(':').pop();
  return {...identity(provided),title:meta.title || track?.name || '',artist:meta.artist_name || track?.artists?.map(a=>a.name).join(', ') || '',art,length:Number(meta.duration || meta.duration_ms || track?.duration?.milliseconds || 0)/1000};
 }
 function same(a,b){return a.uid===b.uid && a.uri===b.uri;}
 function revision(queue){return String(queue?.queueRevision ?? '');}
 async function move(command){
  if(processed.has(command.id))return processed.get(command.id);
  let result={id:command.id,ok:false};
  try{
   const queue=readQueue(),api=controller();
   if(command.action!=='move' || !['before','after'].includes(command.position) || !api || !Array.isArray(queue?.nextTracks))throw Error('Spotify does not support this queue move');
   if(Date.now()>command.expiresAt || revision(queue)!==command.revision)throw Error('The queue changed. Try dragging the track again.');
   const rows=queue.nextTracks.map(identity);
   function nativeRef(ref){
    if(ref.uid && rows.filter(r=>r.uid===ref.uid).length===1)return ref;
    if(rows.filter(r=>r.uri===ref.uri).length===1)return {uid:'',uri:ref.uri};
    throw Error('This track is no longer identified uniquely in the queue');
   }
   function find(ref){const safe=nativeRef(ref);return rows.findIndex(r=>safe.uid ? r.uid===safe.uid:r.uri===safe.uri);}
   const from=find(command.track),anchor=find(command.anchor);
   if(from===anchor)throw Error('Choose two different tracks');
   const expected=rows.slice(),[track]=expected.splice(from,1),target=expected.findIndex(r=>same(r,rows[anchor]));
   expected.splice(target+(command.position==='after' ? 1:0),0,track);
   let timeout;
   try{
    await Promise.race([api.reorderQueue([nativeRef(rows[from])],{[command.position]:nativeRef(rows[anchor])}),new Promise((_,reject)=>{timeout=setTimeout(()=>reject(Error('Spotify took too long to reorder the queue')),Math.max(1,Math.min(3500,command.expiresAt-Date.now()-500)))})]);
   }finally{clearTimeout(timeout);}
   // Confirm the player published the new order, not just an accepted RPC.
   const deadline=Date.now()+2000;
   while(true){
    const actual=readQueue()?.nextTracks?.map(identity) || [];
    if(actual.length===expected.length && expected.every((r,i)=>same(r,actual[i]))){result.ok=true;break;}
    if(Date.now()>deadline)throw Error('Spotify has not confirmed the new order yet');
    await new Promise(r=>setTimeout(r,40));
   }
  }catch(error){result.error=String(error?.message || 'Could not reorder the queue');}
  processed.set(command.id,result);if(processed.size>32)processed.delete(processed.keys().next().value);
  return result;
 }
 async function send(){
  if(busy)return;busy=true;let acknowledge=false;
  try{
   const queue=readQueue();if(!Array.isArray(queue?.nextTracks))return;
   const sent=completed.slice();
   const response=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json','X-Quickintosh-Key':key},body:JSON.stringify({items:queue.nextTracks.slice(0,200).map(row),revision:revision(queue),reorderable:!!controller(),completed:sent}),signal:AbortSignal.timeout(1500)});
   if(response?.status===200 && typeof response.json==='function'){
    completed=completed.filter(item=>!sent.includes(item));
    const payload=await response.json();
    for(const command of (Array.isArray(payload.commands) ? payload.commands:[]).slice(0,1)){
     if(!/^[a-f0-9]{32}$/.test(command?.id || ''))continue;
     completed.push(await move(command));acknowledge=true;
    }
   }
  }catch(_){}finally{busy=false;if(acknowledge)Promise.resolve().then(send);}
 }
 Spicetify.Player.addEventListener('songchange',send);
 setInterval(send,3000);send();
})();
