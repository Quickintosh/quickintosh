# Quickintosh — Native Game Controller Support & Gaming Experience

## 1. Visão geral

O Quickintosh passará a oferecer um ecossistema nativo de controles, com gerenciamento de acessórios, configuração visual, remapeamento avançado, navegação integral pela shell e uma experiência própria de entretenimento para telas grandes.

A implementação preservará a identidade visual do Quickintosh Tahoe, utilizando sua infraestrutura de Liquid Glass, componentes QML, animações, configurações e serviços existentes.

A experiência terá três contextos principais.

| Contexto | Experiência |
|---|---|
| **Desktop Mode** | Desktop tradicional, gerenciamento de controles e navegação opcional por gamepad. |
| **Gaming Mode** | Interface própria em tela cheia, biblioteca unificada e navegação integral pelo controle. |
| **Gaming Overlay** | Acesso rápido aos controles, configurações e recursos da shell durante jogos. |

### Decisões confirmadas

- Primeira rodada de desenvolvimento contemplando PlayStation, Xbox, Nintendo e controles genéricos, sem preferência exclusiva por fabricante.
- Remapeamento externo ativado por jogo, preservando a compatibilidade padrão com Steam Input.
- Gaming Mode aberto no monitor ativo, com possibilidade de selecionar outro monitor nas configurações.
- Tela inicial orientada a **Continuar jogando**, destacando o último jogo e os recentes.
- Botão Home, Guide ou PS para abrir o overlay quando houver roteamento seguro e exclusivo.
- Nenhum commit sem autorização explícita posterior.
- Nenhuma publicação externa ou ativação da shell de produção durante o desenvolvimento sem autorização.

---

## 2. Resultado da auditoria do Quickintosh

### 2.1 Estado do projeto

