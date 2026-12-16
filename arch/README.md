# Instalação automática

[Consulte os requisitos e as integrações](../docs/ONE-COMMAND.md) e execute como usuário comum.

```bash
curl -fsSL https://quickintosh.github.io/install.sh | bash
```

As instruções abaixo são para o método manual anterior. Evite combinar os dois instaladores.

# Instalador Arch

Leia [o guia completo](../docs/ARCH.md) antes de executar.

```sh
sudo bash arch/system-setup.sh
./arch/install.sh doctor
./arch/install.sh install
./arch/install.sh register-session
```

O wrapper gráfico é o mesmo para Intel, AMD e NVIDIA e usa o driver NVIDIA instalado no host. Os dois primeiros comandos têm funções diferentes: `system-setup.sh` prepara pacotes/PAM como root; `install.sh` deve rodar como usuário normal e instala um bundle Nix em uma sessão separada. O Arch não vira NixOS.

`install.sh uninstall` restaura os arquivos gerenciados intactos e preserva edições do usuário. O diretório `~/.config/hypr` existente não é substituído. Nada é iniciado automaticamente no desktop durante a instalação.

Scripts:

- `install.py`: diagnóstico, build, ativação com backup/rollback, entrada de login e remoção;
- `gpu_check.py`: abre cada placa pelo wrapper e confirma que a NVIDIA recebeu o driver dela;
- `launcher.py`: ambiente, comandos públicos, drivers e ciclo da sessão/portal;
- `system-setup.sh`: pacman com prompts normais, daemon Nix e PAM do host.

Testes: `python3 tests/test_arch_installer.py`. Eles usam home temporário e não controlam a sessão gráfica real.
