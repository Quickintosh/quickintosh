const fs=require('fs'),vm=require('vm'),assert=require('assert');
const scope={};vm.createContext(scope);
vm.runInContext(fs.readFileSync('shell/src/layered-icons/IconAliases.js','utf8').replace('.pragma library',''),scope);
const bank={chromium:'chromium-tahoe',anydesk:'anydesk-tahoe',steam:'steam-tahoe','org.gnome.nautilus':'finder-tahoe',settings:'settings-tahoe',nvidia:'nvidia-tahoe'};
assert.equal(scope.lookup(bank,'file:///icons/org.chromium.Chromium.png','org.chromium.Chromium'),'chromium-tahoe');
assert.equal(scope.lookup(bank,'image://icon/chromium-browser',''),'chromium-tahoe');
assert.equal(scope.lookup(bank,'image://icon/com.anydesk.Anydesk',''),'anydesk-tahoe');
assert.equal(scope.lookup(bank,'','com.valvesoftware.Steam.desktop'),'steam-tahoe');
assert.equal(scope.lookup(bank,'','org.gnome.Nautilus'),'finder-tahoe');
assert.equal(scope.lookup(bank,'','com.random.Settings'),'');
assert.equal(scope.lookup(bank,'','org.vinegarhq.Sober'),'');
for(const name of ['GeForceNOW','com.nvidia.geforcenow','com.nvidia.geforcenow.desktop','geforce-now'])
 assert.equal(scope.lookup(bank,'',name),'nvidia-tahoe');
assert.equal(scope.lookup(bank,'file:///icons/com.nvidia.geforcenow.png',''),'nvidia-tahoe');
assert.equal(scope.lookup(bank,'','com.nvidia.UnrelatedApp'),'');
console.log('13 ICON_ALIAS_CASES_OK');

// Exercise the same lookup as the compiled service with both user choices.
const service=fs.readFileSync('shell/src/services/LayeredIcons.qml','utf8');
const appearance={classicAppsIcon:false};
const classic={'app-store':'/Light/App Store.png',bazaar:'/Light/App Store.png',finder:'/Light/Finder.png'};
const icons={IconAliases:scope,bank:{light:classic,dark:classic,clear:classic},ShellConfig:{options:{appearance}},Quickshell:{shellDir:'/shell'}};
vm.runInNewContext(service.slice(service.indexOf('function lookup('),service.indexOf('function resolve(')),icons);
for(const selected of [false,true,false]){
    // Old settings must never select a bundled classic mark.
    appearance.classicAppsIcon=true;
    icons.customStore=selected ? '/home/test/.config/quickintosh/logo/0123456789abcdef.png' : '';
    for(const key of ['app-store','bazaar','io.github.kolunmi.Bazaar.desktop']){
        assert.equal(icons.lookup('light','',key),icons.customStore || '/shell/assets/icons/app-store.png');
        assert.equal(icons.lookup('clear','',key),icons.customStore || '/shell/assets/icons/app-store-clear.png');
    }
    for(const key of ['app-store','bazaar','io.github.kolunmi.Bazaar.desktop','quickintosh-app-store','app-store-classic']){
        for(const mode of ['light','dark','clear','tinted']){
            const file='/shell/assets/icons/app-store'+(mode==='light' ? '' : '-'+mode)+'.png';
            const bankMode=mode==='tinted' ? 'clear' : mode;
            const expected=icons.customStore || file;
            assert.equal(icons.lookup(bankMode,'image://icon/'+key,'',mode),expected);
            assert.equal(icons.lookup(bankMode,'file:///shell/assets/icons/app-store-dark.png','',mode),expected);
        }
    }
    for(const key of ['finder','quickintosh-finder','system-file-manager','org.gnome.Nautilus.desktop','nemo']){
        assert.equal(icons.lookup('light','',key),'/shell/assets/icons/finder.png');
        assert.equal(icons.lookup('dark','image://icon/'+key,''),'/shell/assets/icons/finder-dark.png');
    }
    for(const source of ['finder.png','finder-dark.png','finder-tinted.png','finder-clear.png']){
        assert.equal(icons.lookup('clear','/shell/assets/icons/'+source,''),'/shell/assets/icons/finder-material.png');
        assert.equal(icons.lookup('clear','/shell/assets/icons/'+source,'','tinted'),'/shell/assets/icons/finder-tinted.png');
    }
    assert.equal(icons.lookup('light','','folder'),'');
}

// Stale absolute paths in saved pins must not outrank the current application ID.
for(const key of ['mail','reminders','calendar','accounts','calculator']){
    const table={mail:'Mail.png',reminders:'Reminders.png',calendar:'Tue-1.png',
        'online-account':'Account.png',calculator:'Calculator.png'};
    icons.bank={light:table,dark:table,clear:table};
    for(const id of ['org.quickintosh.'+key+'.desktop','quickintosh-'+key]){
        assert.equal(scope.organizer(id),key);
        for(const mode of ['light','dark','clear']){
            const expected=key==='calendar'?'/shell/assets/organizer/quickintosh-calendar.png':
                table[key==='accounts'?'online-account':key];
            assert.equal(icons.lookup(mode,'file:///old/icons/review/list.png',id),expected);
        }
    }
}
assert.equal(scope.organizer('list.png'),'');
assert.equal(scope.organizer('com.other.Mail'),'');
