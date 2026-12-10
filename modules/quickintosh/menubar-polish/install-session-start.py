"""Install the startup-only hook in an existing Rice Manager common session."""
from pathlib import Path
import argparse,shutil

def install(home):
    home=Path(home);common=home/'.config/rice-manager/common'
    config=common/'hyprland.lua'
    if not config.is_file():return False # Standalone installs use the bundled hook.
    text=config.read_text()
    if 'RiceManagerBootSub = hl.on("hyprland.start"' not in text:
        raise ValueError('Not a recognized managed common session; refusing to edit')
    target=common/'quickintosh-session-start.lua'
    shutil.copyfile(Path(__file__).with_name('session-start.lua'),target)
    line='dofile('+__import__('json').dumps(str(target))+')'
    if line not in text:
        config.write_text(text.rstrip()+'\n-- Quickintosh: select workspace 1 on new compositor sessions only.\n'+line+'\n')
    return True

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--home',type=Path,default=Path.home());args=parser.parse_args()
    print('Installed managed-session startup hook' if install(args.home) else 'Standalone session: bundled startup hook applies')
