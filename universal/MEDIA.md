# Quickintosh para teste local

Este pacote privado contém o instalador x86_64 e o desktop pré-compilado. A assinatura de teste vale apenas para este kit. Mantenha a pasta inteira fora de áreas públicas. A revisão de licenças e a validação gráfica nas oito distribuições estão pendentes.

## Conferência sem instalar

Dentro da pasta, execute `./install.sh inspect` para verificar a assinatura do manifesto e mostrar os tamanhos. Use `sha256sum -c SHA256SUMS` para identificar problemas de cópia. O comando `./install.sh verify-kit` testa a extração e a integridade dos componentes numa pasta temporária. Reserve 22 GiB livres em TMPDIR para esse teste. Ele dispensa sudo e não registra uma sessão.

## Instalação em máquina de teste

Copie a pasta para uma VM descartável Debian 13 x86_64 com systemd, acesso à internet para o APT e ao menos 25 GiB livres além do kit. Em mídia sem suporte a permissões Unix, copie para um disco Linux e execute `chmod +x install.sh quickintosh-install`. Abra um terminal na pasta e rode `./install.sh`. Selecione o idioma e a instalação recomendada. Para instalação automática use `./install.sh --yes`. A opção personalizada pressupõe dependências já disponíveis.

O instalador usa privilégios administrativos para preparar dependências, instalar em /opt/quickintosh, salvar dados em /var/lib/quickintosh e registrar a sessão Wayland. Entre em Quickintosh no gerenciador de login ou rode `start-quickintosh` em um TTY como usuário comum. Evite instalar sobre um sistema de uso diário. O NixOS precisa de integração declarativa separada.

## Recuperação

Para retomar uma instalação interrompida, execute de novo `./install.sh` com a mesma pasta. Para diagnosticar, execute `./quickintosh-install diagnose`. Para reparar a partir da mídia original, use `sudo ./quickintosh-install repair --yes`. Depois de sair de todas as sessões Quickintosh, use `sudo ./quickintosh-install uninstall --yes` para remover o runtime e o registro. Perfis e pacotes do sistema são preservados.

A mídia contém uma versão local. Atualizações do canal público e a primeira publicação ainda dependem de validação. Não use a mídia para atualizar uma instalação anterior de outra origem.
