.pragma library
// Calls recognised from the PipeWire streams of tools/pipewire-watch.py, for programs that do not
// say more themselves. Using a microphone alone is not a call.
const discord=[['canary','discordcanary'],['ptb','discordptb'],['stable','discord'],['equibop','equibop']]
function call(client,channel,external){
 return {client:client,active:true,channel:channel,channelId:'',image:'',controls:false,guild:'',streamer:false,participants:[],external:external}
}
function detect(nodes){
 const streams=(Array.isArray(nodes) ? nodes:[]).filter(node=>String(node.type || '').endsWith(':Node') && node.info?.props && (node.info.state || 'running')==='running')
  .map(node=>node.info.props).filter(props=>String(props['media.class'] || '').startsWith('Stream/'))
 // Discord has a WebRTC stream in each direction during a call.
 const external={}
 for(const [client,binary] of discord){
  const kinds=streams.filter(props=>String(props['application.process.binary'] || '').toLowerCase().replace(/^\.+|\.+$/g,'').replace(/-wrapped$/,'')===binary
   && String(props['application.name'] || '').toLowerCase()==='webrtc voiceengine').map(props=>props['media.class'])
  if(kinds.includes('Stream/Input/Audio') && kinds.includes('Stream/Output/Audio'))
   external[client]=call(client,'Discord '+client[0].toUpperCase()+client.slice(1)+' call',true)
 }
 // Others only when they declare it.
 const names=streams.filter(props=>['communication','phone'].includes(String(props['media.role'] || '').toLowerCase()) && !/discord|equibop/i.test(String(props['application.name'] || '')))
  .map(props=>String(props['application.name'] || props['application.process.binary'] || 'Communication app').slice(0,100))
 const calls=Array.from(new Set(names)).sort()
 return {external:external,generic:calls.length ? call('system',calls.join(' · '),false):null}
}
// What a client says about itself comes first.
function merge(published,external){
 const result=Object.assign({},published)
 for(const client in external)if(!result[client]?.active)result[client]=external[client]
 return result
}
