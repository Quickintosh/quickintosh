import test from 'node:test';import assert from 'node:assert/strict';import {voiceOutput} from '../modules/quickintosh/intelligence/voice-output.mjs';
import {validateFeatures} from '../modules/quickintosh/intelligence/features.mjs';
test('maximum and legacy amplified settings keep native voice audible without an audio graph',async()=>{
 const old=globalThis.AudioContext;globalThis.AudioContext=class{constructor(){throw Error('No auxiliary audio graph is allowed')}};
 try{
  const element={srcObject:{},volume:0,muted:false};const output=await voiceOutput(element,200);assert.equal(element.volume,1);
  for(const [level,expected] of [[0,0],[5,.05],[50,.5],[100,1],[150,1],[200,1],[100,1]]){output.setLevel(level);assert.equal(element.volume,expected)}
  element.srcObject={};output.setLevel(100);assert.equal(element.volume,1);assert.equal(element.muted,false);
  element.muted=true;output.setLevel(100);assert.equal(element.muted,true);output.close();output.setLevel(0);assert.equal(element.volume,1);
 }finally{globalThis.AudioContext=old}
});
test('volume validation migrates old amplification levels and handles invalid input',async()=>{
 assert.equal(validateFeatures({voiceVolume:200}).voiceVolume,200);assert.equal(validateFeatures({}).voiceVolume,150);
 const element={volume:0};const output=await voiceOutput(element);assert.equal(element.volume,1);output.setLevel(NaN);assert.equal(element.volume,1);output.setLevel(-3);assert.equal(element.volume,0);
});

test('call voice sharing defaults off and requires a boolean opt-in',()=>{assert.equal(validateFeatures({}).shareVoice,false);assert.equal(validateFeatures({shareVoice:true}).shareVoice,true);assert.equal(validateFeatures({shareVoice:'true'}).shareVoice,false)});

test('microphone selection accepts device names without control characters',()=>{assert.equal(validateFeatures({}).microphoneDevice,'');assert.equal(validateFeatures({microphoneDevice:'easyeffects_source'}).microphoneDevice,'easyeffects_source');assert.equal(validateFeatures({microphoneDevice:'bad\nname'}).microphoneDevice,'')});

test('computer listening is strictly opt-in',()=>{assert.equal(validateFeatures({}).listenComputer,false);assert.equal(validateFeatures({listenComputer:true}).listenComputer,true);assert.equal(validateFeatures({listenComputer:'true'}).listenComputer,false)});
