// Calls recognised from the PipeWire streams, for programs that do not say more themselves.
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict')
const c={};vm.createContext(c);vm.runInContext(fs.readFileSync(__dirname+'/../shell/src/services/voice-streams.js','utf8').replace('.pragma library',''),c)
const plain=value=>JSON.parse(JSON.stringify(value))
const node=(cls,name,binary,props={},state='running')=>({id:1,type:'PipeWire:Interface:Node',info:{state,props:{'media.class':cls,'application.name':name,'application.process.binary':binary,...props}}})
const input=(binary,state)=>node('Stream/Input/Audio','WEBRTC VoiceEngine',binary,{},state),output=(binary,state)=>node('Stream/Output/Audio','WEBRTC VoiceEngine',binary,{},state)
const detect=nodes=>plain(c.detect(nodes))
const nothing={external:{},generic:null}

// Both directions are needed: one alone is a sound or a microphone test.
for(const nodes of [undefined,[],[{id:3}],[input('Discord')],[output('Discord')],[input('Discord'),output('Discord','idle')],[input('Discord'),output('DiscordPTB')]])
  assert.deepEqual(detect(nodes),nothing)
for(const [client,binary,title] of [['stable','.Discord-wrapped','Discord Stable call'],['canary','DiscordCanary','Discord Canary call'],['ptb','DiscordPTB','Discord Ptb call'],['equibop','equibop','Discord Equibop call']]){
  const found=detect([input(binary),output(binary)])
  assert.deepEqual(Object.keys(found.external),[client])
  assert.equal(found.external[client].channel,title)
  assert.equal(found.external[client].external,true)
  assert.deepEqual(found.external[client].participants,[])
  assert.equal(found.external[client].controls,false)
}
// Music from Discord is not a call.
assert.deepEqual(detect([input('Discord'),node('Stream/Output/Audio','Chromium','Discord')]),nothing)

// Others only when they declare the role. Using the microphone is not enough.
assert.deepEqual(detect([node('Stream/Input/Audio','Recorder','recorder')]),nothing)
const role={'media.role':'Communication'}
const found=detect([node('Stream/Output/Audio','Phone','phone',{'media.role':'phone'}),node('Stream/Input/Audio','Chat','chat',role),node('Stream/Output/Audio','Chat','chat',role)])
assert.equal(found.generic.channel,'Chat · Phone')
assert.equal(found.generic.client,'system')
assert.deepEqual(detect([node('Stream/Input/Audio','Chat','chat',role,'suspended'),node('Audio/Source','Headset','',role),node('Stream/Input/Audio','Discord','Discord',role)]),nothing)

// What the client says wins while it is in a call; the streams take over when it leaves or says nothing.
const external={canary:{active:true,external:true}}
assert.deepEqual(plain(c.merge({canary:{active:true,channel:'Server'}},external)),{canary:{active:true,channel:'Server'}})
assert.deepEqual(plain(c.merge({canary:{active:false},ptb:{active:true}},external)),{canary:external.canary,ptb:{active:true}})
assert.deepEqual(plain(c.merge({},external)),external)
console.log('voice streams: passed')
