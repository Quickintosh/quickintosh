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

**Baixar em segundo plano** mantém a sessão atual e deixa a geração pronta para o próximo login, inclusive sem rede. Mudanças no binário do Hyprland, em plugins de renderização, no portal ou na integração gráfica podem exigir esse momento; configurações compatíveis são recarregadas durante a aplicação imediata. O atualizador não encerra a sessão automaticamente.

**Baixar atualizações automaticamente** vem ativado por padrão e pode ser desativado nos Ajustes. A escolha anterior de quem já o desativou é preservada. Um timer do usuário verifica a cada seis horas, com atraso inicial de cinco minutos e pequena variação. O download tem prioridade reduzida e continua mesmo se os Ajustes forem fechados. Nix reutiliza os caminhos já disponíveis no store e consulta seus caches configurados. Os links da geração preparada mantêm suas dependências protegidas da coleta de lixo. Consulte a [documentação do Nix](https://nix.dev/manual/nix/latest/package-management/garbage-collection).

Se uma revisão exigir mudanças no módulo de integração do NixOS, aparece **Preparar sistema**. Essa ação abre um terminal para a autorização administrativa, preserva a configuração do host e prepara o próximo boot. A atualização do desktop aguarda a reinicialização. Esse passo também pode ser iniciado com `quickintosh update setup`. Alterações próprias no bloco de integração são preservadas e precisam ser reconciliadas antes da preparação. Atualizações do desktop que dispensam mudanças no sistema não executam `nixos-rebuild`.

Estado e falhas ficam em `~/.local/state/quickintosh-arch/updates/`. O log da compilação fica em `build.log`. Jobs iniciados pelos Ajustes também aparecem no journal do usuário com o nome `quickintosh-update-job.service`. Downloads incompletos podem ser repetidos usando o cache do Nix. Instalações simultâneas são impedidas pelo mesmo lock do instalador.

Instalações antigas recebem o atualizador ao repetir o instalador publicado. Builds de desenvolvimento sem revisão aparecem como compilação local. Integrações manuais exclusivamente pelo módulo NixOS, sem o registro do instalador por usuário, continuam sendo atualizadas pela flake do host.

## Aplicação imediata e atualização pendente

Alterações apenas na shell são aplicadas com reinício automático dela. Mudanças apenas na configuração do desktop são aplicadas por recarga e passam por verificação; não pedem novo login. Se houver componentes de sessão incompatíveis, o aviso aparece no topo dos Ajustes, com a versão baixada, os motivos e o botão para abrir o menu da sessão. O download preparado é reutilizado: clicar para instalar não consulta a rede nem compila novamente.

Quando o compositor e o driver permanecem iguais, mas plugins/serviços de sessão exigem novo login, o atualizador aplica a shell e os apps compatíveis imediatamente, preservando uma geração imutável com a configuração e bibliotecas anteriores. A versão completa permanece preparada para o próximo login. O aviso informa que a aplicação foi parcial. Trocas do binário do compositor ou do wrapper gráfico aguardam a nova sessão inteira.

Downloads continuam automáticos por padrão. O build usa uma avaliação compartilhada para o pacote completo, reaproveita a geração baixada e limita compilação a um job com até quatro núcleos. O serviço recebe prioridade baixa de CPU/I/O e limite de CPU de 200%, reduzindo concorrência com o desktop. Isso não garante duração fixa: cache, conexão e componentes modificados determinam o trabalho necessário.
