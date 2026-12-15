# Instalador Arch · relatório de validação

Referência pública `1794e3ed141ccd8920f10b4c42db4530db0656a1`. Candidata medida e publicada como Release assinada em `9a8c513756e5314cf61fac407e35270c3b39e5f8`. O sistema do usuário não foi alterado.

## Ambiente e método

Os ensaios usaram a imagem oficial Arch Linux x86_64 de dezembro de 2026, com assinatura e SHA-256 verificados, em máquinas KVM descartáveis. O perfil normal recebeu 4 vCPU e 5.632 MiB. O perfil reduzido recebeu 2 vCPU e 4.096 MiB. Cada execução partiu de um overlay conhecido, usou o mesmo NAT e respondeu às perguntas pelo mesmo pseudoterminal.

Um controlador externo marcou as quatro etapas com relógio monotônico, amostrou CPU, memória usada e bytes recebidos pela interface da VM e preservou o log técnico. CPU representa a fração ocupada de todos os vCPU durante as etapas. Downloads incluem todo tráfego recebido pela VM nesse intervalo. Resultados interrompidos foram mantidos como testes de recuperação e excluídos das comparações diretas.

## Instalação limpa e recuperação

A referência encontrou uma falha reproduzível após instalar o Nix pela primeira vez. O socket estava ativo, mas `/nix/store` ainda não existia. A candidata inicializa o daemon antes da avaliação. Após a retomada, a referência gastou 11.176,75 s no ambiente gráfico e 943,73 s em vídeo e aplicativos. A etapa final dessa execução foi interrompida pelo desligamento da VM, portanto não há total completo comparável e nenhuma porcentagem de instalação limpa é reivindicada.

A candidata foi submetida a desligamentos durante downloads e compilações. A validação revelou e corrigiu dois defeitos adicionais. O Finder agora força a inclusão dos objetos necessários no executável Nautilus, e um store com arquivos truncados é verificado, reparado e tentado novamente uma única vez. Depois do reparo, a instalação concluiu com os resultados abaixo.

| Métrica | Candidata recuperada |
|---|---:|
| Sistema | 1,85 s |
| Ambiente gráfico | 2.020,68 s |
| Vídeo e aplicativos | 154,33 s |
| Sessão e integrações | 41,19 s |
| Tempo total | 2.218,04 s |
| Pico de memória | 3.897 MiB |
| CPU média | 41,98% |
| Dados recebidos | 1.452,53 MiB |

Esse resultado mede recuperação com dependências parciais. Ele não deve ser apresentado como instalação limpa com cache. A Release final não estava disponível no início dessa execução.

## Reinstalação pareada

As duas revisões foram executadas em sequência sobre clones do mesmo estado já instalado, com as dependências disponíveis. A revisão anterior ainda precisou reconstruir seu bundle. A candidata reutilizou a geração e o cache local válidos.

| Métrica | Anterior | Otimizado | Ganho |
|---|---:|---:|---:|
| Sistema | 1,87 s | 1,93 s | -2,79% |
| Ambiente gráfico | 218,84 s | 0,39 s | 99,82% |
| Vídeo e aplicativos | 13,00 s | 14,11 s | -8,58% |
| Sessão e integrações | 1,88 s | 1,88 s | -0,27% |
| Tempo total | 235,59 s | 18,31 s | 92,23% |
| Pico de memória | 2.343 MiB | 1.040 MiB | 55,61% |
| CPU média | 33,58% | 22,96% | 31,61% |
| Dados recebidos | 230,19 MiB | 0,02 MiB | 99,99% |

O ganho total de 92,23% supera o objetivo de 40–70% para reinstalação neste estado medido. As pequenas regressões nas etapas 1, 3 e 4 ficam dentro de aproximadamente 1,1 s e decorrem do agrupamento e das verificações adicionais. O resultado dominante vem da reutilização segura do bundle já presente.

## Máquina com poucos recursos

A Release final foi reinstalada em clone equivalente com 2 vCPU e 4 GiB. O instalador selecionou um trabalho e um núcleo para manter folga para o sistema.

| Métrica | Resultado |
|---|---:|
| Sistema | 1,82 s |
| Ambiente gráfico | 0,35 s |
| Vídeo e aplicativos | 13,56 s |
| Sessão e integrações | 1,94 s |
| Tempo total | 17,66 s |
| Pico de memória | 1.028 MiB |

## Cache, integridade e publicação

O workflow gratuito do GitHub Actions compilou compositor, duas variantes Quickshell, Noctalia e o Finder completo. A Release contém 45 arquivos e 159.189.120 bytes. São 19 caminhos Nix assinados. Todos foram verificados localmente e os oito roots fixados pelo instalador também foram verificados diretamente pela URL HTTPS.

Um store isolado aceitou o NAR original e rejeitou o mesmo NAR sem assinatura. Uma cópia truncada falhou com `Truncated zstd input`. O fallback sem Release e a continuação por compilação local são cobertos pelos testes em pseudoterminal. Um store real corrompido por interrupções foi reparado pelo Nix e a instalação seguinte concluiu.

A chave privada ficou somente no secret do ambiente `arch-release`. O workflow recebe a chave pela entrada padrão do assinador e não a grava no workspace. Fontes e licenças redistribuíveis acompanham os artefatos. A Release fica abaixo do limite de 192 MiB definido pelo projeto.

## Cobertura funcional

Foram aprovados 50 testes automatizados do instalador. Eles cobrem português, inglês e espanhol, terminal estreito, `NO_COLOR`, atividade dinâmica, falha por etapa, cancelamento, Mesa, rota NVIDIA simulada, Ardia opcional, Discord, cache ausente e importação inválida. Na VM real foram verificados bundle, Mesa, Discord, Spotify, sessão Wayland, PAM e socket do Nix.

Limitações permanecem. Não havia GPU NVIDIA física ou sessão gráfica com monitor para validar aceleração ao vivo. O caminho NVIDIA foi avaliado por expressão Nix e pseudoterminal. A instalação limpa de referência não terminou sem interrupção, então os objetivos de 20–40% sem cache e 60–85% com cache continuam sem porcentagem comprovada. Os números reportados acima são observações únicas do ambiente descrito, não medianas de várias máquinas.

## Reproduzir

Execute os testes do instalador a partir da raiz do repositório.

```sh
python tests/test_arch_installer.py
python tests/test_installer_terminal.py
python tests/test_one_command.py
nix --extra-experimental-features 'nix-command flakes' build .#arch --no-write-lock-file
```

O instalador público continua sendo distribuído por este comando.

```sh
curl -fsSL https://quickintosh.github.io/install.sh | bash
```
