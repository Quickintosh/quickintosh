# Quickintosh Tahoe · validação dos Ajustes

## Atalhos

O [relatório por ação](../../SHORTCUT-AUDIT.md) compara os dois mapas de fábrica do perfil macOS com todas as capacidades da simulação Lua. Foram 198 registros, incluindo gestos e eventos de soltura, com 42 alterações. Nenhuma combinação duplicada para o mesmo evento apareceu no modelo. Os testes também exercitaram o perfil Classic, as personalizações, a restauração individual, a troca entre dois atalhos e a recuperação de falhas. A troca de perfil usa a função de bindings do compositor. Não foi feita uma troca na sessão gráfica do usuário.

Em 1.000 consultas com 248 entradas no Node, o percentil 95 da filtragem foi 0,142 ms e a consulta mais lenta levou 8,42 ms. A medição começa após a indexação e termina antes do desenho pelo Qt.

## Som

O ambiente de teste usou um servidor PipeWire privado, WirePlumber em modo de política, uma entrada sintética e uma saída virtual. Os nove testes de áudio passaram. O teste do serviço usou dois clientes de captura, Call e Private, cada qual com uma fonte de reprodução diferente. Verificamos duas rotas, a saída do cliente dos Ajustes, a desconexão de uma chamada e a volta das duas rotas após recriar a captura. Também verificamos a troca do destino de Music para uma segunda saída, a volta ao padrão pelo metadado target.object e a remoção da segunda saída. A política de novo login foi testada pela serialização e leitura das preferências sem autorização.

Os testes não incluem uma chamada de Discord real, dispositivos Bluetooth ou HDMI físicos, nem reinicialização do computador. A identidade de captura depende dos metadados do cliente. Destinos indistinguíveis ficam indisponíveis. Uma reinicialização do serviço exige nova autorização mesmo dentro da sessão.

## Armazenamento

Uma amostra de / retornou 462.432.124.928 bytes totais, 403.024.953.344 usados, 35.841.634.304 disponíveis e 23.565.537.280 reservados. Os três valores exibidos por df -B1 coincidiram. Em uma amostra do diretório dos Ajustes, du -sx -B1 e o analisador contabilizaram os mesmos 471.040 bytes. A suíte temporária verificou arquivos esparsos, hard links, links simbólicos, limites de montagem, exclusão de nuvem, alterações, cancelamento e restauração do índice anterior. Os testes reais de Lixeira usaram arquivos descartáveis de uma pasta pessoal temporária.

A análise é iniciada por volume. A atualização revisita os metadados e grava as linhas alteradas. Os blocos compartilhados por reflinks, snapshots e áreas inacessíveis não podem ser atribuídos com exatidão a um proprietário usando stat. A lista de limpeza ordena estimativas por tamanho. Mover arquivos para a Lixeira preserva os dados até o esvaziamento no Finder. O inventário de aplicativos usa os métodos reconhecidos pela Ilha Dinâmica. O Nix valida a disponibilidade dos caminhos e mantém as gerações. Não houve varredura completa dos dados pessoais, coleta de lixo real, desinstalação ou teste privilegiado.

## Capturas do ambiente privado

O compositor Sway sem tela física usou uma pasta pessoal, um diretório de execução e um barramento D-Bus temporários. Os atalhos da simulação foram fornecidos ao painel por um substituto de hyprctl. As capturas mostram o perfil padrão de uma instalação nova. A configuração pessoal permaneceu intacta. As imagens registram a revisão anterior ao ajuste final da tradução de Super Workspaces e à sincronização do volume no fim do arraste.

| Idioma e escala | Teclado | Som | Compartilhamento | Armazenamento |
|---|---|---|---|---|
| Português, escuro, 125% | [Teclado](pt_BR/shortcuts.png) | [Som](pt_BR/sound.png) | [Misturas](pt_BR/audio-share.png) | [Disco](pt_BR/storage.png) |
| Español, claro, 115% | [Teclado](es/shortcuts.png) | [Sonido](es/sound.png) | [Mezclas](es/audio-share.png) | [Disco](es/storage.png) |
| English, light, 100% | [Keyboard](en/shortcuts.png) | [Sound](en/sound.png) | [Mixes](en/audio-share.png) | [Disk](en/storage.png) |
