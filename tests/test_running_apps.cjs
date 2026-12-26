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

// Allowlist: only Docker and Claude are shown; VS Code, Brave, Antigravity,
// and Settings are hidden (even when Brave's title mentions Docker/Claude).
const windows = [
    { lastIpcObject: { class: 'com.anthropic.Claude', title: 'Claude', address: '0xabc1' } },
    { lastIpcObject: { class: 'com.microsoft.VSCode', title: 'Visual Studio Code', address: '0xv001' } },
    { lastIpcObject: { class: 'antigravity-app', title: 'Antigravity', address: '0xa001' } },
    { lastIpcObject: { class: 'brave-browser', title: 'Top panel Docker status - Claude - Brave', address: '0xb001' } },
    { lastIpcObject: { class: 'org.quickintosh.Settings', title: 'Settings', address: '0xs001' } },
];
apps = ctx.build([], windows, true, 'user');
assert.deepStrictEqual(Array.from(apps.map(a => a.key)), ['docker', 'claude']);
assert.strictEqual(apps[0].dockerScope, 'user');
assert.strictEqual(apps[0].addresses.length, 0);
assert.deepStrictEqual(Array.from(apps[1].addresses), ['0xabc1']);

// When Claude already has a StatusNotifierItem tray icon, it is deduplicated
// and its tray Open/Quit menu links to the Claude window.
const claudeTray = [{ id: 'Claude_status_icon_1', title: '' }];
apps = ctx.build(claudeTray, windows, true, 'system');
assert.deepStrictEqual(Array.from(apps.map(a => a.key)), ['docker']);

const claudeActions = ctx.buildTrayActions(claudeTray[0], windows);
assert.strictEqual(claudeActions.key, 'claude');
assert.strictEqual(claudeActions.name, 'Claude');
assert.strictEqual(claudeActions.isDocker, false);
assert.deepStrictEqual(Array.from(claudeActions.addresses), ['0xabc1']);

const dockerActions = ctx.buildTrayActions({ id: 'Docker', title: 'Docker Desktop' }, windows);
assert.strictEqual(dockerActions.isDocker, true);

// Address normalization guards against unexpected values.
assert.strictEqual(ctx.normalizeAddress('abc123'), '0xabc123');
assert.strictEqual(ctx.normalizeAddress('0xABC123'), '0xABC123');
assert.strictEqual(ctx.normalizeAddress('not-an-address;rm'), '');

// Live removal when windows close or Docker stops.
apps = ctx.build(claudeTray, [], false, 'system');
assert.strictEqual(apps.length, 0);

// Docker status check must never invoke the docker CLI or fall back to stale socket files.
const checkCmd = Array.from(ctx.dockerCheckCommand());
assert.strictEqual(checkCmd[0], 'sh');
assert.strictEqual(checkCmd[1], '-c');
assert.ok(checkCmd[2].includes('is-active --quiet docker.service'));
assert.ok(!checkCmd[2].includes('-S /run/docker.sock'));
assert.ok(!checkCmd[2].includes('docker.sock'));
assert.ok(!/\bdocker\s+(info|ps|version|stats)\b/.test(checkCmd[2]));

// Docker stop commands must stop both docker.service and docker.socket and handle polkit non-interactively first.
const userStop = Array.from(ctx.dockerStopCommand('user'));
assert.ok(userStop[2].includes('--user stop docker.service docker.socket'));
const sysStop = Array.from(ctx.dockerStopCommand('system'));
assert.ok(sysStop[2].includes('--no-ask-password stop docker.service docker.socket'));
assert.ok(sysStop[2].includes('pkexec'));
assert.ok(sysStop[2].includes('docker.socket'));

// Docker stop error messages handle success, cancel, stderr, and fallback codes.
assert.strictEqual(ctx.dockerStopErrorMessage(0, 'ignored'), '');
assert.strictEqual(ctx.dockerStopErrorMessage(126, 'dismissed'), 'Authentication was cancelled. Docker is still running.');
assert.strictEqual(ctx.dockerStopErrorMessage(1, 'Access denied\n'), 'Access denied');
assert.strictEqual(ctx.dockerStopErrorMessage(2, ''), 'Could not stop Docker (exit 2).');

console.log('PASS RunningAppsModel');
