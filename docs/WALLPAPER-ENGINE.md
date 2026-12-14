# Wallpaper Engine no Quickintosh

Em **Ajustes → Papel de parede**, abra **Mostrar Tudo** na coleção Wallpaper Engine. A biblioteca lê os diretórios Steam e pastas locais sem depender do cliente Steam. Use **Adicionar pasta** dentro da biblioteca para incluir projetos externos. Os favoritos são locais. Selecionar a tela de bloqueio usa a prévia estática de um projeto.

Em **Workshop**, selecione os filtros e pressione **Buscar**. A busca começa com classificação livre. A ponte usa a conta conectada no cliente Steam em segundo plano. **Assinar** mantém o papel de parede atual. **Assinar e aplicar** aguarda o download antes de selecionar o projeto. A inscrição, o cancelamento e a instalação de dependências exigem ação explícita. A ponte valida o ID do arquivo e o aplicativo de destino com o Steamworks.

Se o cliente informar um AppID diferente de 431960, a ponte consulta a lista de inscrições da conta para o Wallpaper Engine e acompanha a instalação na biblioteca desse aplicativo. A Steam pode recusar a escrita mesmo quando a busca funciona. O Quickintosh mostra a recusa sem abrir outra tela de login. A ponte não lê cookies nem armazena credenciais.

O Liquid Glass usa quadros do renderizador no diretório de execução da sessão. Cada saída compartilha um leitor entre os painéis do processo. O intervalo inicial de amostragem é calculado para até 15 quadros por segundo, com o maior lado reduzido a 960 pixels para o vidro. Apenas o quadro de referência é gravado no cache persistente para cores e prévia. A reprodução do papel de parede segue seu próprio limite de FPS.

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

A integração usa o [motor genérico 0.9.13](https://github.com/WallpaperEngineLover/linux-wallpaperengine-kde/releases/tag/v0.9.13), a distribuição [Steamworks do WE Manager](https://github.com/WallpaperEngineLover/we_manager/tree/dc17ad38bf2c875f37fa072aaf281efaeb484c1e/patches/steamworks-vote) e o padrão de prévia estática do [shell de referência](https://github.com/dhrruvsharma/shell). As duas transferências de binários têm hashes fixos em Nix. O pacote opcional não inclui o conteúdo comercial do Wallpaper Engine.

O arquivo `status-<saída>.json` no cache registra a confirmação ou falha do renderizador. O serviço guarda até 32 quadros para as superfícies de vidro e as cores do sistema. Uma miniatura válida não garante compatibilidade de scripts, efeitos ou áudio. O conteúdo das pastas Steam permanece inalterado durante a leitura e a reprodução.
