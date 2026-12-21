"""Resolve window identities only against installed, visible desktop applications."""
import configparser
import json
import re
import tempfile
import os
from pathlib import Path
import shlex
import shutil
import time
from app_identity import discord_key


def identity(value):
    value=str(value or '').strip().casefold()
    return value[:-8] if value.endswith('.desktop') else value


class AppCatalog:
    def __init__(self, roots=None):
        home=Path.home()
        defaults=[Path(os.environ.get('XDG_DATA_HOME',home/'.local/share'))]
        defaults += [Path(p) for p in os.environ.get('XDG_DATA_DIRS','/usr/local/share:/usr/share').split(':') if p]
        defaults += [home/'.nix-profile/share', Path('/run/current-system/sw/share'),
                     home/'.local/share/flatpak/exports/share', Path('/var/lib/flatpak/exports/share')]
        self.roots=list(dict.fromkeys(Path(p)/'applications' for p in (roots if roots is not None else defaults)))
        self.system_catalog=roots is None
        self.aliases={};self.signature=None;self.updated=-100;self.entry_cache={};self.steam_cache={}
        self.steam_local={}

    def refresh(self):
        signature=[]
        for root in self.roots:
            try:signature.append((str(root),str(root.resolve()),root.stat().st_mtime_ns,root.stat().st_ino))
            except OSError:signature.append((str(root),None))
        if signature==self.signature and time.monotonic()-self.updated<60:return
        self.signature=signature;self.updated=time.monotonic();aliases={};seen=set();entry_cache={}
        for root in self.roots:
            if not root.is_dir():continue
            for path in sorted(root.rglob('*.desktop')):
                desktop_id=str(path.relative_to(root)).replace(os.sep,'-')
                if desktop_id in seen:continue
                seen.add(desktop_id)
                try:
                    info=path.stat();fingerprint=(str(path.resolve()),info.st_mtime_ns,info.st_size,info.st_ino)
                    cached=self.entry_cache.get(str(path))
                    if cached and cached[0]==fingerprint:entry=cached[1]
                    else:
                        parser=configparser.ConfigParser(interpolation=None,strict=False)
                        parser.read(path,encoding='utf-8');entry=parser['Desktop Entry']
                    entry_cache[str(path)]=(fingerprint,entry)
                    if entry.get('Type')!='Application' or entry.getboolean('Hidden',False) or entry.getboolean('NoDisplay',False):continue
                    command=shlex.split(entry.get('Exec',''))
                    if not command:continue
                    executable=command[0]
                    if Path(executable).name=='env':
                        rest=[part for part in command[1:] if not part.startswith('-') and '=' not in part]
                        if not rest:continue
                        executable=rest[0]
                    check=entry.get('TryExec',executable)
                    if not shutil.which(check):continue
                    key=desktop_id[:-8]
                    app={'key':key,'desktopId':desktop_id,'name':entry.get('Name',key),'icon':entry.get('Icon',''),'categories':[value for value in entry.get('Categories','').split(';') if value]}
                    launch=' '.join(command)
                    ids=re.findall(r'(?:steam://(?:rungameid|run)/|(?:^|\s)-applaunch\s+)(\d+)',launch)
                    app['_launch_aliases']=['steam_app_'+appid for appid in ids]
                    if identity(key)=='org.gnome.nautilus':app['name']='Finder'
                    names=[key,entry.get('StartupWMClass',''),entry.get('X-Flatpak','')]
                    if Path(executable).name not in {'flatpak','env','bwrap','mullvad-exclude'}:names.append(Path(executable).name)
                    channel=discord_key(Path(executable).name+' '+entry.get('Name','')+' '+key)
                    if channel:names.append(channel)
                    for name in names:
                        # Canary/PTB often advertise the generic WMClass
                        # 'discord'. That alias belongs only to Stable.
                        if channel and channel!='discord' and identity(name)=='discord':continue
                        if name:aliases.setdefault(identity(name),app)
                except (OSError,ValueError,configparser.Error):continue
        self._steam(aliases)
        if self.system_catalog:
            own={'org.quickshell':('Quickintosh','preferences-system'),'org.quickintosh.settings':('Settings','preferences-system'),'org.quickintosh.activitymonitor':('Activity Monitor','utilities-system-monitor'),'org.quickintosh.calculator':('Calculator','accessories-calculator'),'org.quickintosh.quicklook':('Quick Look','document-preview'),'org.quickintosh.intelligence':('Inteligence','preferences-system')}
            for key,(name,icon) in own.items():aliases.setdefault(key,{'key':key,'desktopId':key+'.desktop','name':name,'icon':icon})
            # Shell popouts (e.g. Floating Player) inherit org.quickshell, not
            # Settings' explicit app ID. They are utilities, not launchable apps.
            for key in ['org.quickshell','org.quickintosh.quicklook','org.quickintosh.intelligence']:
                aliases[key]['utility']=True
            for app in aliases.values():
                icon=app.get('icon','')
                if icon.startswith('steam_icon_'):
                    for size in ['256x256','128x128','64x64','48x48','32x32','16x16']:
                        path=Path.home()/'.local/share/icons/hicolor'/size/'apps'/(icon+'.png')
                        if path.is_file():app['icon']=str(path);break
        self.aliases=aliases;self.entry_cache=entry_cache
        if self.system_catalog:self._publish()

    def _steam(self, aliases):
        # Steam window classes are protocol identities, never display names.
        for app in list(aliases.values()):
            for value in app.pop('_launch_aliases',[]):aliases.setdefault(value,app)
        if not self.system_catalog:return
        home=Path.home()
        roots=[home/'.local/share/Steam',home/'.steam/steam',home/'.var/app/com.valvesoftware.Steam/data/Steam']
        self.steam_local={}
        cache={}
        origins={}
        for index,base in enumerate(roots):
            source='flatpak' if index==2 else 'native'
            origins.setdefault(base,set()).add(source)
            try:
                manifest=base/'steamapps/libraryfolders.vdf'
                if not manifest.is_file() or manifest.stat().st_size>4194304:continue
                for value in re.findall(r'"path"\s+"([^"\n\x00]+)"',manifest.read_text(encoding='utf-8')):
                    library=Path(value.replace('\\\\','\\'))
                    if library.is_absolute():origins.setdefault(library,set()).add(source)
            except (OSError,ValueError):pass
        for base,sources in origins.items():
            for path in (base/'steamapps').glob('appmanifest_*.acf'):
                try:
                    info=path.stat();token=(str(path),info.st_mtime_ns,info.st_size)
                    if info.st_size>4194304 or not path.is_file():continue
                    fields=self.steam_cache.get(token)
                    if fields is None:
                        fields={}
                        for key,value in re.findall(r'"(appid|name|StateFlags|installdir|LastPlayed|buildid)"\s+"([^"\n\x00]+)"',
                                                    path.read_text(encoding='utf-8'),re.I):
                            fields.setdefault(key.lower(),value)
                    cache[token]=fields
                    appid=fields.get('appid','')
                    if (not re.fullmatch('[0-9]{1,10}',appid) or path.name!='appmanifest_'+appid+'.acf'
                            or not fields.get('name')):continue
                    local=self.steam_local.setdefault(appid,dict(installed=False,methods=set(),recent=0))
                    flags=fields.get('stateflags','')
                    folder=fields.get('installdir','')
                    if (re.fullmatch('[0-9]{1,10}',flags) and int(flags)&4 and folder not in ('','.','..')
                            and Path(folder).name==folder and (path.parent/'common'/folder).is_dir()):
                        local['installed']=True
                        local['methods'].update(sources)
                        local.setdefault('installation',str(path.parent/'common'/folder))
                        if re.fullmatch('[0-9]{1,20}',fields.get('buildid','')):
                            local.setdefault('build',fields['buildid'])
                    last=fields.get('lastplayed','')
                    if re.fullmatch('[0-9]{1,10}',last) and int(last)<=time.time():
                        local['recent']=max(local['recent'],int(last))
                    key='steam_app_'+appid
                    if key in aliases:continue
                    app={'key':key,'desktopId':key+'.desktop','name':fields['name'],
                         'categories':['Game'],'icon':'steam_icon_'+appid}
                    aliases[key]=app
                except (OSError,ValueError):continue

        self.steam_cache=cache
        # Desktop launchers may outlive the local ACF or use a remote library.
        # Steam stores the square artwork by SHA-1 alongside rectangular covers.
        for key,app in aliases.items():
            match=re.fullmatch(r'steam_app_(\d+)',key)
            if not match:continue
            appid=match[1]
            if app.get('icon') not in ('',None,'steam','steam_icon_'+appid):continue
            icons=[home/'.local/share/icons/hicolor'/size/'apps'/('steam_icon_'+appid+'.png')
                   for size in ('256x256','128x128','64x64')]
            for steam in roots:
                cache=steam/'appcache/librarycache'
                icons.extend(cache/(appid+'_icon.'+ext) for ext in ['png','jpg','ico'])
                icons.extend(i for i in (cache/appid).glob('*')
                             if re.fullmatch(r'(?:[a-fA-F0-9]{40}|.*icon.*)\.(jpg|png|ico)',i.name))
            app['icon']=next((str(i) for i in icons if i.is_file()),'steam_icon_'+appid)

    def resolve(self, *values):
        self.refresh()
        for value in values:
            app=self.aliases.get(identity(value))
            if app:return app
        return {}

    def _publish(self):
        # Shared by the shell and separate Settings process. No credentials.
        state=Path(os.environ.get('XDG_STATE_HOME',Path.home()/'.local/state'))/'quickintosh'
        try:
            state.mkdir(parents=True,exist_ok=True)
            path=state/'app-identities.json'
            payload=json.dumps(self.aliases,ensure_ascii=False,sort_keys=True)
            if path.exists() and path.read_text()==payload:return
            fd,temp=tempfile.mkstemp(prefix='.identities-',dir=state)
            try:
                with os.fdopen(fd,'w') as stream:stream.write(payload)
                os.replace(temp,path)
            finally:Path(temp).unlink(missing_ok=True)
        except OSError:pass

    def sanitize(self, rows):
        self.refresh();result=[];seen=set()
        if not isinstance(rows,list):return result
        for row in rows:
            if not isinstance(row,dict):continue
            app=self.aliases.get(identity(row.get('desktopId') or row.get('key')))
            if not app or app.get('utility') or app['desktopId'] in seen:continue
            seen.add(app['desktopId'])
            key=str(row.get('key') or app['key'])
            if self.aliases.get(identity(key),{}).get('desktopId')!=app['desktopId']:key=app['key']
            result.append(dict(app,key=key,icon=app['icon'] or row.get('icon','')))
        return result
