"""Installed app inventory and explicit, scoped uninstall operations."""
from pathlib import Path
import configparser,json,subprocess,shutil,os,re,time

class AppOperations:
    def capabilities(self):
        local=bool(shutil.which('localsend'))
        if not local and shutil.which('flatpak'):
            local=subprocess.run(['flatpak','info','--show-ref','org.localsend.localsend_app'],capture_output=True,timeout=10).returncode==0
        return {'kdeconnect':bool(shutil.which('kdeconnect-cli')),'share':local or bool(shutil.which('kdeconnect-cli')),'video':bool(shutil.which('ffmpeg')),'pdf':True,'background':True}
    def applications(self,event=None):
        rows=[]
        if shutil.which('flatpak'):
            result=subprocess.run(['flatpak','list','--app','--columns=application,name,size,installation'],capture_output=True,text=True,timeout=20)
            for line in result.stdout.splitlines():
                fields=line.split('\t')
                if len(fields)<4:continue
                app,name,size,installation=fields[:4]
                rows.append(dict(id=app,name=name,size=size,kind='flatpak',scope=installation,removable=installation=='user',icon=app))
        folder=Path.home()/'.local/share/applications'
        for p in sorted(folder.glob('*.desktop')):
            if p.is_symlink():continue
            try:
                config=configparser.ConfigParser(interpolation=None);config.read(p);entry=config['Desktop Entry']
                if entry.get('NoDisplay','false')=='true':continue
                command=entry.get('Exec','');kind='shortcut';target=''
                # AppImages have a single, explicit absolute executable; do not parse a shell.
                import shlex
                argv=shlex.split(command)
                if argv and Path(argv[0]).is_absolute() and argv[0].lower().endswith('.appimage'):
                    image=Path(argv[0]);allowed=[Path.home()/'Applications',Path.home()/'.local/bin']
                    if image.is_file() and not image.is_symlink() and any(image.is_relative_to(a) for a in allowed):kind='appimage';target=str(image)
                rows.append(dict(id=str(p),name=entry.get('Name',p.stem),size='',kind=kind,target=target,scope='user',removable=True,icon=entry.get('Icon','application-x-executable')))
            except (OSError,ValueError,KeyError,configparser.Error):continue
        seen={r['id'] for r in rows}
        for folder in [Path('/run/current-system/sw/share/applications'),Path.home()/'.nix-profile/share/applications']:
            for p in sorted(folder.glob('*.desktop')):
                if p.stem in seen:continue
                try:
                    config=configparser.ConfigParser(interpolation=None);config.read(p);entry=config['Desktop Entry']
                    if entry.get('NoDisplay','false')=='true' or entry.get('Hidden','false')=='true':continue
                    rows.append(dict(id=p.stem,name=entry.get('Name',p.stem),size='',kind='NixOS',scope='system',removable=False,icon=entry.get('Icon','application-x-executable')));seen.add(p.stem)
                except (OSError,ValueError,KeyError,configparser.Error):continue
        rows.sort(key=lambda r:r['name'].casefold())
        result=dict(type='applications',items=rows)
        if event and event.get('path'):
            path=self.path(str(event['path']))
            match=next((r for r in rows if r['id']==str(path) or r.get('target')==str(path) or path.suffix=='.desktop' and r['id']==path.stem),None)
            if match:result['suggested']=match['id']
        return result
    def app_data_candidates(self,row):
        home=Path.home().resolve()
        candidates=[]
        if row.get('kind')=='flatpak':
            key=row.get('id','')
            if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{2,160}',key):
                candidates=[home/'.var/app'/key]
        elif row.get('kind') in ('shortcut','appimage'):
            # Match the full reverse-DNS desktop ID; never guess from display
            # names or executable substrings that may belong to other apps.
            launcher=Path(row.get('id',''))
            key=launcher.stem
            if launcher.parent!=home/'.local/share/applications' or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*(?:\.[A-Za-z0-9_-]+){2,}',key):return []
            for variable,default in [('XDG_CONFIG_HOME',home/'.config'),('XDG_DATA_HOME',home/'.local/share'),('XDG_CACHE_HOME',home/'.cache'),('XDG_STATE_HOME',home/'.local/state')]:
                root=Path(os.environ.get(variable,str(default)))
                if root.is_absolute() and root.is_relative_to(home) and root!=home:
                    candidates.append(root/key)
                    if variable=='XDG_CONFIG_HOME':candidates.append(root/(key+'.conf'))
        result=[]
        for path in candidates:
            if not path.exists() or not path.is_relative_to(home):continue
            if any(part.is_symlink() for part in [path,*path.parents] if part.is_relative_to(home)):continue
            if path.is_dir() or path.is_file():result.append(path)
        return result
    def application_data(self,event):
        row=next((r for r in self.applications()['items'] if r['id']==event.get('id')),None)
        if not row or not row['removable']:raise ValueError('Choose a user-managed application')
        candidates=[];skipped=0
        for path in self.app_data_candidates(row):
            try:snapshot=self.cleanup_snapshot(path,time.monotonic()+2)
            except (OSError,ValueError):skipped+=1;continue
            candidates.append(dict(path=str(path),**snapshot))
        result=dict(type='applicationData',id=row['id'],items=candidates,skipped=skipped,created=time.time())
        import tempfile
        fd,temporary=tempfile.mkstemp(dir=self.root,prefix='.app-review-')
        try:
            with os.fdopen(fd,'w') as stream:json.dump(result,stream)
            Path(temporary).replace(self.root/'application-review.json')
        finally:Path(temporary).unlink(missing_ok=True)
        return result
    def uninstall(self,event):
        key=event.get('id');row=next((r for r in self.applications()['items'] if r['id']==key),None)
        if not row or not row['removable']:raise ValueError('Manage this application in system settings')
        if event.get('confirmed') is not True:raise ValueError('Confirm the selected application before uninstalling')
        data=[]
        if event.get('removeData') is True:
            try:review=json.loads((self.root/'application-review.json').read_text())
            except (OSError,ValueError):raise ValueError('Review application data before removing it')
            if review.get('id')!=key or not 0<=time.time()-review.get('created',0)<=900:raise ValueError('Review application data again')
            current={str(path):path for path in self.app_data_candidates(row)}
            for item in review['items']:
                path=current.get(item['path'])
                if path is None or self.cleanup_snapshot(path,time.monotonic()+2)['revision']!=item['revision']:raise ValueError('Application data changed; review again')
                data.append(path)
            # Locations appearing after review are deliberately preserved.

        if row['kind']=='flatpak':
            subprocess.run(['flatpak','uninstall','--user','--noninteractive','--assumeyes',row['id']],capture_output=True,text=True,check=True,timeout=300)
        else:
            # Trash rather than permanently delete AppImages and local launchers.
            files=[row['id']]+([row['target']] if row['kind']=='appimage' else [])
            subprocess.run(['gio','trash','--',*files],capture_output=True,text=True,check=True,timeout=20)
        if data:subprocess.run(['gio','trash','--',*[str(path) for path in data]],capture_output=True,text=True,check=True,timeout=30)
        return self.applications()
    def sharing(self,event):
        paths=self.managed(event.get('paths',[]))
        provider=event.get('provider','auto')
        if provider not in ('auto','kdeconnect','localsend'):raise ValueError('Unknown sharing provider')
        if provider!='localsend' and shutil.which('kdeconnect-cli'):
            result=subprocess.run(['kdeconnect-cli','--list-available','--id-only'],capture_output=True,text=True,check=True,timeout=10)
            devices=[line.strip() for line in result.stdout.splitlines() if re.fullmatch(r'[A-Za-z0-9_-]+',line.strip())]
            device=event.get('device')
            if device and device not in devices:raise ValueError('Choose a paired and reachable device')
            if not device and len(devices)==1:device=devices[0]
            if device:
                for path in paths:subprocess.run(['kdeconnect-cli','--device',device,'--share',str(path)],capture_output=True,text=True,check=True,timeout=20)
                return dict(type='shared',count=len(paths),provider='kdeconnect')
            if devices or provider=='kdeconnect':raise ValueError('Select a paired reachable device explicitly before sharing')
        if shutil.which('localsend'):
            subprocess.Popen(['localsend',*[str(p) for p in paths]],start_new_session=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        elif shutil.which('flatpak') and subprocess.run(['flatpak','info','--show-ref','org.localsend.localsend_app'],capture_output=True,timeout=10).returncode==0:
            subprocess.Popen(['flatpak','run','org.localsend.localsend_app',*[str(p) for p in paths]],start_new_session=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        else:raise ValueError('Pair a reachable KDE Connect device or install LocalSend')
        return dict(type='shared',count=len(paths),provider='localsend')
