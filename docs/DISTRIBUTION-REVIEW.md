# Revisão de distribuição do Quickintosh

Este roteiro complementa o [registro de terceiros](../THIRD_PARTY.md). Ele distingue a revisão do código no Git da preparação de pacotes binários. Um build bem-sucedido, por si só, não comprova permissão de redistribuição.

## Origem e compatibilidade

- Confira o repositório e a revisão da base em [SOURCES.json](../upstream/SOURCES.json). Preserve os avisos de autoria, os termos de licença, as datas e as alterações dos componentes adaptados. Registre as alterações locais no histórico e na documentação que acompanha o pacote.
- Confira o widget de música, o instalador, a navegação dos Ajustes e o contorno da tela bloqueada. Compare as cópias da licença MIT com os avisos das respectivas versões de origem.
- Confira as variantes de [Prism](../modules/quickintosh/rendering/glass/) para painéis e busca. Verifique o código do efeito, o desfoque e a captura separadamente. A pasta de avisos históricos da base documenta apenas as versões anteriores.
- Use o [mapa dos módulos](ARCHITECTURE.md) para localizar os integradores do Quickintosh. Ao mover uma pasta, atualize a receita Nix, testes, referências em scripts e documentação. Preserve nomes antigos usados para migrar atalhos, preferências, associações de arquivos e políticas de autenticação.
- No README principal e nas apresentações em inglês, português e espanhol, confira os links para as licenças. Execute `python tools/presentation/build_readme.py` duas vezes e confira se a segunda execução mantém os arquivos inalterados.

## Pontos a verificar antes de distribuir binários

| Grupo | Evidência a reunir |
| --- | --- |
| Shell, Dock e Spotlight | Revisão exata, licença da base, avisos de alterações e código correspondente aos binários, incluindo os scripts usados na compilação. |
| Shaders | As duas variantes do Prism são geradas a partir de `Prism.frag`. Há dois substitutos em `modules/quickintosh/rendering/shaders/`. Confira os cinco arquivos abaixo antes de empacotar. |
| Tipografia | Compare os hashes dos dez arquivos dos widgets com o manifesto e inclua as licenças OFL. Verifique separadamente San Francisco, Apple Color Emoji, Lucide e as fontes da página web. |
| Recursos gráficos e áudio | Registre a origem e a permissão para cada conjunto de ícones, cursores, fundos, sons e toques. A licença de um conversor ou tema não resolve automaticamente os direitos de todas as artes incluídas. |
| Configurações pessoais | Confira os arquivos adicionados ao índice e os destinos dos links simbólicos. Exclua cópias privadas, credenciais, caches, configurações pessoais e capturas não destinadas à publicação. |

Em `upstream/quickintosh/assets/shaders/`, a revisão não encontrou fontes de nome correspondente para `grxframe.frag.qsb`, `lgxframe.frag-0.1.6.qsb`, `lgxframe.frag.qsb`, `lgxframe.vert.qsb` e `vertex.vert.qsb`. O primeiro é referenciado por `GlassRim.qml`. Não houve referência direta aos demais nos arquivos QML e JavaScript do pacote inspecionado. A busca por nome não exclui geração indireta. Localize e documente a fonte e os termos aplicáveis ou substitua o componente antes de distribuir um pacote que dependa dele. Exclua recursos sem autorização de redistribuição.

## Testes reproduzíveis

Execute na raiz do repositório com um diretório de saída livre.

```sh
nix build .#arch --out-link result-audit
export QUICKINTOSH_TEST_SOURCE="$PWD/result-audit/shell"
python tests/test_distribution_notices.py
python tests/test_wallpaper_files.py
python tests/test_menubar_session_start.py
PYTHONPATH=tests python -m unittest test_browser_bind test_legacy_glass test_defaults
git diff --check
```

Para o teste gráfico, use um compositor Wayland privado, HOME e XDG_RUNTIME_DIR temporários em `/tmp` e um barramento D-Bus isolado. Defina `QUICKINTOSH_TEST_QS` com o caminho do Quickshell compatível. Execute `python tests/check_wallpaper_strips.py` em 100%, 125%, 150% e 200%. Defina `QUICKINTOSH_REVIEW_DIR` para salvar capturas com grim.

Confirme uma folga de pelo menos 10 px lógicos entre a legenda e a barra, a última miniatura alcançável, reticências em nomes longos e nenhuma barra horizontal quando todos os itens couberem. Confira a restauração em diretório temporário antes da troca de perfil. Compare o diagnóstico e as preferências antes e depois da ativação.
