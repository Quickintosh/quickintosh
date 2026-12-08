const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const scope=vm.createContext({});vm.runInContext(fs.readFileSync('modules/quickintosh/personalization/WeatherStrength.js','utf8').replace('.pragma library',''),scope);
for(const codes of [[51,53,55],[61,63,65],[80,81,82],[95,96,99]]){
 const values=codes.map(code=>scope.rain(code,code>=95?'storm':'rain'));
 assert(values.every(v=>v>0&&v<=1));assert(values[0]<values[1]&&values[1]<values[2]);
}
assert(scope.rain(51,'rain')<scope.rain(61,'rain'));
for(const kind of ['sun','moon','cloud','partly','partlyNight','fog','snow',''])assert.equal(scope.rain(51,kind),0);
assert.equal(scope.rain(56,'rain'),scope.rain(51,'rain'));assert.equal(scope.rain(66,'rain'),scope.rain(61,'rain'));
assert.equal(scope.rain(-1,'rain'),.45);
console.log('PASS bounded visual rain profiles, ordered drizzle/rain/showers/storms, freezing categories and non-rain isolation');
