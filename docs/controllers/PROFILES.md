# Perfis

Abra **Ajustes → Controles de jogos → [seu controle] → Perfis**. O primeiro campo indica qual perfil está em vigor. Escolher um nome na lista permite trabalhar com ele. Para usá-lo imediatamente, escolha **Substituição temporária → Aplicar**. Para voltar à seleção automática, escolha o padrão e limpe a substituição.

## Restaurar no QuickGaming

Abra o perfil ativo e escolha **Restaurar padrões**. A tela começa em **Cancelar**. Ao confirmar, você tem 15 segundos para testar antes de salvar. Um perfil compartilhado também pode ser usado em outro controle. Duplique o perfil primeiro se quiser manter uma cópia das preferências.

## Configurar uma regra

1. Ajuste os botões, as curvas e as opções de navegação do controle.
2. Informe um nome de até 60 unidades UTF-16 e use **Salvar ajustes atuais → Criar**. Dê nomes diferentes a configurações que precisam evoluir separadamente.
3. Selecione o novo perfil e, em **Perfis automáticos**, escolha o alcance. O alcance pode ser o controle, o controle neste modo, a mesa, o QuickGaming, todos os dispositivos, um jogo ou um aplicativo.
4. Para aplicativo, informe o ID da janela em foco. Para jogo, use o identificador da biblioteca, por exemplo `steam:1234`. Também é possível escolher um perfil na ficha do jogo.
5. Aplique e confira o perfil ativo no contexto desejado. Para remover só a regra, escolha o padrão e limpe o mesmo alcance.

A seleção manual dura enquanto o dispositivo permanecer conectado ao gerenciador ou até ser limpa. A aplicação de uma nova regra nesse controle também limpa a seleção temporária. A Central de Controle altera a seleção temporária. Perfis nomeados podem ser compartilhados. Ajustar uma curva ou um botão enquanto um perfil está ativo altera esse perfil. Duplique-o antes de fazer mudanças exclusivas para um dispositivo.

## Ajustar pelo QuickGaming

Abra **Controles → seu controle → Perfis**. Selecione **Novo perfil**, dê um nome e confirme no teclado. Na lista, a marca **Em uso** identifica o perfil aplicado. Abra um nome para usá-lo até desconectar, editar botões, renomear, duplicar, exportar ou excluir. Ao editar os botões de outro perfil, o QuickGaming ativa esse perfil temporariamente. Para desfazer essa escolha, use **Usar perfis automáticos**.

Em **Perfis automáticos → Jogo**, escolha uma entrada da biblioteca ou informe o ID. O nome e a arte vêm do catálogo local. Escolha o perfil, confira a regra anterior e confirme em **Salvar regra**. A opção **Remover regra** mantém o perfil. Se a ficha do jogo definir outro perfil, a tela avisa sobre a precedência. A exclusão de um perfil também remove as regras associadas a ele.

Para importar, escolha um JSON. A prévia permite revisar o nome e o número de atribuições antes de gravar uma cópia. Voltar descarta a prévia. O arquivo exportado preserva os ajustes do perfil e deixa as regras de jogos e dispositivos neste computador. Nomes iguais identificam cópias distintas. Renomeie uma delas para diferenciá-las na lista.

## Ordem de escolha

A primeira correspondência válida vence.

| Prioridade | Origem |
| --- | --- |
| 1 | Substituição temporária do controle |
| 2 | Perfil escolhido na ficha da partida, depois a regra para o ID do jogo |
| 3 | Aplicativo ativo |
| 4 | Controle no contexto atual, depois controle em qualquer contexto |
| 5 | Mesa ou QuickGaming |
| 6 | Global |
| 7 | Valores do dispositivo, migração das preferências antigas ou padrões |

A identificação persistente usa um resumo local quando há uma identidade confiável. Dispositivos idênticos sem identificação persistente recebem posições separadas por modelo e ordem de conexão. Conectar esses aparelhos na ordem inversa pode trocar a associação na próxima sessão. Confira a numeração antes de uma partida local.

O mapa de entradas físicas, o número de jogador, o nome local e a calibração individual não são regras globais. A calibração de centro e alcance salva para o controle tem precedência sobre a curva compartilhada. O mapeamento de saída do [jogo gerenciado](BACKENDS.md) pertence à ficha do jogo.

## Transferência e recuperação

**Exportar** grava o perfil nomeado selecionado em JSON. **Importar** cria um perfil independente. O arquivo de transferência v3 contém nome e valores. Inclui gestos, resposta dos eixos, navegação, vibração, movimento e iluminação. Só são aceitos campos, faixas, gestos e saídas conhecidos. Arquivos v1 e v2 são migrados. O limite de leitura é 8 KiB. Excluir um perfil remove suas associações. Restaurar padrões sobrescreve as preferências ativas. Faça uma exportação antes de redefinir um perfil compartilhado.

O utilitário do repositório pode transferir os valores em vigor por número de jogador. A importação pela ferramenta aplica os valores à configuração ativa. Para criar outro perfil, use a interface. Feche as superfícies de jogo e desligue a navegação da mesa para deixar o gerenciador em observação antes de importar ou redefinir.

```sh
python3 tools/controller_profiles.py export 1 --name Sala > sala.json
python3 tools/controller_profiles.py import 2 < sala.json
python3 tools/controller_profiles.py reset 2
```

Use `--navigation-only` para o subconjunto antigo v2. A base local completa fica em `$XDG_CONFIG_HOME/quickintosh/controllers-v3.json`, normalmente `~/.config/quickintosh/controllers-v3.json`. Ela é privada e contém identificadores locais. Evite distribuí-la. O gerenciador lê o antigo `controller-navigation-v1.ini` como último recurso. Uma gravação concorrente, um arquivo inválido ou um link simbólico interrompe a escrita para preservar os dados. Veja [recuperação](TROUBLESHOOTING.md).
