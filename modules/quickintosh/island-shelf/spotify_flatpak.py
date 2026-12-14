"""Per-user Spotify queue companion; original Flatpak and credentials stay intact."""
from pathlib import Path
import argparse,configparser,fcntl,hashlib,json,os,shutil,subprocess,sys,tempfile
from install_spotify_bridge import install

APP='com.spotify.Client'
SPICETIFY='@SPICETIFY@'

def run(args,**kwargs):
 return subprocess.run([str(a) for a in args],check=True,text=True,capture_output=True,timeout=120,**kwargs)

def running_copy(target):
 for proc in Path('/proc').iterdir():
  if not proc.name.isdigit():continue
  try:
   if os.readlink(proc/'exe')==str(target/'spotify'):return True
  except OSError:pass
 return False

def portable_data(home):
 return Path(home)/'.var/app'/APP/'data/quickintosh-portable-queue'

def remove_portable(home):
 data=portable_data(home)
 cli=Path(home)/'.local/share/quickintosh/integrations/spicetify'
 if data.is_symlink() or cli.is_symlink():raise ValueError('Unexpected integration link')
 if data.exists():
  marker=data/'.quickintosh-portable'
  if not marker.is_file() or marker.read_text()!='1':raise ValueError('Unmanaged integration directory')
  with (data/'install.lock').open('a') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   if running_copy(data/'spotify'):raise ValueError('Quit the Quickintosh Spotify copy before removing it')
   shutil.rmtree(data)
 if cli.exists():
  from optional_spicetify import VERSION
  with (cli/'install.lock').open('a') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   build=cli/VERSION
   if (build/'spicetify').is_file() and (build/'jsHelper').is_dir():shutil.rmtree(build)

def prepare(home,spicetify=SPICETIFY,flatpak='/usr/bin/flatpak',location=None):
 home=Path(home)
 location=Path(location or run([flatpak,'info','--show-location',APP]).stdout.strip()).resolve(strict=True)
 original=location/'files/extra/share/spotify'
 if not (original/'Apps/xpui.spa').is_file():raise ValueError('Unsupported Spotify Flatpak layout')
 state=home/'.local/state/quickintosh/island-shelf';state.mkdir(parents=True,exist_ok=True,mode=0o700)
 if spicetify=='on-demand':
  data=portable_data(home)
  if not data.exists():
   data.mkdir(parents=True,mode=0o700)
   (data/'.quickintosh-portable').write_text('1')
  if data.is_symlink() or (data/'.quickintosh-portable').read_text()!='1':raise ValueError('Unmanaged integration directory')
 else:
  data=home/'.var/app'/APP/'data/quickintosh-queue';data.mkdir(parents=True,exist_ok=True,mode=0o700)
 target=data/'spotify';config=data/'spicetify';config.mkdir(exist_ok=True,mode=0o700)
 prefs=home/'.var/app'/APP/'config/spotify/prefs'
 if not prefs.is_file():raise ValueError('Open Spotify once before enabling Playing Next')
 if spicetify=='on-demand':
  from optional_spicetify import ensure
  spicetify=ensure(home)
 template=Path(__file__).with_name('quickintosh-queue.js').read_bytes()
 stamp={'schema':2,'deployment':str(location),'extension':hashlib.sha256(template).hexdigest(),'spicetify':str(spicetify)}
 manifest=data/'installed.json'
 with (data/'install.lock').open('w') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  try:current=json.loads(manifest.read_text())
  except (OSError,ValueError):current={}
  # Updating only the companion never needs another CEF/web-app extraction.
  extension=target/'Apps/xpui/extensions/quickintosh-queue.js'
  if current and current.get('extension')!=stamp['extension'] and all(current.get(k)==stamp[k] for k in ('schema','deployment','spicetify')) and extension.is_file():
   install(home,config_dir=config)
   temp=extension.with_suffix('.tmp');shutil.copyfile(config/'Extensions/quickintosh-queue.js',temp);temp.chmod(0o600);temp.replace(extension)
   temp=manifest.with_suffix('.tmp');temp.write_text(json.dumps(stamp));temp.replace(manifest)
   return target
  # A running client may still have the preceding Flatpak deployment mounted.
  # Defer replacement until its next launch instead of mixing its web/runtime files.
  if current and current!=stamp and target.exists() and running_copy(target):return target
  if current!=stamp or not (target/'Apps/xpui/index.html').is_file():
   # Only the app web assets are copied. CEF, binaries and locales remain shared
   # with /app inside the same Flatpak sandbox; no host installation is patched.
   stage=Path(tempfile.mkdtemp(prefix='prepare-',dir=data));app=stage/'spotify';app.mkdir()
   try:
    for item in original.iterdir():
     dest=app/item.name
     if item.name=='Apps':shutil.copytree(item,dest)
     elif item.name in ('spotify','v8_context_snapshot.bin'):shutil.copy2(item,dest)
     else:dest.symlink_to('/app/extra/share/spotify/'+item.name)
    cp=configparser.ConfigParser();cp.optionxform=str
    cfg=config/'config-xpui.ini'
    if cfg.exists():cp.read(cfg)
    for section in ['Setting','Preprocesses','AdditionalOptions']:
     if not cp.has_section(section):cp.add_section(section)
    cp['Setting'].update({'spotify_path':str(app),'prefs_path':str(prefs),'current_theme':'','inject_css':'0','replace_colors':'0','check_spicetify_update':'0'})
    cp['AdditionalOptions']['extensions']='quickintosh-queue.js'
    with cfg.open('w') as f:cp.write(f)
    install(home,config_dir=config)
    env=dict(os.environ,SPICETIFY_CONFIG=str(config),XDG_CACHE_HOME=str(config/'cache'),XDG_DATA_HOME=str(config/'data'))
    # Do not interrupt the user's running music while preparing the replacement.
    run([spicetify,'--no-restart','clear','backup','apply'],env=env)
    if (original/'v8_context_snapshot.bin').is_file() and not (app/'Apps/xpui/xpui-modules.js').is_file():raise ValueError('Spotify playback API snapshot extraction failed')
    if not (app/'Apps/xpui/helper/spicetifyWrapper.js').is_file():raise ValueError('Spotify companion API was not installed')
    if not any((app/'Apps/xpui').rglob('quickintosh-queue.js')):raise ValueError('Spotify queue extension was not installed')
    old=data/'previous'
    if old.exists():shutil.rmtree(old)
    if target.exists():target.rename(old)
    app.rename(target)
    cp.read(cfg);cp['Setting']['spotify_path']=str(target)
    with cfg.open('w') as f:cp.write(f)
    temporary=manifest.with_suffix('.tmp');temporary.write_text(json.dumps(stamp));temporary.replace(manifest)
    if old.exists():shutil.rmtree(old)
   finally:shutil.rmtree(stage,ignore_errors=True)
 return target

