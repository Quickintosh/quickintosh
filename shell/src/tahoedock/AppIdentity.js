.pragma library
function discordKey(value) {
    const text=String(value || '').toLowerCase();
    const patterns=[['discord-canary','discord[-_. ]?canary'],['discord-ptb','discord[-_. ]?ptb'],['equibop','equibop'],['discord','discord(?:[-_. ]stable)?']];
    for(const pair of patterns)if(new RegExp('(?:^|[/_. -])'+pair[1]+'(?:$|[/_. -])').test(text))return pair[0];
    return '';
}
// A pinned entry stores the command that starts the application, not its identity.
function pinnedKey(entry) {
    const channel=discordKey(entry.cmd) || discordKey(entry.name);
    if(channel)return channel;
    const command=String(entry.cmd || '').toLowerCase();
    if(!command && entry.name==='Settings')return 'settings-app';
    return ({'__settings-app__':'settings-app','__launchpad__':'launchpad','quickintosh-finder':'org.gnome.nautilus',
        'quickintosh-app-store':'io.github.kolunmi.bazaar'})[command] || command;
}
// Old pins keep the launch command. A running Wayland client reports the desktop ID.
function organizerId(value) {
    const id=String(value || '').toLowerCase().split('/').pop().replace(/\.desktop$/, '');
    const match=/^(?:org\.quickintosh\.|quickintosh-)(mail|calendar|reminders|accounts|calculator)$/.exec(id);
    return match ? match[1] : '';
}
function same(a,b) {
    if(!a || !b)return false;
    const leftOrganizer=organizerId(a),rightOrganizer=organizerId(b);
    if(leftOrganizer || rightOrganizer)return leftOrganizer===rightOrganizer;
    // Only Quickintosh Settings aliases share this identity; never substring-match them.
    const settingsAliases=['settings-app','org.quickintosh.settings','__settings-app__'];
    const leftSettings=settingsAliases.includes(String(a).toLowerCase());
    const rightSettings=settingsAliases.includes(String(b).toLowerCase());
    if(leftSettings || rightSettings)return leftSettings && rightSettings;
    const left=discordKey(a),right=discordKey(b);
    if(left || right)return !!left && left===right;
    return a.indexOf(b)>=0 || b.indexOf(a)>=0;
}
