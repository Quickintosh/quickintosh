// Which picture and colour a logo setting resolves to, in the bar and at startup.
const fs = require('fs'), vm = require('vm'), assert = require('assert'), path = require('path');
const file = path.join(__dirname, '../modules/quickintosh/logo/LogoCatalog.js');
const logo = {};
vm.createContext(logo);
vm.runInContext(fs.readFileSync(file, 'utf8').replace(/^\.pragma library$/m, ''), logo);

assert.equal(logo.SIZE, 512);
assert.equal(logo.maxBarSize('linux'), 20);
for (const key of ['quickintosh','text']) assert.equal(logo.maxBarSize(key), 28);
assert.equal(logo.source({logoType:'linux'}, '/shell', true), 'file:///shell/components/logo/linux-preview.png');
const keys = Array.from(logo.presets, p => p.key);
assert.deepEqual(keys, ['quickintosh', 'linux']);

const source = options => logo.source(options, '/shell');
for (const preset of logo.presets)
  assert.equal(source({logoType: preset.key}), 'file:///shell/' + preset.file);
assert.equal(source({logoType: 'linux', preview: true}), 'file:///shell/components/logo/linux-preview.png');
assert.equal(source({logoType: 'image', logoSource: '/a b/#.png'}), 'file:///a%20b/%23.png');
assert.equal(logo.source({logoType:'linux'}, '/shell', true, 20), 'file:///shell/components/logo/linux-20.png');
assert.equal(logo.color({logoType:'image', logoSource:'/a',logoColorMode:'original'},'#fff'),'');
for (const type of ['apple', 'claude', 'chatgpt', 'gemini', 'text', 'future', undefined]) {
  const saved = {logoType:type, logoSource:'/saved/photo.png'};
  assert.equal(logo.effectiveType(type), 'quickintosh');
  assert.equal(source(saved), 'file:///shell/components/logo/quickintosh.png');
  assert.equal(saved.logoSource, '/saved/photo.png');
}
assert.equal(source(null), 'file:///shell/components/logo/quickintosh.png');

const color = (type, mode) => logo.color({logoType: type, logoColorMode: mode, logoColor: '#112233'}, '#fafafa');
assert.equal(color('claude', 'follow'), '#fafafa');
assert.equal(color('claude', 'custom'), '#112233');

// Single-colour marks and text have no colours of their own, so they stay readable.
for (const type of ['quickintosh', 'chatgpt', 'linux', 'text', 'image', 'gemini', 'claude']) assert.equal(color(type, 'original'), '#fafafa');
assert.equal(logo.color(undefined, '#fafafa'), '#fafafa');
assert.equal(logo.color({logoType: 'quickintosh', logoColorMode: 'custom', logoColor: 'nonsense'}, '#fafafa'), '#fafafa');

// The startup screen is black: a logo nobody could see there turns white.
const startup = (type, mode, value) => logo.startupColor({logoType: type, logoColorMode: mode, logoColor: value});
assert.equal(startup('quickintosh', 'follow', '#000000'), '#ffffff');
assert.equal(startup('claude', 'custom', '#d97757'), '#d97757');
assert.equal(startup('claude', 'custom', '#0000ff'), '#0000ff');
assert.equal(startup('claude', 'custom', '#17171a'), '#ffffff');
assert.equal(startup('gemini', 'original', '#fafafa'), '#ffffff');
console.log('LOGO_CATALOG_OK');