def register(home,launcher):
 """Route standard desktop/URI launches through the update-aware companion."""
 home=Path(home);desktop=home/'.local/share/applications'/f'{APP}.desktop'
 stable=home/'.local/share/quickintosh/bin/quickintosh'
 if stable.is_file():launcher=stable
 source=desktop if desktop.exists() else Path('/var/lib/flatpak/exports/share/applications')/f'{APP}.desktop'
 text=source.read_text();backup=home/'.local/state/quickintosh/island-shelf/spotify-flatpak-before-queue.desktop'
 if not backup.exists():backup.write_text(text)
 import re
 text=re.sub(r'^Exec=.*$',f'Exec={launcher} spotify-queue --launch %U',text,flags=re.M)
 desktop.parent.mkdir(parents=True,exist_ok=True);desktop.write_text(text)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--remove',action='store_true');parser.add_argument('--launch',action='store_true');parser.add_argument('--auto',action='store_true');parser.add_argument('--register',type=Path);parser.add_argument('uris',nargs='*');args=parser.parse_args()
 flatpak=None
 try:
  if args.remove:
   if SPICETIFY!='on-demand':raise ValueError('Only available for portable integrations')
   remove_portable(Path.home())
   sys.exit(0)
  flatpak=shutil.which('flatpak')
  if not flatpak:
   if args.auto:sys.exit(0)
   raise ValueError('Flatpak is unavailable')
  if args.register and SPICETIFY=='on-demand':raise ValueError('Global registration disabled')
  if args.auto:
   available=subprocess.run([flatpak,'info',APP],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=8)
   if available.returncode:sys.exit(0)
  target=prepare(Path.home(),flatpak=flatpak)
  if args.register:register(Path.home(),args.register)
  if args.launch:
   # Match the official Flatpak launcher's audio/preload environment.
   os.execv(flatpak,['flatpak','run','--command=sh',APP,'-c','export LD_PRELOAD=/app/lib/spotify-preload.so${LD_PRELOAD:+:$LD_PRELOAD}; exec "$@"','quickintosh-spotify',str(target/'spotify'),*args.uris])
  print('Spotify Playing Next companion ready')
 except (OSError,ValueError,subprocess.SubprocessError) as error:
  print('Spotify queue setup failed: '+str(error),file=sys.stderr)
  if args.launch and flatpak:os.execv(flatpak,['flatpak','run',APP,*args.uris])
  sys.exit(1)
