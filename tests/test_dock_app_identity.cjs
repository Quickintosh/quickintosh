const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

// Execute the actual QML library, removing only its QML-specific pragma.
const source = fs.readFileSync(path.join(__dirname, '../shell/src/tahoedock/AppIdentity.js'), 'utf8');
const identity = vm.createContext({});
vm.runInContext(source.replace(/^\.pragma library\r?\n/, ''), identity);
const { same, pinnedKey } = identity;

const aliases = ['settings-app', 'org.quickintosh.settings', '__settings-app__'];
for (const a of aliases.flatMap(id => [id, id.toUpperCase()])) {
    for (const b of aliases.flatMap(id => [id, id.toUpperCase()])) {
        assert.equal(same(a, b), true, `${a} should match ${b}`);
    }
    for (const other of ['settings', 'Settings', 'org.gnome.Settings', 'gtk-settings',
        'nwg-look', 'org.example.settings', 'settings-app-helper',
        'org.quickintosh.settings.extra', 'prefix__settings-app__', 'app', '']) {
        assert.equal(same(a, other), false, `${a} must not match ${other}`);
        assert.equal(same(other, a), false, `${other} must not match ${a}`);
    }
}

// A running/recent Settings entry must be excluded when Settings is pinned.
for (const pinned of ['settings-app', '__settings-app__']) {
    const recent = ['org.quickintosh.settings', 'org.gnome.Settings', 'nwg-look'];
    assert.deepEqual(recent.filter(id => !same(id, pinned)), ['org.gnome.Settings', 'nwg-look']);
}

for (const app of ['Mail', 'Calendar', 'Reminders', 'Accounts', 'Calculator']) {
    const command = 'quickintosh-' + app.toLowerCase();
    const id = 'org.quickintosh.' + app;
    assert.equal(same(pinnedKey({cmd: command}), id), true);
    assert.equal(same(id + '.desktop', '/usr/bin/' + command), true);
    assert.equal(same(id, app.toLowerCase()), false);
    assert.equal(same(id, command + '-helper'), false);
}
const channels = ['discord', 'discord-canary', 'discord-ptb', 'equibop'];
for (const a of channels) {
    for (const b of channels) assert.equal(same(a, b), a === b);
}
assert.equal(same('.Discord-wrapped', 'discord'), true);
assert.equal(same('com.discordapp.DiscordCanary', 'discord-canary'), true);
assert.equal(same('Discord', 'discord-ptb'), false);
assert.equal(same('org.example.Editor', 'Editor'), true);
assert.equal(same('org.example.Editor', 'editor'), false);
assert.equal(same('', ''), false);
assert.equal(same(null, 'settings-app'), false);
for (const [entry, key] of [
    [{ cmd: 'quickintosh-finder', name: 'Finder' }, 'org.gnome.nautilus'],
    [{ cmd: 'Quickintosh-App-Store' }, 'io.github.kolunmi.bazaar'],
    [{ cmd: '__launchpad__', name: 'Launchpad' }, 'launchpad'],
    [{ cmd: '__settings-app__' }, 'settings-app'],
    [{ cmd: '', name: 'Settings' }, 'settings-app'],
    [{ cmd: '/usr/bin/discord-ptb --start' }, 'discord-ptb'],
    [{ cmd: 'app', name: 'Discord Canary' }, 'discord-canary'],
    [{ cmd: 'Kitty' }, 'kitty'],
    [{ name: 'Unknown' }, ''],
]) assert.equal(pinnedKey(entry), key, JSON.stringify(entry));
console.log('Dock app identity: all assertions passed');
