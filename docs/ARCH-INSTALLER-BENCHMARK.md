# Instalador Arch · medição parcial

A referência é `1794e3ed141ccd8920f10b4c42db4530db0656a1`. O template público dessa revisão é idêntico ao da base local `afa8b835`. Não houve instalação no sistema do usuário.

## Resultados locais

| Medição | Referência | Alterado | Redução |
|---|---:|---:|---:|
| Validação e ativação em perfil novo, mediana | 189,875 ms | 159,620 ms | 15,9% |
| Validação e ativação no mesmo perfil, mediana | 133,130 ms | 115,395 ms | 13,3% |
| CPU do processo Python nos 36 ensaios | 1,824 s | 1,785 s | 2,1% |
| Pico de RSS do Python | 31.612 KiB | 31.588 KiB | 0,08% |
| Chamadas a nix build com Mesa, Ardia e Discord ausente | 4 | 2 | 50% |

As duas primeiras linhas abrangem parte da etapa 4. A CPU e a memória excluem os processos filhos. A contagem de chamadas compara o template antigo com o teste em pseudoterminal, com comandos substituídos. Não representa redução no tempo de compilação. A otimização do perfil mantém a verificação do compositor, espera sua saída por um pipe e reduz a serialização do registro de recuperação.

O ensaio usou CachyOS x86_64 em Bubblewrap, sem sessão gráfica, com o mesmo store somente leitura, 28 CPUs lógicas disponíveis e 15,5 GiB de RAM física compartilhada. Foram dois blocos de nove perfis por versão em ordem anterior, alterado, alterado, anterior. Cada perfil recebeu duas ativações consecutivas. Não houve download. O cache de páginas do host permaneceu compartilhado. Os tempos baixos são sensíveis à carga do host. Para reproduzir a partir do repositório com os artefatos disponíveis, execute:

```sh
installer/bench-profile.sh /nix/store/ajs7b9741rqdl8lpdgdl3y57j2swzjii-quickintosh-arch-bundle /nix/store/bficd8wyd4g29cwdb22irbsw3phq6ivv-nixGLIntel
```

### Cache

Nix 2.36.0, stores temporários e uma chave descartável de teste. Foram usados Geometry 1.2.0 e Hyprglass 1.1.0 já disponíveis localmente, sem compilar a revisão candidata. Para cada uma das cinco repetições, o store voltou ao estado com as dependências presentes e os dois plugins ausentes. O cache local assinado forneceu 2 de 2 plugins, com 616.743 bytes de arquivos NAR comprimidos. A mediana de importação foi 57,8 ms e a de nova consulta com ambos presentes foi 41,3 ms. O pico de RSS do comando de importação foi 41.268 KiB. Os testes separados com assinatura removida e arquivo truncado falharam como esperado. A continuação após falha foi exercitada no terminal simulado.

### Instalação completa

| Etapa | 1794e3ed | Candidata | Ganho |
|---|---|---|---|
| Sistema | indisponível | indisponível | — |
| Ambiente gráfico | indisponível | indisponível | — |
| Vídeo e aplicativos | indisponível | indisponível | — |
| Sessão e integrações | parcial | parcial | — |
| Total | indisponível | indisponível | — |

O ambiente não resolveu os domínios do GitHub, bloqueou o socket do Nix e não ofereceu uma VM Arch com systemd. A avaliação offline no store somente leitura também precisou criar uma entrada. Faltam o teste de distribuição HTTPS, o uso real de NVIDIA e Mesa em sessão, registro de serviços, aplicativos, atualização completa e o consumo de recursos da árvore de processos. Nenhuma meta percentual da instalação completa foi demonstrada.

Para a validação de publicação, use clones de uma VM Arch e o mesmo limite de rede. Restaure o snapshot antes de cada par e alterne a ordem das versões. Compare cache vazio, Release válida, Release ausente ou danificada e reinstalação sobre o mesmo conjunto de dependências. Repita com 2 vCPU e 4 GiB. Registre as quatro etapas pelo relógio monotônico do controlador do PTY, inclusive na versão anterior. Colete CPU e pico de memória da VM incluindo o daemon, bytes recebidos na interface dedicada e caminhos substituídos por origem. Teste interrupção, nova tentativa e preservação da geração anterior. Calcule 100 × (1 − mediana nova / mediana anterior) para cada cenário. Não misture medições locais de perfil com essa série.
