# Instalação automática

[Consulte os requisitos e as integrações](ONE-COMMAND.md) e execute como usuário comum.

```bash
curl -fsSL https://quickintosh.github.io/install.sh | bash
```

As instruções abaixo são para o método manual anterior. Evite combinar os dois instaladores.

# Arch Linux: instalação assistida pelo OpenCode

O suporte Arch usa **pacman para os serviços do sistema e Nix para a rice**. O Arch continua sendo Arch; não é necessário reinstalar o sistema nem usar `nixos-rebuild`. Não é um PKGBUILD/AUR nativo: Nix mantém juntos a versão modificada de Hyprland, o plugin, o portal, Quickshell/Qt e todas as integrações que esta rice exige.

**Estado:** instalador e bundle implementados, build e testes locais descritos em `ARCH-VALIDATION.md`. Ainda precisa de teste gráfico no hardware Arch da pessoa que instala. Não foi validado em todos os drivers NVIDIA/GPUs híbridas. O instalador não encerra nem substitui a sessão gráfica existente.

## 1. Preparação

Requisitos: Arch ou derivada com systemd, arquitetura x86_64, acesso a sudo e ao repositório, espaço livre para o Nix store e conexão para baixar/compilar os componentes. Reserve dezenas de GB; a primeira compilação pode ser longa. Use o driver de vídeo já apropriado à máquina. Não misture o plugin daqui com um Hyprland de versão diferente.

```sh
git clone https://github.com/Quickintosh/quickintosh.git ~/quickintosh
cd ~/quickintosh
# Leia o script; esta etapa usa pacman e mantém seus prompts normais.
sudo bash arch/system-setup.sh
```

A etapa de sistema faz uma atualização completa `pacman -Syu --needed`, instala Nix e serviços necessários e cria políticas PAM privadas para a tela de bloqueio, preservando políticas próprias do administrador. As referências aos módulos PAM usam caminhos absolutos do Arch, para não carregar inadvertidamente módulos/PAM helpers do Nix; os includes e controles do host são preservados. Reexecute a preparação após alterações relevantes do `pambase`. Pode haver perguntas/conflitos normais do pacman, por exemplo ao substituir PulseAudio por PipeWire; o OpenCode deve explicar e resolver isso com você, não forçar a remoção de pacotes. Não roda `--noconfirm` e não instala driver NVIDIA automaticamente.

### Senha correta rejeitada na tela de bloqueio

A autenticação do Arch agora usa **`/usr/bin/python3` e `/usr/lib/libpam.so.0`
do próprio Arch**, com o ambiente do carregador limpo. A senha é enviada por
stdin, nunca em argumentos, arquivos ou logs. Não é executado como root e não
há senha alternativa ou desbloqueio sem autenticação. O NixOS continua usando
seu PAM nativo pelo Quickshell.

Para atualizar uma instalação Arch existente, antes de bloquear a tela:

```sh
git pull --ff-only
sudo /usr/bin/python3 arch/pam_setup.py
./arch/install.sh install
~/.local/bin/quickintosh-doctor
~/.local/bin/quickintosh-auth-check
```

O último comando pede a senha no terminal e testa o PAM **sem bloquear a tela**.
Uma instalação em execução precisa recarregar a shell para usar o novo código;
faça isso quando não houver gravação ou outro fluxo que dependa dela.
Não repita tentativas se o teste falhar: confira as mensagens de PAM no
`journalctl -b` e o estado de `faillock --user "$USER"`. O instalador não remove
limites de tentativas, não redefine bloqueios de conta e não altera permissões
do `unix_chkpwd` para contornar uma falha.

Falhas do serviço aparecem como indisponibilidade de autenticação; senhas
rejeitadas continuam sendo rejeitadas. A consulta de impressão digital foi
separada da pilha de senha para não enviar senhas vazias repetidamente ao
`pam_faillock`. A detecção automática de impressão digital está desativada no
caminho Arch nativo; políticas com múltiplos desafios/MFA precisam de integração
própria e falham de forma fechada, sem reutilizar a senha como outro desafio.

