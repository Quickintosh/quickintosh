# Wallpaper Engine no Quickintosh

Em **Ajustes → Papel de parede**, abra **Mostrar Tudo** na coleção Wallpaper Engine. A biblioteca lê os diretórios Steam e pastas locais sem depender do cliente Steam. Use **Adicionar pasta** dentro da biblioteca para incluir projetos externos. Os favoritos são locais. Selecionar a tela de bloqueio usa a prévia estática de um projeto.

Em **Workshop**, selecione os filtros e pressione **Buscar**. A busca começa com classificação livre. A ponte usa a conta conectada no cliente Steam em segundo plano. **Assinar** mantém o papel de parede atual. **Assinar e aplicar** aguarda o download antes de selecionar o projeto. A inscrição, o cancelamento e a instalação de dependências exigem ação explícita. A ponte valida o ID do arquivo e o aplicativo de destino com o Steamworks.

Se a Steam informar um AppID diferente de 431960, o Quickintosh ainda pode consultar as inscrições da conta. Antes de alterar inscrições, a ponte verifica o aplicativo e informa o ID divergente. Feche a Steam quando não houver jogos em execução e abra o cliente oficial sem extensões que alterem o AppID. O Quickintosh usa a sessão ativa do cliente sem ler cookies, armazenar credenciais ou abrir outro login.

Em vídeos locais compatíveis com as opções padrão e sem áudio, o papel de parede e o Liquid Glass compartilham os quadros do mesmo decodificador Qt. Se a decodificação falhar ou o projeto exigir controles como zoom ou volume, o motor assume a reprodução. Para cenas, páginas Web e vídeos processados pelo motor, cada saída compartilha um leitor entre os painéis do processo. O leitor trabalha fora da interface, descarta amostras quando ocupado e usa quadros com até 960 pixels no maior lado, inicialmente até 30 vezes por segundo. A reprodução do fundo segue seu próprio limite de FPS.

**Personalizar** reúne os controles do autor e do motor. O volume inicial é zero. A opção de acesso à internet se aplica somente ao projeto Web selecionado. Os projetos Web usam um espaço de nomes separado via Bubblewrap com a pasta do projeto montada para leitura. O isolamento também limita o acesso dos projetos Web ao áudio da sessão. Se a máquina não permitir o isolamento, mantenha a prévia. As cenas e os vídeos são executados pelo motor nativo.

Em uma playlist, selecione **Adicionar** para cada projeto, ajuste a duração e ative a troca. O intervalo opcional usa a hora local no formato `08:00-18:00` e pode atravessar a meia-noite. A troca automática só avança dentro do intervalo. Os destinos Claro e Escuro também permitem escolher projetos diferentes por aparência.

## Pacotes e validação

O perfil x86_64 Linux pode preparar o motor sob demanda em `$XDG_CACHE_HOME/quickintosh/engine/package`, usando o cache padrão do usuário quando a variável não está definida. É preciso ter Nix e acesso aos pacotes na primeira preparação. Os caminhos de desenvolvimento são os seguintes.

```sh
nix build .#wallpaper-engine
nix build .#quickintosh .#arch
python3 -m unittest discover -s tests -p 'test_wallpaper*.py'
node --test tests/workshop.test.cjs
```

O motor é o [linux-wallpaperengine-kde](https://github.com/WallpaperEngineLover/linux-wallpaperengine-kde), compilado da sua própria receita Nix com um acréscimo: `packages/wallpaper-engine/frame-demand.patch`. O motor original copia todos os quadros para o vidro do shell. Com o patch, ele só copia enquanto alguém segura um `flock` compartilhado no arquivo `demand` da saída. Sem interessados, publica um quadro por segundo e o último antes de uma pausa. O bloqueio some com o processo, então uma falha do shell não deixa cópias ativas.

O computador do usuário nunca compila o motor. O CI compila e publica `.#wallpaper-engine-core` no Cachix, e `prepare.py` apenas o baixa. Se o cache não responder, o motor já instalado continua em uso ou a versão pronta do projeto original é baixada. Ela mostra o mesmo resultado, mas copia todos os quadros. Uma versão nova chega em segundo plano e vale na próxima inicialização do shell.

A atualização é automática. O workflow `wallpaper-engine-update.yml` procura uma versão nova todos os dias, altera `packages/wallpaper-engine/pin.json`, compila com o patch, executa `tests/test_wallpaper_engine_demand.py` e só então envia a mudança e pede uma nova publicação. Se algo falhar, a versão anterior continua e uma issue é aberta.

A distribuição [Steamworks do WE Manager](https://github.com/WallpaperEngineLover/we_manager/tree/dc17ad38bf2c875f37fa072aaf281efaeb484c1e/patches/steamworks-vote) é montada no computador do usuário e não vai para o cache. O padrão de prévia estática vem do [shell de referência](https://github.com/dhrruvsharma/shell). O pacote opcional não inclui o conteúdo comercial do Wallpaper Engine.

O arquivo `status-<saída>.json` no cache registra a confirmação ou falha do renderizador. O cache persistente guarda até 32 quadros de referência para prévias e cores. A atualização contínua do vidro usa memória da sessão. Uma miniatura válida não garante compatibilidade de scripts, efeitos ou áudio. O conteúdo das pastas Steam permanece inalterado durante a leitura e a reprodução.
