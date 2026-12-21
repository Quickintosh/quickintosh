# Quickintosh — Mission Control Tahoe, Stage Manager e Mesa e Dock

## Objetivo

Reformular o gerenciamento de janelas do Quickintosh para reproduzir com máxima fidelidade o comportamento do macOS, utilizando a imagem 6 como referência visual principal do Tahoe e as demais imagens como referência funcional.

Analisei os capítulos e as prévias visuais do vídeo enviado (https://www.youtube.com/watch?v=5Em76-OkRxw&t=722s), amostradas a cada dez segundos. As legendas estavam indisponíveis, portanto a narração completa não foi verificada. As funcionalidades serão complementadas pela documentação oficial da Apple (https://support.apple.com/pt-br/guide/mac-help/mh14112/mac).

## 1. Mesa e Dock

### Stage Manager

Reorganizar as configurações existentes em Ajustes do Sistema → Mesa e Dock, seguindo a imagem 1.

- Interruptor principal para ativar e desativar o Stage Manager.
- Botão Personalizar… que abre uma janela modal centralizada e móvel pelo cabeçalho.
- Prévia da mesa ativa com o papel de parede, quatro miniaturas inclinadas à esquerda e janelas lisas. O Dock mostra até seis aplicativos fixados na ordem original. Para vídeos, usar um quadro estático.
- Interruptor Aplicativos recentes.
- Interruptor Itens da mesa.
- Seletor Mostrar janelas de um aplicativo, com as opções Todas de uma vez e Uma por vez.
- Fechar por OK ou Escape, preservando as mudanças já aplicadas. No modo escuro, usar fundo `#1C1C1E` e cartão `#2B2B2D`.

Sincronizar as alterações imediatamente com a Central de Controle e preservar as preferências existentes.

### Navegador padrão

Adicionar a opção Navegador padrão, seguindo a imagem 2.

- Exibir o ícone PNG de cada navegador no campo e na lista do seletor compartilhado com Posição na tela e Stage Manager.
- Destacar a opção sob o ponteiro ou o foco do teclado com a cor principal do papel de parede. Manter a marca à direita da opção selecionada e ajustar o contraste do texto e da marca.
- Listar os navegadores instalados compatíveis com HTTP e HTTPS.
- Aplicar a escolha às associações reais do sistema.
- Sincronizar com os ajustes de aplicativos padrão e o atalho de navegador existentes.
- Tratar desinstalações e falhas de associação sem apresentar uma seleção incorreta.

## 2. Mission Control — visual Tahoe

Reconstruir a apresentação visual do Mission Control utilizando a imagem 6 como referência de proporções, transparência e composição.

Barra superior — Translúcida, integrada ao papel de parede e com acabamento Liquid Glass
Mesas — Miniaturas reais centralizadas, com nomes abaixo
Mesa ativa — Contorno azul discreto e arredondado
Nova mesa — Botão circular à direita
Remover mesa — Botão circular no canto superior esquerdo da miniatura durante o hover
Janelas — Pré-visualizações proporcionais, com cantos arredondados e sombras naturais
Dock — Visível, funcional e com acabamento Tahoe
Fundo — Papel de parede reconhecível, preservando cores e luminosidade

### Barra adaptativa aprovada

- Ao abrir pelo teclado ou gesto, apresentar inicialmente os nomes das mesas, como na imagem 3.
- Ao aproximar o cursor da região superior, expandir suavemente para as miniaturas das imagens 5 e 6.
- Expandir automaticamente durante o arraste de janelas.
- Recolher quando o ponteiro sair da região e nenhuma operação estiver em andamento.
- Manter o botão de criação acessível nos dois estados.
- Ocultar a Dynamic Island no monitor do Mission Control e restaurá-la ao sair.
- Centralizar o botão de criação na altura da faixa e o ícone PNG dentro do círculo.
- Usar uma transição reversível de 280 ms para expandir e 240 ms para recolher. Escalar as miniaturas proporcionalmente a partir do topo e mover os nomes e as janelas em sincronia.
- Destacar a miniatura sob o ponteiro em branco, preservando as janelas e o papel de parede da mesa atual. Tab permite pré-visualizar outra mesa pelo teclado.

### Organização e animações

- Distribuir as janelas aproveitando a área disponível e preservando suas proporções e posições relativas.
- Evitar sobreposições, cortes e espaços excessivos.
- Ao passar o ponteiro sobre uma janela, exibir o nome e destacar o contorno com a cor principal do papel de parede. Ocultar o contorno durante o arraste.
- Animar cada janela desde sua posição real até sua posição no Mission Control.
- Fazer a transição inversa ao sair.
- Respeitar as configurações de redução de movimento e transparência.
- Utilizar exclusivamente arquivos PNG para ícones de interface.

## 3. Funcionalidades do vídeo

01:48 Ativação, personalização e gerenciamento de grupos do Stage Manager
07:38 Visão geral das janelas e seleção pelo Mission Control
08:38 Criação e gerenciamento de múltiplas mesas
10:34 Atribuição de aplicativos pelo menu contextual do Dock
12:01 Papel de parede individual por mesa (na referência). O Quickintosh usa o mesmo fundo em todas as mesas.
13:00 Exclusão de mesas e transferência das janelas
14:17 Atalhos de teclado
15:52 Gestos do trackpad
16:18 Acesso às opções pelo clique secundário

### Mesas e janelas

- Criar até 16 mesas pelo Mission Control, preservando áreas especiais existentes do Quickintosh.
- Criar mesas vazias sem trocar automaticamente de mesa.
- Arrastar janelas entre mesas ou até o botão de criação.
- Reordenar as miniaturas por arraste, preservando a identidade de cada mesa.
- Exibir aplicativos em tela cheia como espaços independentes, identificados pelo nome.
- Permitir sair da tela cheia pela respectiva miniatura.
- Transferir janelas para uma mesa vizinha ao excluir uma mesa.
- Impedir a exclusão da última mesa comum.
- Selecionar uma janela para fechar o Mission Control e restaurar seu foco.
- Cancelar operações com Escape, preservando o estado anterior.
- Usar o mesmo papel de parede em todas as mesas e suas miniaturas. Ao migrar, adotar o fundo da Mesa 1 e preservar os ajustes por monitor.

### Atribuição de aplicativos

Adicionar ao menu contextual do Dock o submenu Opções → Atribuir a.

- Todas as Mesas
- Esta Mesa
- Nenhuma

Persistir a associação por identidade do aplicativo, inclusive após reinicializações. Atualizar as associações quando uma mesa for removida e respeitar movimentações manuais de janelas.

### Stage Manager

- Alternar entre grupos pelas miniaturas laterais.
- Agrupar e separar janelas por arraste.
- Preservar posição e tamanho das janelas ao alternar grupos.
- Revelar aplicativos recentes pela borda esquerda quando estiverem ocultos.
- Mostrar corretamente as janelas dos grupos no Mission Control.
- Restaurar todas as janelas ao desativar o recurso.

### Atalhos e gestos

Implementar os equivalentes do macOS no perfil de teclado correspondente, preservando atalhos personalizados.

- Control + ↑ para Mission Control.
- Control + ↓ para janelas do aplicativo atual.
- Control + ←/→ para alternar mesas.
- F3 para Mission Control, quando disponível.
- Gestos verticais para abrir e fechar a visão geral.
- Gestos horizontais para alternar mesas.

## 4. Integração técnica

- Trabalhar no repositório /home/caz/quickintosh, usando QML, Quickshell e Hyprland.
- Evoluir os componentes existentes de workspace-overview, mantendo uma fonte compartilhada de dados para Mission Control, Dock, indicadores e Central de Controle.
- Reutilizar o serviço de papéis de parede por monitor e o backend de associações de aplicativos.
- Adicionar persistência para ordenação das mesas e atribuição de aplicativos, mantendo compatibilidade com as configurações atuais.
- Preservar os modos de janelas existentes, áreas especiais, múltiplos monitores e escalas diferentes.
- Evitar capturas contínuas e processamento desnecessário quando o Mission Control estiver fechado.
- Atualizar traduções e recursos visuais pelos mecanismos existentes do projeto.

## 5. Validação e entrega

- Executar os testes existentes de Mission Control, Stage Manager, Dock, navegador padrão e papéis de parede.
- Adicionar testes para criação, remoção, reordenação, arraste, atribuição de apps, tela cheia e recuperação de foco.
- Validar visualmente mesas vazias, uma janela, várias janelas, múltiplas mesas e diferentes resoluções.
- Comparar capturas dos estados recolhido e expandido com as seis referências.
- Testar os temas claro e escuro, acessibilidade e interrupção de animações.
- Realizar os testes gráficos em compositor isolado, sem interferir na sessão atual do usuário.
- Executar o build do Quickintosh, corrigir regressões, revisar as alterações, criar commit e fazer push ao GitHub.
- Informar o hash enviado e quaisquer testes físicos ou funcionalidades que não puderem ser verificados.

## 6. Goal e autorização

Plano completo aprovado pelo usuário. A barra adaptativa também foi aprovada.

Assim que a execução estiver liberada, criar o goal contendo o texto integral deste plano, incluindo funcionalidades, referências, critérios de validação e entrega. Verificar o conteúdo registrado para garantir que o objetivo não tenha sido substituído por res, um resumo incompleto ou outro marcador.
