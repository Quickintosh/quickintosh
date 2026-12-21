# Instalação e primeira abertura

O QuickGaming faz parte da sessão Quickintosh. A shell inicia o Controller Manager quando necessário. A biblioteca, a identificação de janelas e o serviço de controle vêm da mesma revisão do sistema.

## Preparar a sessão

| Ambiente | Procedimento |
| --- | --- |
| NixOS | Siga a [reprodução do sistema](../REPRODUCING.md) e confira o módulo `quickintosh` para o seu usuário. Use a mesma revisão para a shell, o compositor e os plugins. |
| Arch Linux | Consulte o [guia do Arch](../ARCH.md) e o [instalador](../../arch/README.md). O pacote Nix fornece a sessão própria. Preserve a configuração existente e use os backups do instalador. |
| Desenvolvimento | Os [testes privados](TESTING.md) usam diretórios e sessões descartáveis. Construir ou verificar uma derivação não ativa a sessão instalada. |

Depois de uma atualização que altere o compositor, entre na sessão atualizada quando puder encerrar o trabalho na sessão anterior. Se o compositor em execução não reconhecer o protocolo, o QuickGaming sinaliza a incompatibilidade. O modo protegido exige as duas partes da integração.

## Primeiros passos

1. Em **Ajustes → Controles de jogos**, conecte um controle por cabo, receptor ou Bluetooth. Selecione o aparelho e escolha **Configurar controle**. A [conexão e atribuição](PAIRING.md) também podem ser feitas depois.
2. Para ver as imagens de produto, selecione **Fotos dos controles → Baixar**. O pedido baixa o catálogo inteiro. A escolha independe do aparelho conectado. Se preferir ficar offline, use a lista de entradas e os controles de teste.
3. Busque **QuickGaming** nos aplicativos ou segure **Xbox**, **PS** ou **Home** por cerca de três quartos de segundo em um dispositivo elegível. Na primeira abertura, verifique o jogador e a tela em **Configurações**.
4. Abra **Biblioteca**. Escolha um item ou adicione um executável local. Confira a origem e o método de abertura antes de jogar.
5. Use **Configurações → Sair do QuickGaming** para voltar à mesa. O painel também oferece a saída. Encerrar um jogo é uma ação separada.

A navegação na mesa, as fotos, os recursos online, o replay e o som das gravações têm controles independentes. Não é necessário criar conta, configurar um launcher ou habilitar a navegação da mesa para usar a biblioteca local.

Para usar as contas GeForce NOW e Xbox, abra **Ajustes → Jogos por streaming**. Os dois clientes acompanham o pacote. O [guia de streaming](STREAMING.md) descreve a entrada pelo celular, a escolha da edição e os requisitos de acesso.

## Recursos opcionais

O gerenciador usa SDL3 e as permissões da sessão. Não precisa de root, de pertencer ao grupo `input` nem de um dispositivo virtual. Use o [diagnóstico](TROUBLESHOOTING.md) se faltar acesso. O Quickintosh não instala módulos de kernel, serviços de emulação ou regras udev ao conectar um controle.

Steam, Heroic, Lutris, Bottles, Wine, UMU, Gamescope, MangoHud e InputPlumber dependem da instalação e das opções usadas. Um caminho ausente em um jogo não impede a navegação nos demais. Consulte [serviços e rotas](BACKENDS.md) e [biblioteca](GAMING-MODE.md).
