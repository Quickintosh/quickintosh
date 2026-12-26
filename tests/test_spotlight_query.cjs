// The rows of fixtures/spotlight_rows.json again, from SpotlightQuery.js alone: the desktop is a plain object.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.join(__dirname, '..');
const read = file => fs.readFileSync(path.join(root, file), 'utf8');
const folder = 'shell/src/ui/topbar/statusarea/spotlight/';
const english = JSON.parse(read('shell/src/assets/i18n/en.json'));
const expected = JSON.parse(read('tests/fixtures/spotlight_rows.json'));

function load(file, globals) {
    const names = [...read(folder + file).matchAll(/^(?:function|const|var) (\w+)/gm)].map(match => match[1]);
    const context = vm.createContext(globals);
    return vm.runInContext(read(folder + file).replace(/^\.(?:import|pragma).*$/gm, '') + `\n;({${names}})`, context);
}
const spotlight = {sources: {applications: true, files: true, actions: true, webSearch: true},
    aliases: {calc: '=', search: '?', wall: '~', emoji: ':', sh: '$', todo: '+'}};
const Library = load('Library.js', {});
Library.formatNumber = value => value.toLocaleString('en-US', {maximumFractionDigits: 11});
const globals = {ApplicationSearch: load('ApplicationSearch.js', {}), Library, Calc: load('SpotlightCalc.js', {}),
    EmojiData: load('SpotlightEmojiData.js', {}), Qt: {locale: name => name},
    Services: {EmojiState: JSON.parse(read('shell/src/emoji/catalog.json')),
        I18n: {tr: text => english[text] ?? text, localeName: 'en_US'}, ShellConfig: {options: {spotlight}},
        IconResolver: {fileIconName: name => ({pdf: 'application-pdf', png: 'image-x-generic', mp4: 'video-x-generic'})[name.split('.').pop()] || 'text-x-generic'}}};
const Query = load('SpotlightQuery.js', globals);
const plain = rows => JSON.parse(JSON.stringify(rows.map(row => ({...row, execute: undefined, emojiUrl: undefined, thumb: undefined, launches: row.launches || !!row.execute}))));

// A cold catalog must not poison the cache. Keep both ranked star rows and
// the original presentation selectors even when the catalog is reloaded.
const {EmojiData, Services} = globals;
const items = Services.EmojiState.items;
assert.equal(EmojiData.search([], '').length, 0);
assert.equal(Query.emojis('').length, 40);
assert.deepEqual(Array.from(Query.emojis('etoile').filter(row => row.value === '⭐'), row => row.title), ['star', 'star basic']);
assert.equal(Query.emojis('grinning')[0].value, '😀');
const renamed = items.map(item => item.emoji === '😀' ? {...item, name: 'updated label'} : item);
assert.equal(EmojiData.search(renamed, 'updated label')[0].emoji, '😀');
assert.equal(Query.emojis('updated label').length, 0);
const symbols = new Set(items.map(item => item.emoji.replace(/\uFE0F/g, '')));
for (const [emoji] of EmojiData.shortcuts) assert(symbols.has(emoji.replace(/\uFE0F/g, '')), emoji);

let launched = '';
const names = {terminal: 'Terminal', 'text-editor': 'Text Editor', mail: 'Mail', map: 'Map', chat: 'Chat', film: 'Film', unsorted: 'Unsorted', 'org.quickintosh.QuickGaming': 'QuickGaming'};
const source = {
    applications: Object.entries(names).map(([id, name]) => ({id, name, icon: id, execute() { launched = this.id }})),
    appUsage: {'Text Editor': 2},
    // Which files match is the worker's business; see test_spotlight_worker.py.
    fileIndex: {matches: query => (expected[query]?.rows ?? []).filter(row => row.path).map(row => row.path)},
    actions: [...Query.systemActions(), Query.userAction('Backup Now.sh')],
    wallpapers: ['Blue.jpg', 'Green.jpg'].map(name => Query.wallpaperRow({name, path: '~/Pictures/Wallpapers/' + name, video: false})),
    tasks: [{id: 2, text: 'Water plants', done: false}, {id: 1, text: 'Old', done: true}]
};

for (const [text, answer] of Object.entries(expected)) {
    if (Array.isArray(answer)) continue;  // Asked with other settings; see below.
    const rows = text.startsWith('>') ? Query.commandRows(text, source) : Query.searchRows(text, source);
    assert.deepEqual(plain(rows), plain(answer.rows), text);
    assert.equal(Query.completion(text), answer.hint, text);
    assert.equal(Query.verb(rows[0]), answer.label, text);
}
assert.deepEqual([...Query.searchRows('', source)], []);
Query.searchRows('terminal', source)[0].execute();
assert.equal(launched, 'terminal', 'a row launches the original entry');

// An answer reads only the sources it needs, or it would be rebuilt while the user is choosing.
const only = (...names) => new Proxy({}, {get: (_, name) => { assert(names.includes(name), name + ' was read'); return source[name]; }});
Query.searchRows('m', only('applications', 'appUsage', 'fileIndex', 'actions'));
for (const [text, ...names] of [['>=1'], ['>?a'], ['>:cat'], ['>$ls'], ['>+a'], ['>+', 'tasks'], ['>~', 'wallpapers'], ['>lock', 'actions']])
    Query.commandRows(text, only(...names));

// Settings: other aliases, the first command wins, and sources that are off.
spotlight.aliases = {calc: '#', search: '#', wall: 'pic ', emoji: ':', sh: '$', todo: '+'};
assert.equal(Query.commandRows('>#1+1', source)[0].isCalc, true);
assert.equal(Query.commandRows('>PIC blue', source)[0].title, 'Blue.jpg');
assert.equal(Query.commandRows('>=1+1', source).length, 0);
spotlight.sources = {applications: false, files: false, actions: false, webSearch: false};
assert.equal(Query.searchRows('ma', only()).length, 0);
assert.equal(Query.commandRows('>+', {tasks: []})[0].targetPrefix, '>todo ');

// The first group that names a category takes the application.
const group = (...categories) => Query.appCategory({categories});
assert.equal(group('Office', 'Finance'), 'Finance');
assert.equal(group('AudioVideo', 'Audio'), 'Audio');
assert.equal(group('Utility', 'Accessibility'), english['Accessibilité']);
assert.equal(group(), english['Autres']);
const order = [...Query.appCategories()];
for (const category of ['Chat', 'Email', 'Finance', 'Office', 'Development', 'Graphics', 'Audio', 'Video', 'Game', 'Education', 'Science', 'System', 'Accessibility', 'Utility', 'X'])
    assert(order.includes(group(category)), category);
console.log('Spotlight queries passed');
