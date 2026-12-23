# Como contribuir com o Quickintosh

[English](../../CONTRIBUTING.md) · Português · [Español](es.md)

Você pode começar com um relato de bug que outra pessoa consiga reproduzir, uma instrução de instalação mais clara ou a tradução de um menu.

## Reportar um bug ou sugerir um recurso

Pesquise nas [issues existentes](https://github.com/Quickintosh/quickintosh/issues). Se conseguir reproduzir um problema já relatado, acrescente suas observações na mesma conversa.

- Para [reportar um bug](https://github.com/Quickintosh/quickintosh/issues/new?title=%5BBug%5D%20), descreva o mínimo de passos para reproduzi-lo. Informe o resultado esperado, o que aconteceu, a distribuição, o método de instalação e a versão ou o commit do Quickintosh. Para problemas de imagem, inclua GPU, driver, escala e número de monitores.
- Para [sugerir um recurso](https://github.com/Quickintosh/quickintosh/issues/new?title=%5BFeature%5D%20), explique o que quer fazer, onde encontra dificuldade e como a mudança ajudaria. Se for útil, inclua um exemplo ou esboço.

As issues são públicas. Revise cada trecho de log antes de enviar. Substitua nomes, caminhos pessoais, nomes de máquinas, endereços IP e URLs privadas por exemplos. Remova tokens, cookies, chaves, dados de contas e mensagens privadas. Recorte capturas para ocultar notificações. Nunca envie o perfil completo ou todas as variáveis de ambiente.

## Alterar e testar o código

Crie um fork, clone-o e abra uma branch para a mudança a partir da `main` atualizada. Por exemplo, execute `git switch -c fix/menu-label`. A interface fica em [shell/src](../../shell/src), o QuickGaming em [modules/quickintosh/gaming](../../modules/quickintosh/gaming) e os componentes nativos e a integração com o sistema em [modules/quickintosh](../../modules/quickintosh). O [modules/rice.nix](../../modules/rice.nix) compila tudo. Veja a [arquitetura](../ARCHITECTURE.md).

Reproduza o problema, adicione um teste de regressão quando possível, aplique a correção e repita os mesmos passos. Na raiz do repositório, execute os testes correspondentes à mudança.

| Área | Comando |
| --- | --- |
| Instalador do Arch | `python3 tests/test_arch_installer.py` |
| Atualizações | `python3 tests/test_system_updates.py` |
| App Store | `python3 tests/test_app_store.py` |
| Traduções da interface | `python3 tests/test_shell_localization.py` |
| Galeria de contribuidores (Pillow) | `python3 tests/test_contributors.py` |
| Pacote do Arch com Nix | `nix build .#arch` |

Consulte os [testes de integração contínua](../../.github/workflows/tests.yml) para outras verificações. Teste o desktop em sessão isolada e com uma pasta pessoal temporária. Use o Hyprland e o plugin do mesmo pacote. Siga as instruções para [Arch](../ARCH.md) ou [NixOS](../REPRODUCING.md). A compilação por si só não valida a parte gráfica nem o login no equipamento.

## Traduzir ou melhorar a documentação

Para textos da interface, edite os catálogos em [shell/src/assets/i18n](../../shell/src/assets/i18n). Cada chave precisa de uma entrada em `en.json`, `pt_BR.json` e `es.json`. Preserve os prefixos de contexto como `clipboard::`, os marcadores como `%1` e as sequências como `\n`. Confira o texto na tela nos três idiomas.

Para corrigir a apresentação, atualize as versões em [inglês](../presentation/en.md), [português](../presentation/pt.md) e [espanhol](../presentation/es.md) e o [README](../../README.md). Edite a navegação e os créditos compartilhados em [build_readme.py](../../tools/presentation/build_readme.py). Execute `python3 tools/presentation/build_readme.py`, revise as diferenças e verifique links e imagens na prévia do Markdown. Mantenha edições manuais fora dos marcadores de contribuidores.

## Abrir um pull request

Inclua no commit apenas os arquivos relevantes, envie a branch ao seu fork e [abra um pull request](https://github.com/Quickintosh/quickintosh/compare) para a `main`. Vincule a issue, explique a mudança e informe comandos, resultados e o que não conseguiu testar. Para mudanças visuais, inclua capturas de antes e depois nos temas claro e escuro.

## Como funciona o reconhecimento

O [GitHub Actions](../../.github/workflows/update-contributors.yml) atualiza a galeria diariamente com IDs, nomes de usuário e avatares públicos do GitHub. Autores de commits reconhecidos pelo GitHub e de pull requests incorporados à `main` aparecem em **Código e documentação**, incluindo quem traduziu textos. Os demais autores de issues públicas aparecem em **Ideias e relatos**. Cada pessoa aparece uma vez, em ordem alfabética, com prioridade para código. Bots, issues com as etiquetas `spam` ou `invalid`, estrelas e forks não contam. Se seu perfil continuar ausente após uma atualização, confira se o GitHub vinculou o commit à sua conta e compartilhe o link público do commit ou da issue.
