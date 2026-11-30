# RAM: segunda rodada sem mudar a interface

## Resultado aplicado

Foi removida uma retenção de metadados no backend da bandeja de arquivos.
`preview_pending` guardava permanentemente o hash de cada arquivo/versão cuja
miniatura havia sido gerada. Agora o hash sai do conjunto quando a geração
termina com sucesso. A miniatura PNG permanece no cache em disco, e consultas
posteriores continuam retornando sua URI imediatamente, antes de consultar
ou agendar qualquer trabalho. Não há descarte de imagem, painel ou textura.

O comportamento de falha foi preservado: arquivos cuja geração falha continuam
suprimidos para não introduzir tentativas repetidas ou novos subprocessos.
Isso corrige o crescimento por miniaturas concluídas, não todo crescimento
possível de `preview_pending` nem todo consumo da shell. O custo desse registro
é pequeno por arquivo; não há evidência de centenas de megabytes recuperados
na sessão atual. A bandeja estava vazia durante a ativação.

Cinco testes passaram em `tests/test_shelf_preview_lifetime.py`:

- uma única tarefa enquanto a miniatura ainda está pendente;
- entrega do mesmo evento e retorno imediato do cache após terminar;
- geração real em thread com PNG final idêntico byte a byte;
- preservação da supressão de falhas e liberação da chave após sucesso mesmo
  quando o consumidor do evento desconecta;
- 500 versões concluídas sem acumular chaves de sucesso, mantendo os 500 PNGs.

Ativação: somente o backend dedicado da bandeja foi reiniciado. O PID principal
permaneceu o mesmo, a bandeja voltou a `ready`, e o estado da shell antes/depois
foi idêntico. Nenhum serviço de aplicação, compositor ou processo principal da
shell foi interrompido. Nenhum QML, painel, animação, resolução/FPS, shader,
preferência ou efeito foi alterado. O entrypoint Python da sobreposição local
é um arquivo real, garantindo que os imports usem os módulos irmãos atualizados.
A receita canônica já copia esses arquivos durante a montagem.

## Medição e candidato rejeitado

A medição real inicial do processo principal foi aproximadamente 1,13 GiB RSS,
959 MiB PSS e 85 MiB de swap proporcional. A unidade systemd mostrava cerca de
3,1 GiB, mas também continha processos auxiliares de navegadores e page cache.
Mover esses processos para outro cgroup não foi tratado como economia real.
Nenhuma aplicação foi encerrada para reduzir esse número.

Foi testado jemalloc 5.3.1 padrão, sem parâmetros de purga, coleta forçada ou
redução de arenas. A shell de teste usou compositor privado, HOME/config/cache
privados, bus pessoal indisponível e a mesma fonte QML nas duas fases. A
configuração real foi copiada para HOME/.config/quickintosh, endereço consultado
por ShellConfig. Cada fase executou duas voltas em oito painéis e oito páginas
da ilha, totalizando 32 pares abrir/fechar por fase, seguidos de 15 s de espera.
O compositor privado renderizava por software. O teste não substitui validação
no driver real nem mede apenas o custo do wallpaper.

Amostras finais em MiB (KiB de `/proc/PID/smaps_rollup` divididos por 1024):

| Métrica | glibc | jemalloc |
|---|---:|---:|
| RSS | 1.343,7 | 964,4 |
| PSS residente | 1.116,2 | 733,4 |
| Swap proporcional | 0 | 354,9 |
| PSS + swap proporcional | 1.116,2 | 1.088,3 |

A aparente queda de RSS não é memória inteiramente liberada. Considerando
PSS + swap, a diferença foi apenas 27,9 MiB, cerca de 2,5%, sem repetição que
estabeleça um ganho robusto. A mediana dos roundtrips IPC foi 1.943 ms versus
2.500 ms nesse ambiente pesado. Esses tempos incluem criação do CLI e espera
por IPC, portanto **não são tempos de abertura ou primeiro frame**. Não provam
uma regressão de 29% na interface real, mas tampouco sustentam equivalência de
responsividade. O candidato foi rejeitado e não foi aplicado ao usuário nem
adicionado ao launcher de produção. Não há LD_PRELOAD/MALLOC_CONF novo na
sessão pessoal. Nenhum purge periódico ou background_thread foi habilitado.

O harness agora permite configurar `QI_MEMORY_CONFIG`,
`QI_MEMORY_IDLE_SECONDS` e `QI_MEMORY_ALLOCATOR` apenas nos testes privados.
Também grava o resultado de cada fase antes de começar a próxima, evitando
perder a referência caso a fase seguinte falhe. Os logs e amostras brutos ficam
localmente em `~/.local/state/quickintosh/reviews/allocator-memory-20261128/`;
não foram publicados perfis, configurações ou capturas pessoais.

## Limites

Não foi comprovada outra redução grande da RAM total sob as restrições atuais.
Não foram sacrificados prewarm, cache de painéis, prontidão do vidro, qualidade
de imagem ou velocidade para obter um número menor. A correção aplicada evita
uma retenção específica ao longo do uso; não se deve atribuir a ela uma queda
global em percentuais nem confundir um reinício com otimização.

Referências oficiais: [jemalloc manual](https://jemalloc.net/jemalloc.3.html),
[guia de ajuste](https://github.com/jemalloc/jemalloc/blob/dev/TUNING.md) e
[Qt Image/sourceSize](https://doc.qt.io/qt-6/qml-qtquick-image.html). Os caches de
imagens e limites de decodificação foram revisados, mas não foram reduzidos nem
mudados sem evidência de equivalência visual e de latência.
