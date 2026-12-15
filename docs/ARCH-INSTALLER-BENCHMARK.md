# Instalador Arch · relatório de validação

Referência pública `1794e3ed141ccd8920f10b4c42db4530db0656a1`. Reinstalação medida com a Release assinada `9a8c513756e5314cf61fac407e35270c3b39e5f8`. As instalações limpas usaram `c111c10b`.

## Ambiente e método

Os ensaios usaram a imagem oficial Arch Linux x86_64 de dezembro de 2026, com assinatura e SHA-256 verificados, em máquinas KVM descartáveis. O perfil normal recebeu 4 vCPU e 5.632 MiB. Cada execução partiu de um overlay conhecido, usou o mesmo NAT e respondeu às perguntas pelo mesmo pseudoterminal.

Um controlador externo marcou as quatro etapas com relógio monotônico, amostrou CPU, memória usada e bytes recebidos pela interface da VM e preservou o log técnico. CPU representa a fração ocupada de todos os vCPU durante as etapas. Downloads incluem todo tráfego recebido pela VM nesse intervalo. Resultados interrompidos foram mantidos como testes de recuperação e excluídos das comparações diretas.

## Instalação limpa de `c111c10b`

O cache oficial do Nix permaneceu disponível nas duas execuções. A VM com a [Release assinada](https://github.com/Quickintosh/quickintosh/releases/tag/arch-c111c10b00ecf8a49fe0a7fb04f36d8fc6beeeab) importou os 19 caminhos publicados e registrou `cache=release`. Finder e quickintosh-anima ainda exigiram compilação local.

| Métrica | Sem cache Quickintosh | Com cache Quickintosh |
|---|---:|---:|
| Sistema | 89,29 s | 88,06 s |
| Ambiente gráfico | 11.478,30 s | 3.275,93 s |
| Vídeo e aplicativos | 63,59 s | 62,02 s |
| Sessão e integrações | 40,68 s | 43,57 s |
| Tempo total | 3h14min32s | 57min50s |
| Pico de memória | 4.431,25 MiB | 3.376,32 MiB |
| CPU média | 48,50% | 44,40% |
| Dados recebidos | 8.128,30 MiB | 8.201,48 MiB |

Na mesma revisão, o cache reduziu a duração em 70,27% e o pico de memória em 23,81%. O tráfego recebido aumentou 0,90%. A execução sem cache reutilizou a VM após duas tentativas interrompidas na confirmação do pacman. A execução com cache começou em um novo clone da imagem inicial. O controlador enviou `exit` após a mensagem de sucesso apenas no ensaio sem cache.

O script público verificado em 15/12/2026 aponta para `eaea8d34`. Essa revisão atualizou Geometry e permite reutilizar sete das oito saídas principais da Release anterior quando falta o cache da revisão. O tempo total dessa versão pública permanece sem medição.

## Referência e recuperação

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

O ganho total de 92,23% supera o objetivo de 40–70% para reinstalação neste estado medido. As pequenas regressões nas etapas 1, 3 e 4 ficam dentro de aproximadamente 1,1 s. O resultado dominante vem da reutilização segura do bundle já presente.

## Recursos limitados

O teste automatizado cobre a seleção de recursos. Retiramos a medição de 17,66 s atribuída a 2 vCPU e 4 GiB. O log registrou dois núcleos de compilação e os contadores de CPU divergem do perfil esperado. A configuração reduzida permanece sem medição validada.

## Cache, integridade e publicação

O workflow gratuito do GitHub Actions compilou compositor, duas variantes Quickshell, Noctalia e o Finder completo. A Release `9a8c5137` contém 45 arquivos e 159.189.120 bytes. São 19 caminhos Nix assinados. Todos foram verificados localmente e os oito roots fixados pelo instalador também foram verificados diretamente pela URL HTTPS.

Um store isolado aceitou o NAR original e rejeitou o mesmo NAR sem assinatura. Uma cópia truncada falhou com `Truncated zstd input`. O fallback sem Release e a continuação por compilação local são cobertos pelos testes em pseudoterminal. Um store real corrompido por interrupções foi reparado pelo Nix e a instalação seguinte concluiu.

A chave privada ficou somente no secret do ambiente `arch-release`. O workflow recebe a chave pela entrada padrão do assinador e não a grava no workspace. Fontes e licenças redistribuíveis acompanham os artefatos. A Release fica abaixo do limite de 192 MiB definido pelo projeto.

## Cobertura funcional

Foram aprovados 51 testes automatizados do instalador. Eles cobrem português, inglês e espanhol, terminal estreito, `NO_COLOR`, atividade dinâmica, falha por etapa, cancelamento, Mesa, rota NVIDIA simulada, Ardia opcional, Discord, cache ausente e importação inválida. Na VM real foram verificados bundle, Mesa, Discord, Spotify, sessão Wayland, PAM e socket do Nix.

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