A auditoria considerou o [repositório oficial](https://github.com/Quickintosh/quickintosh), o [site oficial](https://quickintosh.github.io/), a documentação, o checkout local e a árvore QML final montada pelo Nix.

O inventário local contém aproximadamente 49 mil arquivos rastreados, incluindo 580 arquivos QML e 788 arquivos Python. Foram examinados os pontos de integração relevantes, as dependências, os contratos visuais e os mecanismos de inicialização.

| Item | Estado encontrado |
|---|---|
| Branch local | `main` |
| Revisão local | `f31b08b5` |
| Alterações locais não commitadas | Nenhuma |
| Commits locais sobre a referência Git local | 12 |
| Base gráfica | Qt 6, QML e Quickshell |
| Compositor | Hyprland modificado pelo Quickintosh |
| Empacotamento | Nix Flakes, NixOS e bundle para Arch |
| Integrações | Python, JavaScript, QML e componentes C++ |
| Renderização | Liquid Glass, shaders e componentes Qt nativos |
| Idiomas efetivamente suportados | Inglês, português brasileiro e espanhol |
| Licenciamento principal | GPLv3, com licenças individuais para dependências e recursos |

Também identifiquei uma [alteração remota de instalação e GPU](https://github.com/Quickintosh/quickintosh/commit/4cc97c21e67fceefc3e03c00040255242a086d3b) ausente da árvore local. A implementação preservará os trabalhos locais e verificará a compatibilidade com essa revisão, sem executar merge ou rebase automaticamente.

### 2.2 Recursos que já existem e serão aproveitados

| Subsistema | Situação atual | Integração planejada |
|---|---|---|
| System Settings | Catálogo, busca, preferências e backend de ações | Nova seção de controles e ampliação da página de jogos |
| Dynamic Island | Rosa, prioridades, atividades, acessórios e alertas | Atividades nativas de controles |
| Control Center | Galeria editável, módulos, materiais e navegação | Módulo configurável de controles |
| Bluetooth | Quickshell.Bluetooth, descoberta e gerenciamento | Pareamento e reconexão integrados |
| Baterias | UPower, periféricos, alertas e Batteries Shelf | Estado centralizado de acessórios |
| Dock | Registro e identificação de aplicativos | Foco espacial e ativação por controle |
| Spotlight | Busca, categorias, resultados e navegação por teclado | Navegação por gamepad e teclado virtual |
| Launchpad | Grade, categorias e pesquisa | Seleção espacial e troca de categorias |
| Window Switcher | Seleção, confirmação e cancelamento | Integração ao controle e overlay |
| Steam | Leitura de bibliotecas, manifests, IDs e ícones | Ampliação para biblioteca unificada |
| Notificações | Roteamento, prioridades e Não Perturbe | Eventos de controles contextualizados |
| Widgets | Registro, tamanhos e preferências | Widget de baterias de acessórios |
| Action Ring | Menu radial e geometria reutilizável | Menus radiais configuráveis |
| Renderização | Materiais, shaders, sombras e animações | Novos componentes visuais nativos |
| Internacionalização | Catálogos centralizados | Tradução integral das novas interfaces |

A arquitetura de montagem está documentada em [ARCHITECTURE.md](https://github.com/Quickintosh/quickintosh/blob/main/docs/ARCHITECTURE.md).

### 2.3 Descoberta importante sobre o Game Mode atual

O Quickintosh já possui um `GameMode.qml`, uma página de jogos nas configurações, um módulo no Control Center e o atalho `Super + Alt + G`.

Esse recurso atualmente modifica aspectos como efeitos visuais, perfil energético e comportamento do desktop.

A nova implementação separará os dois conceitos.

| Recurso | Responsabilidade |
|---|---|
| **Desempenho em jogos** | Funcionalidade existente de otimização da sessão |
| **Gaming Mode** | Nova experiência de entretenimento e biblioteca |
| **Gaming Overlay** | Painel rápido sobre jogos |

O atalho atual, os identificadores públicos e a compatibilidade com configurações existentes serão preservados.

Entrar no Gaming Mode não modificará automaticamente o perfil energético, o compositor ou as preferências de desempenho.

### 2.4 Estado do hardware encontrado

A inspeção local encontrou suporte de sistema para dispositivos de entrada, Steam e Gamescope disponíveis, além de `/dev/uinput`.

Não foram encontrados controles físicos identificados pelo udev durante a auditoria. Também não foi encontrado um executável do InputPlumber disponível na sessão.

Isso permite planejar e posteriormente executar testes virtuais completos, mantendo a validação física devidamente separada.

---

## 3. Pesquisa técnica e seleção de tecnologias

### 3.1 Tecnologias adotadas

| Tecnologia | Decisão | Justificativa |
|---|---|---|
| **SDL3** | Backend principal | Compatibilidade, hotplug, mapeamentos, sensores, bateria e feedback |
| **SDL GameControllerDB** | Banco complementar | Ampliação da compatibilidade com modelos genéricos |
| **Linux Input Subsystem** | Base nativa | Drivers, identificação e capacidades do kernel |
| **libudev** | Integração direta | Detecção de hardware orientada a eventos |
| **libevdev** | Backend complementar | Dispositivos especializados e diagnóstico |
| **InputPlumber** | Integração opcional avançada | Composição, dispositivos virtuais e roteamento |
| **BlueZ** | Reutilização da integração existente | Bluetooth e informações de acessórios |
| **UPower** | Reutilização | Baterias e carregamento |
| **Qt 6 e QML** | Interface principal | Consistência com o Quickintosh |
| **C++** | Processamento de entradas | Baixa latência interna e isolamento da interface |
| **Python** | Integrações auxiliares | Biblioteca, migrações, ferramentas e testes |
| **Gamescope** | Opcional por jogo | Execução aninhada e cenários específicos |

### 3.2 SDL3 como backend principal

A [API Gamepad do SDL3](https://wiki.libsdl.org/SDL3/CategoryGamepad) oferece a melhor base universal entre as alternativas avaliadas para a arquitetura atual.

Serão utilizadas suas interfaces de gamepad padronizado e joystick bruto, incluindo identificação, hotplug, botões, eixos, sensores, touchpads, LEDs e vibração.

O Nixpkgs fixado pelo Quickintosh fornece [SDL 3.4.14](https://github.com/NixOS/nixpkgs/blob/9fbb54b33e91ee4ca368e35a78e0613c720600b3/pkgs/by-name/sd/sdl3/package.nix). A pesquisa também encontrou a [versão 3.4.22](https://github.com/libsdl-org/SDL/releases/tag/release-3.4.22).

A estratégia será avaliar a revisão mais recente isoladamente, mantendo o restante do `flake.lock` estável. A versão escolhida ficará reproduzível e coberta pelos testes.

Alguns cuidados específicos serão obrigatórios.

- Consultar [capacidades reais do dispositivo](https://wiki.libsdl.org/SDL3/SDL_GetGamepadProperties).
- Diferenciar vibração tradicional, vibração de gatilhos e resistência adaptativa.
- Utilizar os rótulos físicos fornecidos pelo SDL quando disponíveis.
- Respeitar controles gerenciados pelo Steam Input.
- Evitar ativar automaticamente modos HID avançados que possam alterar o comportamento do dispositivo.

Esse último cuidado é especialmente importante porque os [relatórios avançados do SDL](https://wiki.libsdl.org/SDL3/SDL_HINT_JOYSTICK_ENHANCED_REPORTS) podem exigir que controles PlayStation sejam desligados e ligados novamente para retornar ao modo anterior.

### 3.3 InputPlumber

O [InputPlumber](https://github.com/ShadowBlip/InputPlumber) será o backend avançado preferencial para sistemas compatíveis.

O projeto disponibiliza dispositivos compostos, capacidades, perfis, destinos virtuais e interceptação por D-Bus.

O Nixpkgs utilizado contém a [versão 0.78.1](https://github.com/NixOS/nixpkgs/blob/9fbb54b33e91ee4ca368e35a78e0613c720600b3/pkgs/by-name/in/inputplumber/package.nix). A pesquisa encontrou também a [versão 0.86.0](https://github.com/ShadowBlip/InputPlumber/releases/tag/v0.86.0).

A integração verificará as interfaces disponíveis em tempo de execução, considerando diferenças entre versões.

Será utilizado para:

- Remapeamento externo avançado.
- Criação de controles virtuais.
- Composição de dispositivos.
- Joy-Cons combinados.
- Controle de entradas durante overlays.
- Dispositivos integrados de portáteis.
- Perfis avançados por jogo.

O serviço permanecerá opcional e desativado por padrão em instalações que ainda não o utilizem.

Há uma particularidade crítica no [modo de interceptação](https://github.com/ShadowBlip/InputPlumber/blob/v0.78.1/docs/usage.md). O modo `PASS` pode migrar automaticamente para `ALL` ao receber o botão Guide. O Quickintosh deverá controlar essa transição explicitamente, incluindo restauração e recuperação após falhas.

### 3.4 Drivers e compatibilidade complementar

| Projeto | Avaliação e utilização |
|---|---|
| [SDL GameControllerDB](https://github.com/mdqinc/SDL_GameControllerDB) | Banco zlib, fixado por revisão e hash, com validação dos mapeamentos Linux |
| [Linux Input Subsystem](https://docs.kernel.org/input/input.html) | Prioridade para interfaces nativas de entrada |
| [BlueZ](https://github.com/bluez/bluez) | Reutilização das APIs Bluetooth existentes |
| [joycond](https://github.com/DanielOgorchock/joycond) | Compatibilidade opcional com Joy-Cons, evitando composição duplicada |
| [xpadneo](https://github.com/atar-axis/xpadneo) | Complemento opcional para controles Xbox Bluetooth |
| [xone original](https://github.com/medusalix/xone) | Em manutenção limitada, sem instalação automática |
| [Fork dlundqvist/xone](https://github.com/dlundqvist/xone) | O próprio projeto informa ausência de manutenção ativa desde julho de 2026 |
| [xonedo](https://github.com/OpenGamingCollective/xonedo) | Alternativa experimental para Xbox Wireless Dongle |
| [steam-devices](https://github.com/ValveSoftware/steam-devices) | Referência para permissões específicas de dispositivos |
| [python-evdev](https://github.com/gvalkov/python-evdev) | Testes e ferramentas auxiliares |
| [Oversteer](https://github.com/berarma/oversteer) | Referência adicional para volantes e dispositivos especializados |

A instalação automática de drivers de kernel externos ficará fora do comportamento padrão. Os Ajustes mostrarão orientações específicas quando um dispositivo realmente precisar deles.

### 3.5 Projetos estudados como referência

| Projeto | Conceitos aproveitados |
|---|---|
| [OpenGamepadUI](https://github.com/ShadowBlip/OpenGamepadUI) | Gerenciamento de foco, biblioteca, overlays e integração com InputPlumber |
| [DSTX](https://dstxapp.org/) e [código-fonte oficial](https://github.com/a-lameira/DSTX) | Representação visual, iluminação, perfis, emulação e controles avançados |
| [AntiMicroX](https://github.com/AntiMicroX/antimicrox) | Perfis de desktop, combinações, mouse e teclado |
| [SDL2 Gamepad Tool](https://github.com/General-Arcade/sdl2-gamepad-tool) | Assistente de identificação e criação de mapeamentos |
| [JoyShockMapper](https://github.com/JibbSmart/JoyShockMapper) | Giroscópio, ativação condicional e remapeamento |
| [JoyShockLibrary](https://github.com/JibbSmart/JoyShockLibrary) | Sensores e particularidades de dispositivos |
| [GamepadMotionHelpers](https://github.com/JibbSmart/GamepadMotionHelpers) | Fusão e calibração de sensores, candidata opcional |
| [Handheld Daemon](https://github.com/hhd-dev/hhd) | Compatibilidade com portáteis e coexistência com gerenciadores externos |
| [Input Remapper](https://github.com/sezanzeb/input-remapper) | Perfis e identificação de conflitos |
| [HandyGCCS](https://github.com/ShadowBlip/HandyGCCS) | Referência histórica de integração com portáteis |
| [Playnite](https://github.com/JosefNemec/Playnite) | Biblioteca unificada e experiência fullscreen |
| [ES-DE](https://docs.es-de.org/userguide/) | Organização de coleções e navegação por controle |
| [RetroDECK](https://github.com/RetroDECK/RetroDECK) | Integração com emuladores |
| [BoilR](https://github.com/PhilipK/BoilR) | Descoberta de bibliotecas de diferentes launchers |
| [Cartridges](https://github.com/kra-mo/cartridges) | Organização visual de bibliotecas Linux |
| [GlosSI](https://github.com/Alia5/GlosSI), [ViGEmBus](https://github.com/nefarius/ViGEmBus) e DS4Windows | Referências conceituais de emulação e prevenção de duplicidade no Windows |

O DSTX está em estágio beta e utiliza uma arquitetura de driver privilegiado e interface própria. Seu funcionamento servirá de referência para a implementação nativa.

Projetos arquivados, dependentes de Windows ou com manutenção interrompida não serão incorporados como dependências de produção.

---

## 4. Direção visual e experiência de usuário

A identidade visual será essencialmente Quickintosh.

### 4.1 Referências selecionadas

| Referência | Aplicação no Quickintosh |
|---|---|
| [macOS Tahoe](https://www.apple.com/newsroom/2025/06/macos-tahoe-26-makes-the-mac-more-capable-productive-and-intelligent-than-ever/) | Hierarquia de configurações, superfícies e controles compactos |
| [Apple Game Controllers](https://support.apple.com/guide/games/connect-a-game-controller-devf8cec167c/mac) | Gerenciamento de dispositivos e perfis |
| [Apple Liquid Glass](https://developer.apple.com/videos/play/wwdc2025/219/) | Materiais, profundidade, transparência e movimento |
| [Apple Games e Game Center](https://developer.apple.com/videos/play/wwdc2025/215/) | Continuidade entre biblioteca, jogo e overlay |
| [tvOS e foco](https://developer.apple.com/design/human-interface-guidelines/focus-and-selection/) | Seleção espacial e navegação à distância |
| [Dynamic Island e Live Activities](https://developer.apple.com/design/human-interface-guidelines/live-activities) | Estados compactos, expandidos e prioridades |
| [DualSense Edge](https://www.playstation.com/en-us/support/hardware/set-up-edge-controller/) | Editor interativo, curvas e personalização |
| [PS5 Control Center](https://www.playstation.com/en-us/support/games/customize-ps5-control-center/) | Ações rápidas durante jogos |
| [Xbox Elite](https://www.xbox.com/en-US/accessories/controllers/elite-wireless-controller-series-2) | Perfis e controles avançados |
| [Xbox Game Bar](https://news.xbox.com/en-us/2024/08/13/compact-mode-is-now-in-game-bar-for-xbox-insiders/) | Overlay compacto |
| [Steam Input](https://partner.steamgames.com/doc/features/steam_controller) | Camadas, conjuntos de ações, remapeamento e menus virtuais |
| [Steam Deck](https://help.steampowered.com/en/faqs/view/69E3-14AF-9764-4C28) | Experiência integral por gamepad |
| [Nintendo Switch](https://en-americas-support.nintendo.com/app/answers/detail/a_id/22416) | Identificação e ordenação de jogadores |
| [Armoury Crate SE](https://rog.asus.com/us/support/faq/1050220/), [Legion Space](https://support.lenovo.com/us/en/manuals/um929640) e [AYASpace](https://www.ayaneo.com/product/AYASpace-3) | Controles de portáteis e configurações rápidas |
| [Bazzite](https://docs.bazzite.gg/General/FAQ/) e [ChimeraOS](https://chimeraos.org/) | Convivência entre desktop e experiência de jogos |

### 4.2 Princípios visuais

O desenvolvimento respeitará os componentes e contratos visuais existentes, incluindo [SETTINGS-VISUAL-CONTRACT.md](SETTINGS-VISUAL-CONTRACT.md).

- Linhas comuns de 48 pixels lógicos.
- Linhas com descrição de 64 pixels.
- Controles de 32 pixels.
- Margens horizontais de 16 pixels.
- Espaçamento interno de 12 pixels.
- Separação de 18 pixels entre seções equivalentes.
- Materiais existentes do Quickintosh.
- Foco visível com contorno, profundidade e contraste.
- Transições consistentes com `ShellMotion`.
- Compatibilidade com movimento reduzido.
- Ausência de animações contínuas em interfaces ocultas.
- Layout estável quando uma opção é selecionada.
- Textos e indicadores técnicos concentrados nas áreas avançadas.

Os controles mais comuns ficarão imediatamente disponíveis. Recursos especializados aparecerão ao abrir suas respectivas configurações.

### 4.3 Experiência inicial de um controle conectado

Ao conectar um DualSense, por exemplo:

1. O Quickintosh identifica o dispositivo e suas capacidades.
2. A Dynamic Island expande suavemente.
3. A ilustração do controle aparece acompanhada do nome, conexão e bateria disponível.
4. A atividade recolhe após alguns segundos.
5. O controle passa a aparecer no Control Center e no widget de baterias.
6. A seção de controles disponibiliza configuração, identificação e testes.
7. Um assistente opcional é oferecido caso o dispositivo precise de mapeamento.

Nenhuma janela de configuração será aberta automaticamente sobre o jogo ou aplicativo em uso.

---

## 5. Arquitetura proposta

```text
Quickintosh Shell
│
├── System Settings
├── Dynamic Island
├── Control Center
├── Widgets e notificações
├── Dock, Spotlight e Launchpad
├── Gaming Mode
├── Gaming Overlay
└── Teclado virtual
          │
          ▼
ControllerState + NavigationManager
          │
          ▼
Controller Manager
├── Device Registry
├── Capability Detection
├── Profile Manager
├── Input Router
├── Calibration Engine
├── Feedback Manager
├── Player Manager
└── Diagnostics
          │
          ├── SDL3
          ├── udev / libevdev
          ├── BlueZ / UPower
          └── InputPlumber opcional
                    │
                    ▼
          Dispositivos físicos e virtuais
```

### 5.1 Organização no repositório

Serão criados dois módulos principais dentro de `modules/quickintosh/`.

```text
controllers/
├── native/
├── backends/
├── profiles/
├── navigation/
├── settings/
├── components/
├── assets/
├── diagnostics/
└── integrate.py

gaming/
├── library/
├── providers/
├── home/
├── overlay/
├── components/
└── integrate.py
```

Os integradores serão registrados em `modules/rice.nix`, após a montagem dos serviços e da galeria de controles, antes das etapas finais de localização e indexação dos ajustes.

A árvore vendorizada será preservada. As alterações serão introduzidas pelos mecanismos de integração do próprio projeto.

### 5.2 Controller Manager

Será implementado um processo nativo de usuário em C++, utilizando Qt Core, SDL3 e libudev.

O processo terá as seguintes responsabilidades:

- Descoberta e identificação de dispositivos.
- Registro de instâncias físicas e virtuais.
- Normalização dos eventos.
- Processamento de entradas.
- Processamento de perfis e calibração.
- Controle de feedback.
- Identificação de jogadores.
- Comunicação com serviços opcionais.
- Recuperação após falhas.

O processamento do SDL ocorrerá na thread apropriada do processo auxiliar, respeitando os requisitos de [SDL_WaitEvent](https://wiki.libsdl.org/SDL3/SDL_WaitEvent).

A interface QML receberá somente os dados necessários para apresentação e interação.

### 5.3 Ciclo de vida e consumo de recursos

- Monitoramento de conexão orientado a eventos do udev.
- Inicialização da camada completa de entrada conforme a presença de dispositivos ou demanda de diagnóstico.
- Sensores ativados somente durante o uso necessário.
- Ausência de consultas periódicas agressivas.
- Suspensão de atualizações visuais em telas ocultas.
- Encerramento dos recursos associados ao controle desconectado.
- Recuperação após suspensão, reinício da shell ou falha do backend.
- Instância única do gerenciador por sessão gráfica, inclusive durante troca de geração Nix.

Nenhum serviço de sistema adicional será obrigatório para o suporte básico.

### 5.4 Comunicação entre processos

O Quickintosh já possui processos separados para a shell e os Ajustes. Será seguido o padrão de comunicação assíncrona existente no compartilhamento de áudio.

A comunicação utilizará socket Unix privado dentro de `$XDG_RUNTIME_DIR`, com verificação de usuário, sessão e permissões.

O protocolo versionado fornecerá:

| Mensagem | Finalidade |
|---|---|
| `snapshot` | Estado inicial completo |
| `deviceAdded` | Dispositivo conectado |
| `deviceRemoved` | Dispositivo desconectado |
| `deviceChanged` | Alteração de capacidades ou estado |
| `input` | Eventos discretos de entrada |
| `telemetry` | Eixos, gatilhos, sensores e touchpad |
| `profileChanged` | Alteração de perfil |
| `routingChanged` | Mudança de destino das entradas |
| `feedback` | Comando autorizado de vibração ou iluminação |
| `diagnostics` | Informações técnicas e erros |

Eventos discretos serão preservados em ordem. Atualizações contínuas visualmente redundantes poderão ser agrupadas até o próximo quadro.

O backend Python existente dos Ajustes continuará responsável pelas operações administrativas ocasionais.

### 5.5 Identidade dos dispositivos

Cada controle terá uma identidade lógica que poderá reunir informações provenientes de SDL, udev, BlueZ, UPower e InputPlumber.

O registro distinguirá:

- Modelo e instância.
- Dispositivo físico e virtual.
- Controle composto e suas fontes.
- Identidade persistente e identidade temporária.
- Capacidades detectadas e capacidades comprovadamente funcionais.
- Estado reportado e configuração solicitada.

Dois controles idênticos conectados simultaneamente deverão permanecer independentes.

GUID, nome ou fabricante isolados não serão utilizados como identificadores únicos.

---

## 6. Compatibilidade de hardware

A matriz abaixo representa o objetivo de implementação. A validação física permanecerá registrada separadamente.

| Família | Caminho planejado | Profundidade esperada |
|---|---|---|
| DualShock 3 | Kernel e SDL3 | Botões, eixos e recursos disponíveis |
| DualShock 4 | SDL3 e HID suportado | Touchpad, movimento, LEDs e vibração |
| DualSense | SDL3 e extensões verificadas | Sensores, touchpad, iluminação e feedback |
| DualSense Edge | SDL3 e extensões verificadas | Recursos padrão e controles adicionais expostos |
| PlayStation Access | Capacidades detectadas | Acessibilidade e remapeamento |
| Xbox 360 | xpad e SDL3 | Controle padrão e vibração |
| Xbox One e Series | Kernel, SDL3 e xpadneo opcional | USB, Bluetooth e recursos disponíveis |
| Xbox Elite | SDL3 e extensões disponíveis | Perfis e entradas adicionais acessíveis |
| Xbox Adaptive | SDL3 e evdev | Configuração adaptativa |
| Switch Pro | hid-nintendo e SDL3 | Movimento, botões e vibração |
| Joy-Cons | SDL3, joycond ou InputPlumber | Individuais e combinados |
| Switch 2 | SDL3 e drivers compatíveis | Experimental até validação |
| Steam Controller | Steam Input e SDL3 | Conforme o modo de exposição |
| 8BitDo, GameSir, Flydigi e Gulikit | SDL3 e banco de mapeamentos | Conforme protocolo e modo selecionado |
| Logitech, Razer, PowerA, HORI, Nacon e Turtle Beach | SDL3 e evdev | Conforme as capacidades |
| USB e Bluetooth genéricos | SDL3 e mapeamento manual | Controle padrão ou personalizado |
| XInput e DirectInput | Interfaces equivalentes expostas no Linux | Conforme o driver |
| Arcade, fight sticks e hitboxes | SDL Joystick e evdev | Botões e eixos personalizados |
| Volantes, pedais e HOTAS | SDL Joystick e evdev | Calibração e entradas especializadas |
| Portáteis | SDL3, HHD e InputPlumber | Conforme o hardware integrado |
| Dispositivos virtuais | SDL3 e identificação de origem | Compatibilidade com prevenção de duplicidade |

Cada funcionalidade individual receberá uma classificação de suporte.

- Nativo.
- Disponível por dependência opcional.
- Parcial.
- Experimental.
- Não testado.
- Indisponível.

A matriz documentará separadamente USB, Bluetooth e receptores wireless.

---

## 7. System Settings — Controles de jogos

Será adicionada uma seção **Controles de jogos** junto aos demais dispositivos de entrada.

### 7.1 Visão geral

A página inicial apresentará uma lista compacta e elegante.

Cada dispositivo terá:

- Ilustração vetorial.
- Nome personalizado.
- Indicador de jogador.
- Tipo de conexão.
- Bateria, quando disponível.
- Perfil ativo.
- Acesso à configuração.

Quando nenhum dispositivo estiver conectado, a página apresentará uma ilustração discreta e ações para conectar via Bluetooth ou consultar as instruções de conexão.

### 7.2 Página individual

A página de cada dispositivo terá uma representação interativa central, seguida de seções progressivas.

| Seção | Conteúdo |
|---|---|
| Geral | Nome, conexão, jogador e perfil |
| Botões | Remapeamento e identificação |
| Analógicos e gatilhos | Calibração, curvas e deadzones |
| Vibração e feedback | Motores, intensidade e recursos hápticos |
| Iluminação | Cor, brilho, indicadores e sincronização |
| Movimento | Giroscópio e acelerômetro |
| Touchpad | Gestos, clique e controle do cursor |
| Perfis | Criação, edição e automação |
| Navegação | Desktop, cursor, atalhos e repetição |
| Acessibilidade | Controles adaptativos e alternativas |
| Avançado | Drivers, roteamento e diagnóstico |

As opções exibidas dependerão das capacidades do controle selecionado.

### 7.3 Representações interativas

Serão produzidas ilustrações vetoriais próprias, separadas em camadas reutilizáveis, para as principais famílias.

- DualShock.
- DualSense e Edge.
- Xbox e Elite.
- Switch Pro.
- Joy-Con esquerdo, direito e combinado.
- Steam Controller.
- Controle genérico simétrico e assimétrico.
- Arcade.
- Volante.
- Joystick e dispositivos especializados.

Cada representação responderá às entradas em tempo real.

Os botões pressionados serão destacados, os analógicos acompanharão os movimentos físicos, os gatilhos indicarão pressão proporcional e o touchpad exibirá seus pontos de contato.

Ao selecionar uma região da ilustração, o usuário abrirá diretamente a configuração correspondente.

### 7.4 Recursos gráficos e licenças

Serão avaliados individualmente os recursos de [Kenney Input Prompts](https://kenney.nl/assets/input-prompts), [Xelu](https://thoseawesomeguys.com/prompts/), [Lucide](https://lucide.dev/license) e [Tabler Icons](https://github.com/tabler/tabler-icons).

Kenney e Xelu disponibilizam recursos CC0. Lucide possui condições ISC e MIT conforme a origem dos ícones, enquanto Tabler utiliza MIT.

O [Gamepad Viewer](https://gamepadviewer.com/) servirá como referência de comportamento interativo. Suas ilustrações não serão copiadas sem autorização de licenciamento.

---

## 8. Remapeamento, calibração e recursos avançados

### 8.1 Editor visual

O editor permitirá selecionar um botão na representação ou pressioná-lo fisicamente para iniciar a edição.

As ações disponíveis incluirão:

- Outro botão de controle.
- Direção ou eixo.
- Tecla ou combinação de teclado.
- Botão ou movimento do mouse.
- Controle do cursor.
- Ação nativa do Quickintosh.
- Ativação de camada.
- Troca de perfil.
- Menu radial.
- Menu virtual.
- Ação desativada.

O sistema reconhecerá pressionamentos curtos, longos, duplos, combinações e modificadores.

As [Action Set Layers](https://partner.steamgames.com/doc/features/steam_controller/action_set_layers) e os [Radial Menus](https://partner.steamgames.com/doc/features/steam_controller/radial_menus) do Steam Input orientarão a organização funcional.

Será possível configurar ações complexas por meio de componentes visuais, mantendo perfis importados restritos a ações reconhecidas.

### 8.2 Prevenção de perda de controle

- Confirmação temporária de mudanças críticas.
- Reversão automática caso o usuário não confirme.
- Ação de recuperação independente do perfil editado.
- Restauração completa por teclado, mouse ou controle disponível.
- Detecção de mapeamentos circulares.
- Liberação de todas as entradas anteriores durante trocas de perfil.

### 8.3 Calibração e sensibilidade

A interface utilizará gráficos interativos inspirados no DualSense Edge, [Gamepad Tester](https://hardwaretester.com/gamepad) e [Gamepadla](https://gamepadla.com/).

Serão implementados:

- Deadzone interna e externa.
- Deadzone radial e por eixo.
- Sensibilidade e inversão.
- Curvas lineares, exponenciais e personalizadas.
- Ajustes independentes para cada analógico.
- Troca entre analógicos.
- Calibração de centro e alcance.
- Calibração de gatilhos.
- Detecção orientada de drift.
- Testes de circularidade.
- Visualização simultânea da entrada bruta e processada.
- Filtros de ruído.
- Restauração de padrões.

O processamento seguirá uma ordem determinística de normalização, correção de centro, alcance, deadzone, curva, sensibilidade e limitação de saída.

Medições de latência e frequência física somente serão apresentadas quando houver metodologia válida e documentada.

### 8.4 Vibração e feedback háptico

- Intensidade global e por perfil.
- Testes separados dos motores disponíveis.
- Vibração de gatilhos compatíveis.
- Feedback opcional durante a navegação.
- Gatilhos adaptativos e resistência quando comprovadamente suportados.
- Desativação global.
- Interrupção imediata dos testes.
- Limites de duração, intensidade e repetição.

O suporte específico a efeitos DualSense considerará os [exemplos oficiais do SDL](https://github.com/libsdl-org/SDL/blob/release-3.4.14/test/testcontroller.c).

Efeitos que não possam ser encerrados ou restaurados de forma confiável permanecerão indisponíveis até existir uma implementação segura.

Testes de força de volantes não aplicarão torque automaticamente.

### 8.5 Iluminação

Quando disponível:

- Seletor de cor.
- Brilho.
- Indicadores de jogador.
- Estado de bateria.
- Cor por perfil.
- Sincronização opcional com a cor de destaque do Quickintosh.
- Desativação.
- Restauração do comportamento anterior.

A interface distinguirá a cor configurada da cor efetivamente confirmada pelo dispositivo.

### 8.6 Movimento e touchpad

- Visualização de giroscópio e acelerômetro.
- Calibração de repouso.
- Sensibilidade e inversão.
- Giroscópio como mouse ou eixo virtual.
- Ativação condicional.
- Touchpad como cursor.
- Toque, clique, deslocamento e gestos.
- Mapeamentos independentes por perfil.

Os sensores permanecerão desativados quando nenhum recurso ativo depender deles.

---

## 9. Perfis inteligentes e roteamento de entrada

### 9.1 Sistema de perfis

Os perfis serão armazenados em JSON versionado, com validação, migração e gravação atômica.

Os tipos suportados serão global, desktop, Gaming Mode, dispositivo, aplicativo, jogo e personalizado.

A prioridade será determinada nesta ordem:

1. Substituição manual temporária.
2. Perfil específico do jogo.
3. Perfil específico do aplicativo.
4. Perfil específico do dispositivo no contexto atual.
5. Perfil de Desktop ou Gaming Mode.
6. Perfil global.
7. Padrão seguro.

A identificação de aplicativos utilizará o registro já existente, IDs de desktop, Steam App IDs e informações de foco fornecidas pelo compositor.

O editor permitirá criar, editar, duplicar, renomear, excluir, importar, exportar e restaurar perfis.

### 9.2 Modos de roteamento

| Modo | Comportamento |
|---|---|
| Observação | Identificação, bateria e estado |
| Navegação | Ações semânticas destinadas à shell |
| Jogo direto | Entrada preservada para o jogo ou Steam Input |
| Jogo gerenciado | Remapeamento externo autorizado por jogo |
| Overlay | Entrada direcionada ao painel quando houver exclusividade |
| Calibração | Entradas de teste isoladas das ações normais |
| Suspenso | Nenhuma ação durante bloqueio ou transição insegura |

O desktop terá navegação por controle desativada por padrão. O Gaming Mode terá navegação por controle habilitada integralmente.

### 9.3 Compatibilidade com Steam Input

A implementação seguirá as orientações de [emulação de gamepads do Steam Input](https://partner.steamgames.com/doc/features/steam_controller/steam_input_gamepad_emulation_bestpractices).

- Identificar dispositivos físicos, virtuais e compostos.
- Considerar informações do Steam fornecidas pelo SDL.
- Evitar duplicação entre controle físico e virtual.
- Preservar o gerenciamento externo por padrão.
- Suspender a navegação da shell durante jogos diretos.
- Impedir vibração duplicada.
- Impedir reaproveitamento da saída virtual como nova entrada.
- Detectar conflitos com AntiMicroX, DSTX, HHD e outros remapeadores quando identificáveis.

A simples presença do processo Steam não será suficiente para determinar quem controla determinado dispositivo.

Quando não for possível comprovar a propriedade das entradas, o Quickintosh preservará o acesso do jogo.

### 9.4 Recuperação de falhas

A cada troca de destino, perfil, usuário, jogador ou dispositivo, o sistema deverá:

1. Interromper ações contínuas.
2. Liberar botões e teclas sintetizadas.
3. Cancelar temporizadores de repetição.
4. Interromper feedback em andamento.
5. Restaurar estados de roteamento modificados pelo Quickintosh.
6. Aguardar uma posição neutra antes de ativar o novo destino.

O gerenciamento avançado contará com recuperação independente para restaurar alterações temporárias caso a interface seja encerrada inesperadamente.

---

## 10. Integração com a shell

### 10.1 Dynamic Island

Serão criadas atividades para os seguintes eventos:

- Controle conectado, desconectado e reconectado.
- Novo dispositivo identificado.
- Pareamento concluído.
- Bateria baixa.
- Início e conclusão do carregamento.
- Alteração de perfil.
- Entrada ou saída de jogador.
- Gaming Mode ativado.
- Alteração relevante do modo de entrada.

A apresentação utilizará os estados compacto, expandido e interativo já existentes.

O estado expandido permitirá identificar o controle, trocar perfil, consultar bateria e abrir seus ajustes.

Os eventos serão correlacionados entre Bluetooth, SDL, UPower e os sistemas existentes de periféricos. Uma única conexão física deverá produzir uma única atividade relevante.

Chamadas, alarmes, lembretes críticos e outras atividades prioritárias manterão precedência.

Durante jogos, eventos rotineiros serão reduzidos ou suprimidos conforme as preferências.

### 10.2 Control Center

Será criado um módulo disponível na galeria de controles.

**Estado compacto**

- Ícone contextual.
- Número de controles conectados.
- Indicador de bateria do jogador principal.

**Estado expandido**

- Lista de controles.
- Estado da conexão.
- Bateria individual.
- Identificação de jogadores.
- Seleção de perfil.
- Navegação pelo desktop.
- Feedback de navegação.
- Bluetooth.
- Gaming Mode.
- Acesso às configurações completas.

A composição respeitará a grade existente e os materiais de `GalleryMaterial`.

### 10.3 Widget de baterias

A infraestrutura atual será ampliada para oferecer uma variante dedicada aos acessórios.

| Tamanho | Apresentação |
|---|---|
| Pequeno | Indicadores compactos e circulares |
| Médio | Ícones, nomes e bateria dos principais dispositivos |
| Grande | Lista ampliada com conexão e carregamento |

Serão incluídos controles, fones, teclados, mouses e outros acessórios compatíveis.

Informações desconhecidas serão apresentadas como indisponíveis. Valores antigos não serão apresentados como medições atuais.

O widget atual de bateria do computador continuará disponível.

---

## 11. Navegação integral pelo Quickintosh

### 11.1 Navigation Manager

Será criado um gerenciador centralizado de navegação, utilizando os [Focus Scopes do Qt Quick](https://doc.qt.io/qt-6/qtquick-input-focus.html) e ações semânticas compartilhadas.

Ele será responsável por:

- Foco espacial.
- Seleção do elemento mais adequado em cada direção.
- Entrada e saída de grupos.
- Restauração do foco.
- Prioridade de modais.
- Rolagem automática.
- Repetição e aceleração.
- Ajuste de sliders e seletores.
- Alternância entre abas.
- Navegação em listas e grades.
- Controle opcional do cursor.
- Identificação do último método de entrada.

Os componentes usarão uma abstração comum, com adaptações específicas apenas quando sua geometria exigir.

### 11.2 Mapeamento padrão

| Entrada | Comportamento |
|---|---|
| Direcional | Navegação precisa |
| Analógico esquerdo | Navegação espacial |
| Analógico direito | Rolagem ou cursor opcional |
| Confirmar | Ativar elemento |
| Voltar | Fechar ou retornar um nível |
| Botão secundário | Ações contextuais |
| Botão superior | Ação alternativa ou pesquisa |
| LB/RB ou L1/R1 | Trocar seção ou aba |
| LT/RT ou L2/R2 | Navegação rápida ou troca de categoria |
| Home, Guide ou PS | Gaming Overlay quando disponível |
| Menu | Ações da tela atual |

Os símbolos apresentados respeitarão a família do controle e a preferência de confirmação do usuário.

### 11.3 Cobertura obrigatória

A navegação será integrada individualmente e testada nos seguintes componentes:

- Dock.
- Spotlight.
- Launchpad.
- Control Center.
- Dynamic Island.
- Central de notificações.
- System Settings.
- Menus de aplicativos.
- Menus contextuais.
- Popovers.
- Diálogos.
- Widgets interativos.
- Seletor de aplicativos.
- Seletor de janelas.
- Gaming Mode.
- Gaming Overlay.
- Teclado virtual.

O foco deverá retornar ao elemento de origem ao fechar um painel.

O usuário deverá conseguir entrar e sair de qualquer fluxo suportado sem utilizar o mouse.

### 11.4 Prompts contextuais

Será criado um componente universal de símbolos de entrada.

Ele reconhecerá PlayStation, Xbox, Nintendo, Steam, controles genéricos, teclado e mouse.

A troca de prompts ocorrerá diante de uma entrada intencional. Oscilações de sensores, drift ou movimentações insignificantes não deverão provocar alternâncias constantes.

Posição física, nome impresso e função configurada serão informações independentes.

---

## 12. Teclado virtual

Será desenvolvido um teclado virtual QML integrado ao Quickintosh.

### Recursos

- Navegação direcional.
- Entrada de caracteres.
- Maiúsculas e minúsculas.
- Números e símbolos.
- Acentos e caracteres internacionais.
- Espaço, Enter e Backspace.
- Exclusão contínua configurável.
- Movimentação do cursor de texto.
- Layouts em português brasileiro, inglês e espanhol.
- Alternância de idioma.
- Integração com Spotlight, configurações e Gaming Mode.
- Sugestões locais quando houver infraestrutura adequada.
- Compatibilidade com movimento reduzido e texto ampliado.

Os campos da própria shell receberão texto diretamente pela infraestrutura Qt.

Para aplicativos externos, serão avaliadas interfaces autorizadas do compositor e o [portal RemoteDesktop](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.RemoteDesktop.html).

A auditoria encontrou `InputCapture` no portal Hyprland instalado, sem a interface `RemoteDesktop` anunciada. Portanto, a saída externa de teclado e mouse dependerá de um backend explicitamente compatível, como InputPlumber, ou de uma integração autorizada disponível.

O teclado interno funcionará independentemente dessas extensões.

---

## 13. Quickintosh Gaming Mode

### 13.1 Experiência principal

O Gaming Mode será uma superfície QML própria em tela cheia, integrada à sessão atual do Hyprland.

A tela inicial seguirá esta organização:

```text
Quickintosh Games                         Controle    Bateria    Relógio

Início     Biblioteca     Favoritos     Entretenimento     Ajustes


                CONTINUAR JOGANDO

                Destaque do jogo recente
                Informações e ações disponíveis

                Jogar        Detalhes


Jogos recentes
[ Capa ]    [ Capa ]    [ Capa ]    [ Capa ]    [ Capa ]


Favoritos
[ Capa ]    [ Capa ]    [ Capa ]    [ Capa ]    [ Capa ]
```

Essa estrutura representa a hierarquia funcional. O acabamento será desenvolvido com materiais nativos, artes de jogos disponíveis, fundos derivados das capas, tipografia para visualização à distância e transições refinadas.

Quando não houver jogos recentes, a tela apresentará a biblioteca ou um fluxo para adicionar jogos.

### 13.2 Comportamento visual

- Destaque amplo para o jogo selecionado.
- Capas com proporções consistentes.
- Fundo dinâmico opcional derivado das artes.
- Contraste adaptativo.
- Indicadores discretos no topo.
- Foco com alteração suave de escala e profundidade.
- Transições interrompíveis.
- Carregamento progressivo de imagens.
- Suporte a telas ultrawide, resoluções menores e TVs 4K.
- Respeito às preferências de animação e transparência.

A interface será carregada sob demanda e liberará recursos pesados ao retornar ao desktop.

### 13.3 Biblioteca unificada

O catálogo atual do Dock será ampliado com provedores de jogos.

| Origem | Integração planejada |
|---|---|
| Steam | Bibliotecas, manifests, App IDs, atalhos, ícones e capas locais |
| Steam Flatpak | Diretórios e identificadores específicos |
| [Heroic](https://github.com/Heroic-Games-Launcher/HeroicGamesLauncher) | Metadados e atalhos locais reconhecidos |
| [Lutris](https://github.com/lutris/lutris) | Catálogo local e identificadores do launcher |
| [Bottles](https://docs.usebottles.com/advanced/cli) | Programas e integração pela CLI documentada |
| Flatpak | Aplicativos exportados e categorias |
| Arquivos desktop | Entradas compatíveis com a [especificação XDG](https://specifications.freedesktop.org/desktop-entry-spec/latest/) |
| Emuladores | Atalhos e bibliotecas locais configuradas |
| Jogos manuais | Executável, argumentos, diretório, metadados e capas |
| Entretenimento | Aplicativos de mídia selecionados pelo usuário |

O catálogo manterá identificadores estáveis, fontes de origem e alternativas de inicialização.

Quando um mesmo jogo for encontrado por mais de uma fonte, haverá consolidação baseada em identificadores confiáveis. Instalações distintas poderão ser preservadas ou agrupadas manualmente.

### 13.4 Funcionalidades da biblioteca

- Pesquisa.
- Ordenação e filtros.
- Recentes.
- Favoritos.
- Categorias personalizadas.
- Instalados.
- Aplicativos de entretenimento.
- Adição e edição manual.
- Personalização de capas e banners.
- Atualização da biblioteca.
- Escolha do método de inicialização.
- Configuração de perfil por jogo.
- Informações de jogo disponíveis localmente.
- Remoção da biblioteca sem desinstalação implícita.

Metadados locais terão prioridade. Nenhuma credencial de launcher será solicitada ou coletada automaticamente.

### 13.5 Transição entre modos

O Gaming Mode será acessível por:

- Control Center.
- Página de jogos nos Ajustes.
- Spotlight.
- Ação configurável do gamepad.
- Novo comando IPC da shell.
- Atalho configurável.

A sessão desktop será preservada.

Ao iniciar um jogo, a interface poderá ser suspensa visualmente enquanto o jogo estiver ativo. Ao encerrar ou retornar, o Quickintosh restaurará a posição, seleção e histórico da biblioteca.

Os outros monitores permanecerão disponíveis como desktop.

O [Gamescope](https://github.com/ValveSoftware/gamescope) será oferecido opcionalmente por jogo, quando aplicável.

---

## 14. Gaming Overlay

O overlay terá uma composição compacta inspirada no PS5 Control Center, Apple Game Overlay e Xbox Guide.

### 14.1 Funcionalidades

- Jogo atual.
- Retomar jogo.
- Controles conectados.
- Bateria dos jogadores.
- Alteração de perfil.
- Volume e dispositivo de áudio.
- Brilho do monitor compatível.
- Bluetooth.
- Rede.
- Notificações.
- Captura de tela.
- Seletor de aplicativos e janelas.
- Indicadores de desempenho disponíveis.
- Configurações de desempenho suportadas.
- Retorno à biblioteca.
- Retorno ao desktop.

As ações utilizarão os serviços já existentes da shell, incluindo a infraestrutura de áudio, captura e gerenciamento de janelas.

### 14.2 Limitação técnica do Wayland

O foco de teclado de uma superfície Wayland não garante que o jogo deixe de receber eventos diretamente do gamepad.

Por isso, o overlay terá três comportamentos.

| Situação | Comportamento |
|---|---|
| Entrada gerenciada com exclusividade comprovada | Overlay integralmente interativo pelo controle |
| Jogo cooperativo com suspensão de entrada confirmada | Overlay interativo enquanto a condição permanecer válida |
| Jogo direto sem exclusividade comprovada | Painel informativo e acesso por métodos seguros alternativos |

O botão central abrirá o overlay interativo quando as condições permitirem.

Em jogos controlados pelo Steam Input, o Quickintosh preservará os atalhos existentes quando não houver uma configuração explícita e compatível.

O sistema nunca encerrará automaticamente um jogo ou processo para recuperar o foco.

---

## 15. Multiplayer, onboarding e acessibilidade

### 15.1 Multiplayer local

Cada jogador terá:

- Número.
- Identificação visual.
- Controle associado.
- Perfil independente.
- Bateria individual.
- Estado de conexão.
- LED de jogador, quando suportado.

Será possível reorganizar os controles e transferir a navegação da shell entre jogadores.

Por padrão, um único jogador controlará a interface em cada momento. O primeiro controle que assumir a navegação continuará responsável até transferência explícita ou desconexão.

Os demais jogadores manterão suas entradas disponíveis para os jogos.

A combinação de Joy-Cons será coordenada com o [comportamento de composição do SDL](https://wiki.libsdl.org/SDL3/SDL_HINT_JOYSTICK_HIDAPI_COMBINE_JOY_CONS), joycond e InputPlumber, garantindo um único responsável pela composição.

### 15.2 Assistente inicial

O fluxo opcional para controles desconhecidos será:

1. Identificação do dispositivo.
2. Seleção da família ou layout.
3. Identificação dos botões.
4. Teste dos analógicos.
5. Calibração dos gatilhos.
6. Teste de vibração disponível.
7. Seleção do perfil.
8. Escolha da navegação pelo desktop.
9. Resumo e confirmação.

Cada etapa indicará visualmente qual entrada deve ser utilizada.

Será possível pular, voltar, cancelar e recomeçar o assistente.

### 15.3 Acessibilidade

A implementação considerará as [diretrizes de acessibilidade do Xbox](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/107) e as diretrizes de [controles da Apple](https://developer.apple.com/design/human-interface-guidelines/game-controls).

- Remapeamento integral das ações.
- Controle com uma mão quando possível.
- Alternativas a combinações simultâneas.
- Alternativas a pressionamentos prolongados.
- Modificadores persistentes.
- Ajustes de repetição.
- Ajustes de sensibilidade.
- Foco com contraste adequado.
- Redução de movimento.
- Redução ou desativação de vibração.
- Feedback visual complementar.
- Texto ampliado.
- Suporte a teclado e navegação tradicional.
- Propriedades de acessibilidade nos componentes QML.

Nenhuma informação importante dependerá exclusivamente de cor, animação ou vibração.

---

## 16. Diagnósticos, segurança e privacidade

### 16.1 Diagnóstico avançado

A área avançada permitirá consultar, quando disponíveis:

- Fabricante e modelo.
- Vendor ID, Product ID e GUID.
- Driver e protocolo.
- Backend e tipo de conexão.
- Capacidades.
- Botões, eixos e sensores.
- Estado da bateria.
- Dispositivos físicos, virtuais e compostos.
- Origem das informações.
- Perfil e roteamento.
- Estado dos serviços.
- Conflitos de entrada.
- Erros de permissão.
- Histórico limitado de eventos de diagnóstico.

O registro detalhado de entradas será ativado sob demanda.

Será possível exportar um relatório sanitizado, removendo caminhos pessoais, nomes de usuário, endereços Bluetooth, números de série e identificadores persistentes desnecessários.

### 16.2 Segurança

- Shell e Controller Manager executados como usuário comum.
- Acesso limitado a dispositivos de entrada relevantes.
- Nenhuma permissão global `0666`.
- Nenhuma inclusão automática no grupo `input`.
- Nenhum monitoramento indiscriminado de teclado ou mouse.
- Nenhuma captura exclusiva automática de dispositivos.
- Nenhuma alteração silenciosa de regras udev.
- Nenhuma instalação automática de drivers de kernel.
- Validação estrita de mensagens IPC.
- Validação de perfis importados.
- Limites para tamanho e complexidade de arquivos.
- Perfis sem execução arbitrária de comandos.
- Inicialização de jogos com argumentos separados e validados.
- Suspensão das ações ao bloquear a sessão.

As interfaces [evdev](https://docs.kernel.org/input/input.html), [uinput](https://docs.kernel.org/input/uinput.html), [hidraw](https://docs.kernel.org/hid/hidraw.html) e [force feedback](https://docs.kernel.org/input/ff.html) serão utilizadas somente para funcionalidades justificadas e com permissões adequadas.

### 16.3 Atualização de mapeamentos

O banco SDL GameControllerDB será distribuído por revisão fixa e hash verificado.

A atualização seguirá um processo de validação de sintaxe, plataforma, GUIDs e regressões, preservando os mapeamentos personalizados.

A precedência será:

1. Mapeamento personalizado validado pelo usuário.
2. Mapeamento complementar específico aprovado.
3. Mapeamento padrão do SDL.

Não haverá download silencioso de mapeamentos executáveis ou substituição indiscriminada das configurações do usuário.

---

## 17. Desempenho e estabilidade

As metas abaixo são critérios propostos para orientar a implementação. Ainda não representam resultados medidos.

| Cenário | Meta de aceitação |
|---|---|
| Sem controle conectado | Sem processamento contínuo de entradas, sensores ou animações |
| Repouso sem controle | Acréscimo médio de CPU inferior a 0,1 ponto percentual de um núcleo |
| Controle conectado em repouso | Acréscimo médio inferior a 0,5 ponto percentual de um núcleo, com sensores desativados |
| Memória em repouso sem controle | Acréscimo de memória privada inferior a 20 MiB |
| Interface interativa | Atualizações visuais limitadas à frequência necessária de apresentação |
| Eventos discretos | Nenhuma perda ou duplicação nos testes determinísticos |
| Navegação | Resposta visual em até dois quadros no percentil 95 do ambiente de referência |
| Inicialização | Descoberta de hardware fora do caminho crítico de inicialização da shell |
| Reconexões | 100 ciclos simulados sem duplicação ou crescimento contínuo de recursos |
| Multiplayer | Quatro controles virtuais simultâneos, incluindo modelos idênticos |
| Estabilidade | Testes prolongados sem crescimento sustentado de memória ou descritores |

Antes de implementar, serão coletadas medições reproduzíveis da revisão atual.

As comparações utilizarão o mesmo ambiente, resolução, escala, composição gráfica e período de estabilização. Serão registrados CPU, memória proporcional e privada, tempo de quadro, despertares e duração das operações.

A medição de processamento interno será identificada separadamente da latência física de um controle.

---

## 18. Plano de implementação por fases

### Fase 1 — Auditoria e arquitetura

**Estado atual — auditoria inicial realizada.**

- Consolidar as decisões técnicas.
- Registrar a pesquisa e a matriz de licenças.
- Criar o inventário rastreável dos 38 grupos de requisitos.
- Capturar a linha de base de desempenho.
- Definir contratos de dados, IPC e integração Nix.
- Criar os ambientes de teste isolados.

**Aceitação:** arquitetura documentada, dependências reproduzíveis, cobertura de requisitos definida e medições de referência disponíveis.

### Fase 2 — Controller Manager e backends

**Depende da fase 1.**

- Implementar o processo nativo.
- Integrar SDL3, udev e libevdev.
- Implementar descoberta, hotplug e capacidades.
- Integrar Bluetooth e bateria.
- Criar registro de dispositivos físicos e virtuais.
- Implementar adaptador opcional do InputPlumber.
- Introduzir IPC e recuperação de falhas.

**Aceitação:** conexão, desconexão, reconexão, ausência de hardware e múltiplos dispositivos funcionando nos testes apropriados.

### Fase 3 — Componentes gráficos

**Depende da fase 2.**

- Produzir ilustrações vetoriais.
- Implementar botões, gatilhos e analógicos interativos.
- Criar indicadores de bateria e jogador.
- Desenvolver prompts contextuais.
- Criar componentes de curvas e visualização de sensores.

**Aceitação:** cada elemento reage corretamente a entradas simuladas, respeitando escala, tema e movimento reduzido.

### Fase 4 — Configurações nativas

**Depende das fases 2 e 3.**

- Registrar a nova página.
- Implementar visão geral e página individual.
- Adicionar renomeação, identificação e conexão.
- Integrar testes interativos.
- Integrar diagnóstico básico e avançado.

**Aceitação:** gerenciamento completo das funcionalidades já disponíveis diretamente pelos Ajustes, inclusive estados vazios e erros.

### Fase 5 — Integração com a shell

**Depende das fases 2 a 4.**

- Dynamic Island.
- Control Center.
- Galeria de controles.
- Baterias de acessórios.
- Widgets.
- Notificações.
- Deduplicação de eventos.

**Aceitação:** uma mudança de estado aparece consistentemente nas superfícies relevantes, sem notificações duplicadas.

### Fase 6 — Personalização avançada

**Depende das fases 2 a 4.**

- Editor visual.
- Remapeamento.
- Calibração.
- Curvas.
- Deadzones.
- Vibração.
- Iluminação.
- Movimento.
- Touchpad.
- Menus radiais e virtuais.

**Aceitação:** processamento matemático validado, prévias responsivas, restauração funcional e recursos físicos condicionados a capacidades verificadas.

### Fase 7 — Perfis e roteamento

**Depende das fases 2 e 6.**

- Persistência e migração.
- Perfis contextuais.
- Ativação inteligente.
- Remapeamento externo opcional.
- Compatibilidade com Steam Input.
- Controle de dispositivos virtuais.
- Recuperação de estados.

**Aceitação:** trocas de perfil e destino sem entradas presas, comandos fantasmas ou duplicação em todos os cenários automatizados.

### Fase 8 — Navegação integral

**Depende das fases 3 e 7.**

- Navigation Manager.
- Gerenciamento de foco.
- Navegação espacial.
- Controle de listas, grades e modais.
- Integração de todas as superfícies previstas.
- Cursor opcional.

**Aceitação:** roteiro completo de navegação da shell executado exclusivamente por controle virtual e repetido por teclado.

### Fase 9 — Teclado virtual e prompts

**Depende da fase 8.**

- Teclado virtual.
- Layouts internacionais.
- Integração com campos.
- Spotlight.
- Prompts contextuais.
- Alternância entre métodos de entrada.

**Aceitação:** pesquisas, edição de texto, acentos e navegação completas pelo controle nos campos da shell.

### Fase 10 — Gaming Mode e biblioteca

**Depende das fases 7 a 9.**

- Experiência em tela cheia.
- Tela inicial Continuar jogando.
- Biblioteca unificada.
- Provedores de launchers.
- Recentes e favoritos.
- Categorias e filtros.
- Capas e banners.
- Inicialização de jogos.
- Preservação do desktop.

**Aceitação:** descobrir, pesquisar, selecionar e iniciar jogos, retornar à biblioteca e sair para o desktop sem perder a sessão.

### Fase 11 — Gaming Overlay

**Depende das fases 7 a 10.**

- Superfície sobre jogos.
- Botão central e combinações.
- Roteamento exclusivo comprovado.
- Configurações rápidas.
- Áudio, brilho, Bluetooth e rede.
- Captura e seletor de janelas.
- Gamescope opcional.

**Aceitação:** overlay funcional nos cenários compatíveis e comportamento conservador demonstrado nos cenários sem exclusividade.

### Fase 12 — Multiplayer, onboarding e acessibilidade

**Depende das fases 4 a 11.**

- Gerenciamento de jogadores.
- Ordenação.
- Joy-Cons.
- Assistente inicial.
- Controle adaptativo.
- Operação com uma mão.
- Alternativas de interação.
- Revisão de acessibilidade.

**Aceitação:** quatro jogadores virtuais independentes, transferência previsível de foco e fluxo inicial utilizável sem mouse.

### Fase 13 — Compatibilidade, segurança e desempenho

**Depende das fases 2 a 12.**

- Otimização do processamento.
- Revisão de permissões.
- Validação de dependências ausentes.
- Suspensão e recuperação.
- Testes de conflito.
- Testes prolongados.
- Comparação com a linha de base.
- Desenvolvimento dos backends específicos justificados pelos resultados.

**Aceitação:** metas de desempenho atendidas ou desvios investigados e documentados, sem regressões críticas abertas.

### Fase 14 — Testes finais, documentação e acabamento

**Depende da fase 13.**

- Revisão visual de cada tela.
- Correção de inconsistências.
- Traduções completas.
- Documentação de usuário e desenvolvedor.
- Matriz de compatibilidade.
- Licenças.
- README.
- Site oficial.
- Capturas reais e materiais de apresentação.

**Aceitação:** documentação correspondente às funcionalidades reais, interfaces revisadas e testes de regressão aprovados.

### Fase 15 — Auditoria integral e encerramento

**Depende de todas as fases anteriores.**

Cada requisito do documento original será novamente confrontado com:

- Implementação existente.
- Arquivos responsáveis.
- Comportamento disponível.
- Testes realizados.
- Evidência visual.
- Hardware utilizado.
- Limitações.
- Bloqueios ainda existentes.

Qualquer lacuna identificada retornará à fase correspondente.

**Aceitação:** todos os requisitos atendidos ou bloqueios externos explicitamente documentados e aceitos pelo usuário.

---

## 19. Estratégia de testes

### 19.1 Testes automatizados

| Área | Testes |
|---|---|
| C++ | Registro, normalização, processamento, calibração e roteamento |
| SDL3 | Joysticks virtuais, hotplug, eventos e capacidades |
| Python | Biblioteca, validação, migrações e integrações |
| QML | Componentes, interações, foco e layout |
| IPC | Reconexão, revisões, mensagens inválidas e cliente duplicado |
| Perfis | Prioridades, importação, exportação e restauração |
| Segurança | Perfis malformados, permissões e acesso indevido |
| Multiplayer | Quatro dispositivos e controles de mesmo modelo |
| Estabilidade | Reinicialização de processos e ciclos de conexão |
| Integração | Shell montada pelo Nix e serviços simulados |
| Regressão | Ajustes, áudio, Bluetooth, Dock, Island, notificações e widgets |
| Empacotamento | NixOS e bundle do Arch |

Os dispositivos virtuais do SDL serão utilizados para testes internos. Testes envolvendo dispositivos visíveis a outros processos utilizarão ambientes isolados compatíveis com uinput ou InputPlumber.

### 19.2 Validação visual

Serão utilizados os mecanismos headless existentes, com HOME, runtime, compositor e D-Bus privados.

A revisão cobrirá:

- Temas claro e escuro.
- Português brasileiro, inglês e espanhol.
- Escalas de 75%, 100%, 125%, 150% e 200%, conforme suporte da superfície.
- Resoluções de portátil, Full HD, QHD, ultrawide e 4K.
- Variantes de Liquid Glass.
- Movimento reduzido.
- Texto ampliado.
- Nenhum dispositivo.
- Um dispositivo.
- Vários dispositivos.
- Nomes extensos.
- Bateria ausente.
- Falha de conexão.
- Dependência indisponível.

Serão inspecionados recortes, sobreposições, espaçamentos, alinhamento, legibilidade, foco, animações e comportamento de redimensionamento.

A validação utilizará a árvore final montada pelo Nix, pois integradores posteriores podem modificar o resultado visual.

### 19.3 Validação física

Será criado um roteiro manual para cada família e conexão.

| Teste físico | Validação necessária |
|---|---|
| USB | Detecção e desconexão |
| Bluetooth | Pareamento, reconexão e bateria |
| Receptor wireless | Identificação e estabilidade |
| Analógicos | Centro, alcance e drift |
| Vibração | Motores e interrupção |
| Iluminação | Cor e restauração |
| Giroscópio | Leitura, calibração e estabilidade |
| Touchpad | Gestos e pontos de contato |
| Gatilhos adaptativos | Resistência, intensidade e restauração |
| Steam Input | Ausência de conflitos e duplicação |
| Suspensão | Recuperação e manutenção do jogador |
| Multiplayer | Independência dos dispositivos |

O hardware indisponível permanecerá identificado como não testado.

Nenhum resultado simulado será apresentado como validação física.

---

## 20. Documentação e site oficial

O projeto receberá uma área de documentação dedicada aos controles e jogos.

```text
docs/controllers/
├── README.md
├── ARCHITECTURE.md
├── COMPATIBILITY.md
├── INSTALLATION.md
├── PAIRING.md
├── MAPPING.md
├── CALIBRATION.md
├── PROFILES.md
├── DESKTOP-NAVIGATION.md
├── GAMING-MODE.md
├── OVERLAY.md
├── STEAM-INPUT.md
├── TROUBLESHOOTING.md
├── BACKENDS.md
├── HARDWARE-TESTS.md
└── LICENSES.md
```

O README principal e a documentação de arquitetura também serão atualizados.

O site oficial faz parte do repositório. A implementação seguirá sua estrutura Astro, TypeScript e GSAP, adicionando conteúdo para apresentar:

- Conexão de acessórios pela Dynamic Island.
- Configuração visual de controles.
- Calibração e remapeamento.
- Widget de baterias.
- Navegação por gamepad.
- Gaming Mode.
- Gaming Overlay.

As capturas mostrarão a interface realmente implementada, em ambientes privados e com conteúdo autorizado para apresentação.

Nenhuma alteração será publicada externamente durante essa etapa.

---

## 21. Goal persistente e acompanhamento

A ferramenta nativa de Goals está disponível. Após a aprovação do plano e entrada no modo de execução, será criada a seguinte Goal.

> Implementar integralmente o ecossistema nativo de suporte a controles, gerenciamento de gamepads, navegação por controle e Gaming Mode do Quickintosh, cumprindo todos os requisitos funcionais, visuais, arquiteturais, de compatibilidade, documentação e qualidade definidos no plano aprovado.

A Goal permanecerá ativa durante toda a implementação.

### Registro persistente

Também serão criados registros de acompanhamento dentro da documentação do projeto.

- Plano aprovado.
- Fases e subtarefas.
- Matriz dos 38 grupos de requisitos.
- Decisões arquiteturais.
- Progresso de implementação.
- Resultados dos testes.
- Problemas encontrados e respectivas correções.
- Evidências visuais.
- Hardware validado.
- Bloqueios externos.
- Próxima ação pendente.

Cada subtarefa poderá assumir um dos seguintes estados:

| Estado | Significado |
|---|---|
| Pendente | Trabalho ainda não iniciado |
| Em desenvolvimento | Implementação em andamento |
| Implementado | Código disponível, validação pendente |
| Validado automaticamente | Testes automatizados aprovados |
| Validado visualmente | Interface revisada |
| Validado em hardware | Teste físico comprovado |
| Bloqueado | Dependência externa identificada |
| Concluído | Critérios aplicáveis integralmente atendidos |

A conclusão de uma fase não interromperá a execução. O trabalho seguirá autonomamente para as fases seguintes, mantendo os registros atualizados para sobreviver a mudanças de contexto ou sessão.

---

## 22. Critérios finais de conclusão

A Goal somente será encerrada quando a auditoria final confirmar:

- [ ] Controller Manager funcional e resiliente.
- [ ] Descoberta, hotplug e reconexão.
- [ ] Detecção de capacidades reais.
- [ ] Prevenção de dispositivos duplicados.
- [ ] Configurações nativas completas.
- [ ] Representações gráficas interativas.
- [ ] Dynamic Island integrada.
- [ ] Control Center integrado.
- [ ] Widget de baterias integrado.
- [ ] Remapeamento avançado funcional.
- [ ] Calibração e sensibilidade.
- [ ] Feedback, iluminação, sensores e touchpad conforme suporte.
- [ ] Perfis inteligentes e persistentes.
- [ ] Navegação integral pelas superfícies previstas.
- [ ] Prompts contextuais.
- [ ] Teclado virtual.
- [ ] Gaming Mode nativo.
- [ ] Biblioteca unificada.
- [ ] Gaming Overlay com roteamento seguro.
- [ ] Multiplayer local.
- [ ] Assistente inicial.
- [ ] Acessibilidade.
- [ ] Diagnósticos e exportação sanitizada.
- [ ] Compatibilidade com Steam Input.
- [ ] Funcionamento sem dependências opcionais.
- [ ] Desempenho medido e revisado.
- [ ] Traduções completas.
- [ ] Testes automatizados e de regressão aprovados.
- [ ] Validação visual de todas as telas.
- [ ] Matriz de compatibilidade publicada na documentação local.
- [ ] Licenças verificadas.
- [ ] Documentação e site atualizados localmente.
- [ ] Ausência de funcionalidades fictícias e placeholders indevidos.
- [ ] Ausência de regressões críticas conhecidas.
- [x] Bloqueios de hardware documentados e explicitamente aceitos pelo usuário em 20/12/2026 para a [versão local sem testes físicos](controllers/HARDWARE-TESTS.md).
- [ ] Auditoria individual dos 38 grupos de requisitos concluída.

O plano acima registra o escopo original. O [objetivo de entrega](controllers/GOAL.md) e a [matriz de acompanhamento](controllers/STATUS.md) registram as decisões posteriores, a implementação e os testes. A publicação do site está adiada por orientação do usuário.

A aprovação deste plano autorizará a criação da Goal e a implementação integral das 15 fases em modo de execução. Commits, publicação externa e ativação na sessão de produção continuarão dependendo das respectivas autorizações explícitas.
