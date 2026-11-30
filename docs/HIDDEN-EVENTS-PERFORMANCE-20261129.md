# Ilha oculta: expansão automática e auditoria de 29/11/2026

## Comportamento implementado

Uma expansão automática recebida durante a ocultação revela primeiro a cápsula vazia. O conteúdo compacto e as atividades laterais ficam suspensos nessa fase. A expansão só começa quando a animação de revelação chega a 98,5% e decorre um intervalo de 24 ms para apresentar a cápsula limpa. No fim do evento, o cartão recolhe completamente antes de liberar a ocultação ociosa. Novos eventos durante o fechamento reiniciam a revelação; bloquear/desabilitar a ilha cancela a sequência. Movimento reduzido é respeitado.

A coordenação usa bindings e sinais. Há apenas um Timer disparado uma vez por revelação; nenhum polling nem processo adicional. O caminho especial usa apresentação de 240 ms e resposta de expansão de 0,28; os tempos das expansões normais permanecem iguais. Os ganchos do adaptador são verificados na integração para detectar mudanças incompatíveis no código de origem.

## Validação isolada

Foi usado Sway headless/pixman em socket privado, HOME/config/cache temporários, sem acesso ao D-Bus da sessão. O teste instancia IslandWindow real e instrumenta os frames somente na cópia de teste. A configuração e o ponteiro de fonte da sessão do usuário não foram alterados.

- Revelação vazia → expansão → recolhimento → ocultação: passou.
- Nenhum frame abriu o conteúdo antes do limiar de revelação.
- 12 interrupções rápidas e modo de movimento reduzido: passaram.
- Mais cinco ciclos completos passaram; tempo total observado até expansão praticamente completa: 822–1375 ms, incluindo animações, renderização e consultas IPC.
- Integração repetida é idempotente; seus ganchos foram verificados.
- Normalização de notificações passou, inclusive avatares, anexos explícitos, fallback, espaços, markup e emoji.
- Política de ícones: 450 combinações passaram.
- Settings: 48 páginas × três ciclos por versão, 144 navegações, nenhum erro de carregamento.
- Suite Settings: cinco testes executados passaram, cinco testes dependentes de ambiente foram ignorados; não representam cobertura de UI adicional.
- Teste de branding/About atualizado para a janela nativa: passou.

## Memória e responsividade

Comparação com `neutral-menus-20261129`, candidata `island-reveal-20261129`. São versões combinadas; não atribuir toda diferença apenas à nova coordenação da ilha.

| Medida | Anterior | Candidata |
|---|---:|---:|
| PSS shell ociosa depois dos ciclos | 554,7 MiB | 544,9 MiB |
| PSS Settings, ciclo 1 | 235,9 MiB | 229,8 MiB |
| PSS Settings, ciclo 2 | 239,9 MiB | 242,9 MiB |
| PSS Settings, ciclo 3 | 243,8 MiB | 237,9 MiB |
| Mediana navegação Settings + IPC | 204,2 ms | 205,0 ms |
| p95 navegação Settings + IPC | 446,0 ms | 426,2 ms |
| CPU ociosa Settings, amostra de 1,5 s / um núcleo | 0% | 0,67% |

Foram realizados 48 pares de abertura/fechamento de painéis/prateleira por versão. Não houve crescimento contínuo de PSS na candidata nos três ciclos. A mediana IPC dos painéis variou de 91,4 para 113,6 ms, embora o máximo tenha caído de 537 para 348 ms: não há evidência suficiente para declarar ganho de velocidade. Nenhuma das duas versões usou swap nesses registros.

## Limites e pendência detectada

Não é possível garantir ausência absoluta de lag: na renderização por software ainda houve intervalos de frame de 77–322 ms nos cinco ciclos da ilha (p95 por ciclo 26–56 ms). Estes números não comprovam fluidez na GPU/monitor do usuário. Não foram alterados shaders, qualidade de imagem, resolução nem frequência para melhorar artificialmente a medição.

As fontes locais de review referenciam um ambiente Python do Nix que já não existe: `5rziv4y1hvkimk8d1x20k7afh9p5z1qd-python3-3.14.7-env`. Isso impede validar completamente os workers de bateria/prateleira nessas cópias. A receita versionada declara Pillow, GI, PyMuPDF, rembg e onnxruntime corretamente. Tentou-se recuperar pelo cache com compilação local desabilitada (`max-jobs=0`), mas a composição do ambiente requer uma derivação sem substituto disponível. Não foi substituída por um Python incompleto nem feita compilação pesada. Essa dependência precisa ser reconstruída/restaurada para comprovar esses fluxos de ponta a ponta.

Os testes cobrem navegação e os fluxos descritos, não todas as ações de hardware, rede, autenticação e serviços de cada página. Não houve ativação destas alterações na sessão atual.

Dados resumidos: [reviews/hidden-events-20261129](reviews/hidden-events-20261129). Teste reproduzível: `tests/check_hidden_event_reveal_ui.py`, exige QUICKINTOSH_TEST_SOURCE, QUICKINTOSH_REVIEW_DIR, QUICKINTOSH_TEST_QS e XDG_RUNTIME_DIR/ WAYLAND_DISPLAY de compositor privado.
