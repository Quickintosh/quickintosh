from pathlib import Path
import shutil,sys
r=Path(sys.argv[1]);here=Path(__file__).parent
shutil.copyfile(here/'AppRegistry.qml',r/'services/AppRegistry.qml')
p=r/'services/qmldir';p.write_text(p.read_text()+'\nsingleton AppRegistry AppRegistry.qml\n')
p=r/'tahoedock/DockIcons.qml';s=p.read_text().replace('DesktopEntries.heuristicLookup(id)','AppRegistry.lookup(id)')
s=s.replace(' function byName(name){', " function byName(name){\n  if(name && (name.startsWith('/') || name.startsWith('file://')))return name.startsWith('/') ? 'file://'+name:name")
p.chmod(0o644);p.write_text(s)
p=r/'ui/topbar/menubar/activewindows/ActiveWindow.qml';s=p.read_text();a='    function formatName(winClass, winTitle) {';assert a in s
s=s.replace(a,a+'\n        const entry=AppRegistry.lookup(winClass);if(entry?.name)return entry.name',1);p.chmod(0o644);p.write_text(s)
# Remember arguments for periodic refresh. Previously refresh() replayed a
# selected app/week report with {}, replacing it with another scope's data.
p=r/'services/SettingsState.qml';s=p.read_text().replace(' property var requests:({})',' property var requests:({})\n property var queryArguments:({})')
a='function query(name,force,args){if(args)force=true;';assert a in s
s=s.replace(a,'function query(name,force,args){if(args){queryArguments[name]=args;force=true}else args=queryArguments[name];')
p.chmod(0o644);p.write_text(s)
# Backend metadata does not depend on lazy DesktopEntries initialization in
# another QML engine. Use the same catalog as the Dock and global menu.
p=r/'settingsapp/backend.py';s=p.read_text();a="        return ActivityStore(STATE).summary(args or {},activity_preferences())";assert a in s
s=s.replace(a,"""        sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'tahoedock'))
        from app_catalog import AppCatalog
        if not hasattr(query,'activityCatalog'):query.activityCatalog=AppCatalog()
        catalog=query.activityCatalog;catalog.refresh()
        request=args or {};store=ActivityStore(STATE);prefs=activity_preferences()
        report=store.summary(request,prefs,catalog)
        periods=[report]
        if request.get('includePeriods'):
            periods += [store.summary(dict(request,days=days),prefs,catalog) for days in (1,7,30) if days!=len(report['days'])]
        for period in periods:
            for row in period['apps']:
                identity=catalog.resolve(row['app'])
                row.update(name=identity.get('name',row['app']),icon=identity.get('icon',''))
        if len(periods)>1:report['periodReports']=[period for period in periods if period is not report]
        return report""");p.chmod(0o644);p.write_text(s)

p=r/'ui/dock/Dock.qml';s=p.read_text();anchor='                var c = data[i]';assert anchor in s
s=s.replace(anchor,anchor+'\n                if(AppRegistry.lookup(c.class || c.initialClass)?.utility)continue',1)
p.chmod(0o644);p.write_text(s)
