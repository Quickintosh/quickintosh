const fs=require('fs'),vm=require('vm'),assert=require('assert');
const scope={};vm.createContext(scope);
vm.runInContext(fs.readFileSync('modules/quickintosh/layered-icons/IconAliases.js','utf8').replace('.pragma library',''),scope);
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
const service=fs.readFileSync('modules/quickintosh/layered-icons/LayeredIcons.qml','utf8');
const appearance={classicAppsIcon:false};
const classic={'app-store':'/Light/App Store.png',bazaar:'/Light/App Store.png',finder:'/Light/Finder.png'};
const icons={IconAliases:scope,bank:{light:classic,clear:classic},ShellConfig:{options:{appearance}},Quickshell:{shellDir:'/shell'}};
vm.runInNewContext(service.slice(service.indexOf('function lookup('),service.indexOf('function resolve(')),icons);
for(const selected of [false,true,false]){
    appearance.classicAppsIcon=selected;
    for(const key of ['app-store','bazaar','io.github.kolunmi.Bazaar.desktop']){
        assert.equal(icons.lookup('light','',key),selected ? classic.bazaar:'/shell/assets/icons/app-store.png');
        assert.equal(icons.lookup('clear','',key),selected ? classic.bazaar:'');
    }
    for(const key of ['finder','quickintosh-finder','system-file-manager','org.gnome.Nautilus.desktop','nemo']){
        assert.equal(icons.lookup('light','',key),'/shell/assets/icons/finder.png');
        for(const mode of ['dark','clear','tinted'])
            assert.equal(icons.lookup(mode,'image://icon/'+key,''),'/shell/assets/icons/finder-'+mode+'.png');
    }
    assert.equal(icons.lookup('clear','/shell/assets/icons/finder.png',''),'/shell/assets/icons/finder-clear.png');
    assert.equal(icons.lookup('light','','folder'),'');
}
