from pathlib import Path
import json
import shutil
import sys
root=Path(sys.argv[1]);here=Path(__file__).parent
for name in ['ActivityPage.qml','ActivityRuntime.qml','activity.py']:
    shutil.copy2(here/name,root/'settingsapp'/name)
p=root/'settingsapp/qmldir';p.write_text(p.read_text()+'\nActivityPage ActivityPage.qml\nActivityRuntime ActivityRuntime.qml\n')
p=root/'settingsapp/SettingsRuntime.qml';s=p.read_text();a=s.index(' Timer{\n  interval:10000;');b=s.index('\n IdleMonitor{',a)
s=s[:a]+''' ActivityRuntime{
  enabled:root.enabled;locked:root.locked;workerReady:root.workerReady
  onSample:value=>root.send('activity-sample',value)
 }
'''+s[b:];p.write_text(s)
p=root/'services/SettingsPreferences.qml';s=p.read_text();anchor='property JsonObject activity:JsonObject{\n    property bool enabled:false';assert anchor in s
s=s.replace(anchor,anchor+'''
    property bool paused:false
    property bool recordTitles:false
    property int retentionDays:90
    property int idleSeconds:120
    property var excludedApps:[]
    property var categories:({})''',1);p.write_text(s)
p=root/'settings.qml';s=p.read_text();anchor="source:window.route==='about' ?";assert anchor in s
s=s.replace(anchor,"source:window.route==='activity' ? Quickshell.shellDir+'/settingsapp/ActivityPage.qml':window.route==='about' ?",1);p.write_text(s)
p=root/'settingsapp/backend.py';s=p.read_text();anchor='def query(page, args=None):';assert anchor in s
s=s.replace(anchor,'''def activity_preferences():
    return read_json(PREFERENCES).get('activity', {})


'''+anchor,1)
s=s.replace("    if page == 'main':", "    if page == 'activity-details':\n        from activity import ActivityStore\n        return ActivityStore(STATE).summary(args or {},activity_preferences())\n    if page == 'main':",1)
s=s.replace("    elif name == 'usage-tick':",'''    elif name in {'activity-sample','activity-clear','activity-export','activity-privacy'}:
        from activity import ActivityStore
        store=ActivityStore(STATE);prefs=activity_preferences()
        if name=='activity-sample':return store.sample(args,prefs)
        if name=='activity-clear':return store.clear()
        if name=='activity-export':return store.export(args,prefs)
        return store.privacy(prefs)
    elif name == 'usage-tick':''',1);p.write_text(s)
# Add native-page strings after the existing localization passes.
translations=json.loads((here/'translations.json').read_text())
for lang,strings in translations.items():
    p=root/'assets/i18n'/f'{lang}.json';catalog=json.loads(p.read_text());catalog.update(strings);p.write_text(json.dumps(catalog,ensure_ascii=False,indent=1)+'\n')
