const assert = require('assert');
const fs = require('fs');
const vm = require('vm');
const path = require('path');

const file = path.join(__dirname, '../shell/src/ui/topbar/statusarea/StatusAreaOrder.js');
const code = fs.readFileSync(file, 'utf8').replace(/^\.pragma library\s*/, '');
const ctx = vm.createContext({ String });
vm.runInContext(code, ctx);

const defaults = Array.from(ctx.defaultOrder());
assert.strictEqual(defaults.length, 12);
assert.ok(defaults.includes('ethernet'));
assert.ok(defaults.includes('notifications'));
assert.ok(defaults.includes('runningApps'));
assert.ok(defaults.includes('battery'));
assert.ok(defaults.includes('ai'));
assert.ok(defaults.includes('clock'));
// Upstream-only indicators without our layout entries stay untouched outside itemOrder.
assert.ok(!defaults.includes('tray'));
assert.ok(!defaults.includes('btDevices'));
assert.ok(!defaults.includes('screenSharing'));
assert.ok(!defaults.includes('stats'));
assert.ok(!defaults.includes('weather'));

// Normalize drops duplicates/unknown items and appends any missing defaults.
const normalized = Array.from(ctx.normalizeOrder(['clock', 'unknown', 'clock', 'ethernet']));
assert.strictEqual(normalized[0], 'clock');
assert.strictEqual(normalized[1], 'ethernet');
assert.strictEqual(normalized.length, defaults.length);
assert.ok(!normalized.includes('unknown'));

// Moving items up/down respects boundaries.
const movedUp = Array.from(ctx.moveItem(defaults, 'ethernet', -1));
assert.strictEqual(movedUp.indexOf('ethernet'), defaults.indexOf('ethernet') - 1);
const clampedTop = Array.from(ctx.moveItem(defaults, defaults[0], -1));
assert.deepStrictEqual(clampedTop, defaults);
const clampedBottom = Array.from(ctx.moveItem(defaults, defaults[defaults.length - 1], 1));
assert.deepStrictEqual(clampedBottom, defaults);

// App order keeps closed apps so reopening preserves saved order.
let saved = Array.from(ctx.mergeAppOrder([], ['docker', 'claude', 'antigravity']));
assert.deepStrictEqual(saved, ['docker', 'claude', 'antigravity']);
// User reorders manually: antigravity first, then claude, then docker.
saved = ['antigravity', 'claude', 'docker'];
// Claude closes -> still preserved in saved order.
const runningNow = [{ key: 'docker' }, { key: 'antigravity' }];
assert.deepStrictEqual(Array.from(ctx.sortApps(runningNow, saved).map(a => a.key)), ['antigravity', 'docker']);
// Claude reopens -> returns to its saved middle slot!
const reopened = [{ key: 'docker' }, { key: 'antigravity' }, { key: 'claude' }];
assert.deepStrictEqual(Array.from(ctx.sortApps(reopened, saved).map(a => a.key)), ['antigravity', 'claude', 'docker']);
// Brand-new app appends after saved ones and is recorded.
saved = Array.from(ctx.mergeAppOrder(saved, ['docker', 'claude', 'spotify']));
assert.deepStrictEqual(saved, ['antigravity', 'claude', 'docker', 'spotify']);

// Reset helper metadata checks.
assert.strictEqual(ctx.toggleKeyFor('ethernet'), 'showEthernet');
assert.strictEqual(ctx.toggleKeyFor('notifications'), 'showNotifications');
assert.strictEqual(ctx.defaultVisibleFor('display'), false);
assert.strictEqual(ctx.defaultVisibleFor('ethernet'), true);

console.log('PASS StatusAreaOrder');