Os testes automatizados verificam políticas isoladas `pam_permit`/`pam_deny`,
o protocolo da interface e mensagens de erro. Eles não verificam a senha real
ou a configuração PAM de outra máquina: execute o teste de terminal nela.

Se já usa Nix/serviços equivalentes e prefere instalação manual, consulte o script para a lista exata de pacotes e os dois arquivos PAM. O método é compatível com a [instalação Nix via pacman](https://nix.dev/install-nix.html) e com a [ArchWiki](https://wiki.archlinux.org/title/Nix). Abra um novo terminal/login se o Nix ainda não estiver no PATH ou seu usuário não conseguir acessar o daemon. Habilite os serviços de áudio/rede/contas que quiser usar; o diagnóstico diferencia os ausentes.

## 2. Diagnosticar e instalar como usuário normal

```sh
./arch/install.sh doctor
./arch/install.sh install
```

O mesmo wrapper atende Intel, AMD, NVIDIA e computadores híbridos (`--graphics nvidia` continua aceito e produz o mesmo resultado). O Mesa vem do Nix. O driver NVIDIA vem do host: a cada início, o wrapper liga as bibliotecas do `nvidia-utils` que correspondem ao módulo do kernel carregado. Nada da NVIDIA é baixado, compilado ou enviado ao cache. Depois de atualizar o driver pelo pacman, basta reiniciar o computador. Até lá, o wrapper avisa no terminal e usa somente o Mesa.

Para verificar as placas sem abrir uma sessão, a partir do repositório:

```sh
gpu=$(python3 -c 'import json,os; print(os.path.realpath(json.load(open(os.path.expanduser("~/.local/state/quickintosh-arch/installation.json")))["graphics"]))')
"$gpu/bin/nixGL" python3 arch/gpu_check.py "$gpu/lib/libgbm.so.1"
```

Uma placa NVIDIA com driver proprietário deve aparecer como `nvidia -> NVIDIA`. O instalador de um comando e o atualizador fazem essa verificação e param se ela falhar. `--graphics none` existe para máquinas em que a integração gráfica do Nix já esteja configurada; não use como solução cega para uma falha de driver.

O build usa os inputs fixados na flake; não exige habilitar flakes globalmente, pois o instalador passa as opções necessárias em cada chamada. Não instale a rice inteira como root: os arquivos pertencem ao usuário da sessão.

O instalador:

- compila/baixa `.#arch` e o wrapper gráfico;
- preserva `~/.config/hypr` e os scripts atuais;
- cria configuração própria em `~/.config/quickintosh/hypr` e scripts em `~/.local/share/quickintosh/scripts`;
- instala comandos em `~/.local/bin`, com backup de comandos existentes de mesmo nome;
- mantém uma geração e um registro de instalação em `~/.local/state/quickintosh-arch`;
- registra o portal compatível como unidade de usuário, ativada pela sessão;
- instala e ativa no login o monitor de integração do Discord oficial (Stable/PTB/Canary), sem exigir mods;
- não inicia a shell, não mata seu desktop e não ativa lockscreen para testá-la.

Se um arquivo gerenciado foi editado, uma atualização para e preserva o arquivo em vez de sobrescrevê-lo. Uma falha de ativação reverte as escritas daquela tentativa. Preferências pessoais da shell permanecem em `~/.config/quickintosh`; o nome é mantido por compatibilidade.

## 3. Entrar na sessão

### Hyprland Lua e special workspaces

O arquivo-fonte completo está em
[`modules/hyprland-lua/hyprland.lua`](../modules/hyprland-lua/hyprland.lua).
O build inclui esse arquivo, os outros módulos Lua, o plugin compatível e os
scripts de `modules/infinite-desktop`. A ativação instala a configuração em
`~/.config/quickintosh/hypr/hyprland.lua` e os auxiliares em
`~/.local/share/quickintosh/scripts`, substituindo os caminhos da máquina de
origem pelos da pessoa que instala. Use a entrada de sessão Quickintosh para
carregar **esse** arquivo e o Hyprland compatível; copiar o Lua para outra versão
do compositor não é uma instalação equivalente.

Atalhos incluídos: `Super+S` (scratchpad), `Super+W` (scratchpad público),
`Super+A` (esquerdo), `Super+D` (direito). `Super+Alt+S/W/A/D` envia a janela
para a special correspondente. O dispatcher compartilhado preserva a direção
de abertura e fechamento ao alternar entre elas. O build do bundle falha se
algum dos auxiliares obrigatórios não estiver presente.

Para instalações anteriores sem esses arquivos, atualize o repositório e
reexecute `arch/install.sh install` com a opção de GPU já utilizada. Confira os
arquivos no diretório privado, `hyprctl configerrors` e `hyprctl binds -j` dentro
da sessão Quickintosh. Nenhuma configuração Hyprland de outra rice é sobrescrita.

Para adicionar uma entrada ao display manager:

```sh
./arch/install.sh register-session
```

Isso solicita sudo apenas para copiar uma entrada para `/usr/share/wayland-sessions/quickintosh-UID.desktop`. Sua entrada atual continua disponível. Faça logout quando for conveniente e escolha **Quickintosh** no seletor de sessões. Não tente carregar a configuração Lua desta rice no Hyprland Arch já em execução.

Alternativamente, após sair do desktop, entre em um TTY e execute:

```sh
~/.local/bin/quickintosh-session
```

O launcher recusa iniciar por cima de uma sessão com DISPLAY/WAYLAND_DISPLAY. Ele inicia o compositor fixado com a configuração isolada; por isso não precisa substituir o pacote Hyprland do pacman. PATH e variáveis Qt são preparados pelo launcher. Não copie os exports de bibliotecas Nix/Qt para `.profile` ou `.bashrc` globalmente.

## 4. Checklist do primeiro teste

Dentro da sessão:

```sh
~/.local/bin/quickintosh-doctor
~/.local/bin/rice-shell status
~/.local/bin/quickintosh ipc call quicklook status
~/.local/bin/quickintosh ipc call capture status
~/.local/bin/quickintosh ipc call voice status
```

Teste um item de cada vez: Spotlight (Super+P), Launchpad (Alt+P), clipboard (Super+V), captura (Super+Shift+S), som, Finder, Quick Look, ícones e widgets. Wallpapers: `~/Pictures/Wallpapers`.

Teste manualmente o bloqueio/desbloqueio apenas quando puder usar sua senha e um TTY de recuperação. PAM usa a política do Arch, não a do NixOS. Antes de depender de bloqueio automático, confirme que o desbloqueio realmente funciona no seu host.

Confira captura/compartilhamento no navegador. O processo `quickintosh-session-ready` atualiza o ambiente D-Bus/systemd de usuário e inicia o portal compatível. Se houver falha:

```sh
systemctl --user status quickintosh-portal-hyprland.service xdg-desktop-portal.service
journalctl --user -b -u quickintosh-portal-hyprland.service -u xdg-desktop-portal.service --no-pager
```

A configuração de portal desta sessão fica em `~/.config/xdg-desktop-portal/quickintosh-portals.conf`. Saia completamente da sessão antes de testar outra sessão gráfica. Um portal antigo pode exigir reiniciar os serviços de usuário da nova sessão.

### A tela congela ao trocar de aplicativo

O relatório mede durante o congelamento e diz o que ele esperava: memória (swap), memória de vídeo, disco ou processador. Rode dentro da sessão e troque para os aplicativos pesados até a tela congelar. Também mostra quando só o Dock, a barra de menus e as notificações param. Ele não muda nada, não envia nada e cita programas, nunca títulos de janelas.

```sh
~/.local/share/quickintosh/bin/quickintosh freeze-report 60
```

## 5. Discord

O Arch não usa a opção `quickintosh.discord` do módulo NixOS. Instale/use seu Discord ou Equibop normalmente e siga [DISCORD.md](DISCORD.md), seções de mod existente/Equibop/Shade:

```sh
~/.local/bin/quickintosh-discord-install
# ou, para um renderer gravável já pertencente ao mod:
~/.local/bin/quickintosh-discord-install --renderer /caminho/do/mod/renderer.js
```

Depois reinicie o cliente manualmente quando puder interromper a chamada. Sem companion a detecção externa é limitada. A instalação do companion não baixa Shade nem inclui plugins privados.

## 6. Atualizar e remover

Atualização, sem trocar de sessão automaticamente:

```sh
cd ~/quickintosh
git pull
./arch/install.sh install
```

Reentre na sessão para usar a nova geração do compositor. Não faça reload de um plugin novo no compositor antigo. Depois de atualizar o driver NVIDIA do Arch, reinicie o computador; o wrapper gráfico não precisa ser reconstruído.

Para remover, saia da Quickintosh e entre na sessão anterior/TTY:

```sh
cd ~/quickintosh
./arch/install.sh uninstall
sudo rm -f "/usr/share/wayland-sessions/quickintosh-$(id -u).desktop"
```

O uninstall restaura comandos/configurações anteriores quando os arquivos gerenciados estão intactos. Arquivos modificados depois da instalação são preservados e listados. Preferências pessoais, backups, gerações e pacotes do sistema/Nix não são apagados automaticamente. Se houve crash antes de restaurar o perfil visual, rode `~/.local/bin/quickintosh-desktop-profile leave` antes do uninstall. Não desinstale Nix se você também o usa para outros programas.

## Limitações que o OpenCode deve considerar

- Este suporte reutiliza o bundle Nix; não foi implementada uma segunda compilação nativa completa para pacman/AUR.
- [Programas gráficos Nix fora do NixOS](https://wiki.nixos.org/wiki/Nixpkgs_with_OpenGL_on_non-NixOS) exigem integração com os drivers. [nixGL](https://github.com/nix-community/nixGL) é o wrapper usado aqui. Algumas combinações de drivers e aplicações Arch abertas a partir de processos Nix precisam de ajustes de ambiente; teste aplicativos nativos também, não só a shell.
- Nem todos os desktops/display managers leem entradas de sessão do home, por isso existe `register-session`.
- Serviços opcionais (Bluetooth, AccountsService, keyring, rede, impressoras, brilho DDC/CI) dependem da configuração real do Arch. O instalador não substitui sua rede nem configura um driver proprietário.
- Settings consulta atualizações Arch por `pacman -Qu`; a atualização do sistema continua sendo feita por pacman, e a da rice pelo instalador. Recursos exclusivamente NixOS, como gerações do sistema, não existem no Arch.
- O home deve usar um caminho sem espaços ou caracteres especiais de shell para os atalhos/scripts herdados desta rice.

## Prompt pronto para o OpenCode

> Instale a Quickintosh deste repositório no meu Arch seguindo docs/ARCH.md e arch/README.md. Primeiro faça diagnóstico de GPU, serviços de áudio, Nix, acesso ao repositório e políticas PAM. Use o instalador Arch com Nix e a sessão isolada; preserve meu desktop/Hyprland atual e os backups. Não execute nixos-rebuild, não substitua meus discos/bootloader, não encerre minha sessão nem teste lockscreen sem eu estar pronta. Leia logs e corrija dependências antes de seguir; não ignore falhas. Depois me deixe entrar na sessão Quickintosh e teste comigo captura, clipboard, Finder/Quick Look, apps nativos, voz e desbloqueio. Explique limitações específicas do meu hardware.

### Clique direito na mesa

O menu da mesa usa uma superfície `Overlay`, acima da Dock. Há uma superfície de entrada própria nos monitores secundários e no modo de jogo, em que os widgets ficam suspensos. Se o clique direito não mostrar nada em uma instalação antiga, atualize e reative a rice pelo instalador descrito acima. Verifique também se você está na sessão Quickintosh e se outro desktop/gerenciador de ícones não está cobrindo a mesa; não remova seus atalhos ou sua configuração do Hyprland para testar.
