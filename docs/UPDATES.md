# Atualizar o Quickintosh

A página **Ajustes → Geral → Atualização do Quickintosh** compara a revisão instalada com a `main` pública de `Quickintosh/quickintosh`. Uma atualização contém o desktop completo, com Hyprland, plugins, shell, Finder, portais, assets e dependências fixadas no `flake.lock`. Ardia, Discord e a integração gráfica são incluídos quando instalados pelo Quickintosh. Pacotes pessoais e atualizações gerais do sistema continuam nos gerenciadores da distribuição.

O mesmo comando usado na primeira instalação detecta uma instalação existente e executa o atualizador.

```sh
curl -fsSL https://quickintosh.github.io/install.sh | bash
```

Os lançadores existentes também expõem as operações abaixo.

```sh
quickintosh update check
quickintosh update install
quickintosh update download
quickintosh update apply
quickintosh update status --json
quickintosh update configure --auto-download true
```

**Atualizar agora** prepara uma geração completa e verifica a compatibilidade com a sessão. Quando o compositor e seus plugins continuam compatíveis, reinicia somente a shell e verifica se monitores, frequências e wallpaper foram preservados. Aplicativos abertos continuam em execução e passam à nova versão quando forem reabertos. Uma falha na aplicação restaura os arquivos e a geração anterior antes de tentar recuperar a shell.

**Baixar em segundo plano** mantém a sessão atual e deixa a geração pronta para o próximo login, inclusive sem rede. Atualizações no Hyprland, plugins, configuração da sessão, portal ou integração gráfica são preparadas para esse momento. O atualizador não encerra a sessão automaticamente.

**Baixar atualizações automaticamente** vem ativado por padrão e pode ser desativado nos Ajustes. A escolha anterior de quem já o desativou é preservada. Um timer do usuário verifica a cada seis horas, com atraso inicial de cinco minutos e pequena variação. O download tem prioridade reduzida e continua mesmo se os Ajustes forem fechados. Nix reutiliza os caminhos já disponíveis no store e consulta seus caches configurados. Os links da geração preparada mantêm suas dependências protegidas da coleta de lixo. Consulte a [documentação do Nix](https://nix.dev/manual/nix/latest/package-management/garbage-collection).

Se uma revisão exigir mudanças no módulo de integração do NixOS, aparece **Preparar sistema**. Essa ação abre um terminal para a autorização administrativa, preserva a configuração do host e prepara o próximo boot. A atualização do desktop aguarda a reinicialização. Esse passo também pode ser iniciado com `quickintosh update setup`. Alterações próprias no bloco de integração são preservadas e precisam ser reconciliadas antes da preparação. Atualizações do desktop que dispensam mudanças no sistema não executam `nixos-rebuild`.

Estado e falhas ficam em `~/.local/state/quickintosh-arch/updates/`. O log da compilação fica em `build.log`. Jobs iniciados pelos Ajustes também aparecem no journal do usuário com o nome `quickintosh-update-job.service`. Downloads incompletos podem ser repetidos usando o cache do Nix. Instalações simultâneas são impedidas pelo mesmo lock do instalador.

Instalações antigas recebem o atualizador ao repetir o instalador publicado. Builds de desenvolvimento sem revisão aparecem como compilação local. Integrações manuais exclusivamente pelo módulo NixOS, sem o registro do instalador por usuário, continuam sendo atualizadas pela flake do host.
