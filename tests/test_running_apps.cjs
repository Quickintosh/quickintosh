const assert = require('assert');
const fs = require('fs');
const vm = require('vm');
const path = require('path');

const file = path.join(__dirname, '../shell/src/ui/topbar/statusarea/systemtray/RunningAppsModel.js');
const code = fs.readFileSync(file, 'utf8').replace(/^\.pragma library\s*/, '');
const ctx = vm.createContext({ Set, Map, RegExp, String, JSON });
vm.runInContext(code, ctx);

// Docker appears when active and has no tray icon.
let apps = ctx.build([], [], true, 'system');
assert.strictEqual(apps.length, 1);
assert.strictEqual(apps[0].key, 'docker');
assert.strictEqual(apps[0].isDocker, true);
assert.strictEqual(apps[0].dockerScope, 'system');

// Docker is deduplicated when a Docker tray item is already present.
apps = ctx.build([{ id: 'docker-desktop', title: 'Docker Desktop' }], [], true, 'system');
assert.strictEqual(apps.length, 0);

// Windowed apps without tray icons (Claude, Antigravity) are grouped and shown.
// A browser tab whose title mentions "Docker" must stay its own browser entry.
const windows = [
    { lastIpcObject: { class: 'Claude', title: 'Claude', address: '0xabc1' } },
    { lastIpcObject: { class: 'Claude', title: 'Claude - Notes', address: '0xabc2' } },
    { lastIpcObject: { class: 'antigravity', title: 'Antigravity', address: 'def3' } },
    { lastIpcObject: { class: 'brave-browser', title: 'Top panel Docker status - Claude - Brave', address: '0xb001' } },
    { lastIpcObject: { class: 'discord', title: 'Discord', address: '0x999' } },
];
const tray = [{ id: 'discord', title: 'Discord' }];
apps = ctx.build(tray, windows, true, 'user');
assert.deepStrictEqual(Array.from(apps.map(a => a.key)), ['docker', 'claude', 'antigravity', 'brave-browser']);
assert.strictEqual(apps[0].dockerScope, 'user');
assert.strictEqual(apps[0].addresses.length, 0);
assert.deepStrictEqual(Array.from(apps[1].addresses), ['0xabc1', '0xabc2']);
assert.deepStrictEqual(Array.from(apps[2].addresses), ['def3']);
assert.deepStrictEqual(Array.from(apps[3].addresses), ['0xb001']);

// Tray action builder links matching windows and detects Docker.
const discordActions = ctx.buildTrayActions({ id: 'discord', title: 'Discord' }, windows);
assert.strictEqual(discordActions.isDocker, false);
assert.deepStrictEqual(Array.from(discordActions.addresses), ['0x999']);

const dockerActions = ctx.buildTrayActions({ id: 'Docker', title: 'Docker Desktop' }, windows);
assert.strictEqual(dockerActions.isDocker, true);

// Address normalization guards against unexpected values.
assert.strictEqual(ctx.normalizeAddress('abc123'), '0xabc123');
assert.strictEqual(ctx.normalizeAddress('0xABC123'), '0xABC123');
assert.strictEqual(ctx.normalizeAddress('not-an-address;rm'), '');

// Live removal when windows close or Docker stops.
apps = ctx.build(tray, [], false, 'system');
assert.strictEqual(apps.length, 0);

console.log('PASS RunningAppsModel');
