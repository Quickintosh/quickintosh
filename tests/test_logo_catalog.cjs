// Which picture and colour a logo setting resolves to, in the bar and at startup.
const fs = require('fs'), vm = require('vm'), assert = require('assert'), path = require('path');
const file = path.join(__dirname, '../modules/quickintosh/logo/LogoCatalog.js');
const logo = {};
vm.createContext(logo);
vm.runInContext(fs.readFileSync(file, 'utf8').replace(/^\.pragma library$/m, ''), logo);

assert.equal(logo.SIZE, 512);
const keys = Array.from(logo.presets, p => p.key);
assert.deepEqual(keys, ['apple', 'claude', 'chatgpt', 'gemini', 'linux']);

const source = options => logo.source(options, '/shell', '/home/me');
for (const preset of logo.presets)
  assert.equal(source({logoType: preset.key}), 'file:///shell/' + preset.file);
assert.equal(source({logoType: 'text', logoText: 'Q'}), '');
assert.equal(source({logoType: 'image', logoSource: '/a/b c#1.png'}), 'file:///a/b%20c%231.png');
assert.equal(source({logoType: 'image', logoSource: '~/x.png'}), 'file:///home/me/x.png');
// Nothing chosen, unknown, or no configuration yet: the Apple logo.
for (const options of [{logoType: 'image', logoSource: ''}, {logoType: 'future'}, {}, undefined, null])
  assert.equal(source(options), 'file:///shell/components/apple.png');

// An empty colour means: paint the picture with its own colours.
const color = (type, mode) => logo.color({logoType: type, logoColorMode: mode, logoColor: '#112233'}, '#fafafa');
assert.equal(color('claude', 'follow'), '#fafafa');
assert.equal(color('claude', 'custom'), '#112233');
assert.equal(color('claude', 'original'), '');
assert.equal(color('gemini', 'original'), '');
assert.equal(color('image', 'original'), '');
// Single-colour marks and text have no colours of their own, so they stay readable.
for (const type of ['apple', 'chatgpt', 'linux', 'text']) assert.equal(color(type, 'original'), '#fafafa');
assert.equal(logo.color(undefined, '#fafafa'), '#fafafa');
assert.equal(logo.color({logoType: 'apple', logoColorMode: 'custom', logoColor: 'nonsense'}, '#fafafa'), '#fafafa');

// The startup screen is black: a logo nobody could see there turns white.
const startup = (type, mode, value) => logo.startupColor({logoType: type, logoColorMode: mode, logoColor: value});
assert.equal(startup('apple', 'follow', '#000000'), '#ffffff');
assert.equal(startup('claude', 'custom', '#d97757'), '#d97757');
assert.equal(startup('claude', 'custom', '#0000ff'), '#0000ff');
assert.equal(startup('claude', 'custom', '#17171a'), '#ffffff');
assert.equal(startup('gemini', 'original', '#fafafa'), '');
console.log('LOGO_CATALOG_OK');
