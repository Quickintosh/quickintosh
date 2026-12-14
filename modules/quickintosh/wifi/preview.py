"""Build and activate the Wi-Fi preview in an existing Quickintosh Arch session."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

home = Path.home()
repo = Path(__file__).resolve().parents[3]
state = home / '.local/state/quickintosh-arch/installation.json'
launcher = home / '.local/bin/rice-shell'
runtime = Path(os.environ['XDG_RUNTIME_DIR'])
demo = runtime / 'quickintosh-wifi-demo'
ipc = runtime / 'quickintosh-ipc-path.json'
generation = home / '.local/share/quickintosh/generations' / time.strftime('wifi-%Y%m%d-%H%M%S')


def active_shell():
    return Path(json.loads(ipc.read_text())['path']).resolve()


def restart():
    subprocess.run([launcher, 'restart'], check=True, timeout=60)


def main():
    original = state.read_bytes()
    config = json.loads(original)
    old = (Path(config['bundle']) / 'shell').resolve()
    if os.getuid() == 0 or active_shell() != old:
        raise SystemExit('Execute na sessão Quickintosh ativa como usuário normal.')
    generation.mkdir()
    link = generation / 'bundle'
    subprocess.run(['nix', '--extra-experimental-features', 'nix-command flakes',
                    'build', '.#arch', '--out-link', link], cwd=repo, check=True)
    new = (link / 'shell').resolve()
    if not (new / 'components/WifiSwitch.qml').is_file():
        raise SystemExit('O pacote não contém o novo controle de Wi-Fi.')
    if state.read_bytes() != original or active_shell() != old:
        raise SystemExit('A sessão mudou durante a compilação.')
    backup = state.with_suffix('.json.' + generation.name + '-backup')
    shutil.copy2(state, backup)
    config['bundle'] = str(link.resolve())
    temp = backup.with_suffix('.tmp')
    shutil.copy2(state, temp)
    temp.write_text(json.dumps(config, ensure_ascii=False, indent=2) + '\n')
    demo.write_text('Casa_5G\n')
    temp.replace(state)
    try:
        restart()
        for _ in range(40):
            if ipc.exists() and active_shell() == new:
                print('Prévia ativa. Use Encerrar simulação no menu Wi-Fi.')
                return
            time.sleep(.25)
        raise RuntimeError('A nova interface não iniciou.')
    except BaseException:
        demo.write_text('')
        shutil.copy2(backup, temp)
        temp.replace(state)
        restart()
        raise


if __name__ == '__main__':
    main()
