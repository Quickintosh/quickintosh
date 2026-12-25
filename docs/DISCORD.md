# Discord na Dynamic Island

## O que cada modo detecta

A shell observa PipeWire para detectar chamadas básicas. Uma combinação Discord/WebRTC de entrada e saída pode indicar chamada mesmo sem companion; isso **não** informa nome do canal, avatar ou quem está falando.

Para a integração completa, o companion roda dentro do renderer do cliente já modificado e publica somente metadados de voz em `127.0.0.1:6891`. Não lê mensagens, não solicita token e não transmite áudio. Com a ilha habilitada e desbloqueada, a shell escuta a porta e inicia o broker quando um cliente chama; ele termina 30 segundos depois que o último cliente saiu. Não exponha a porta à rede.

Prioridade padrão: **Canary → PTB → Stable → Equibop**. Ajustável em Settings → Dynamic Island → Voice calls. Chamadas de DM e de servidor são suportadas. Streamer mode pode ocultar nomes/detalhes conforme suas preferências.

## NixOS: instalação declarativa recomendada

```nix
quickintosh.discord = {
  enable = true;
  clients = [ "canary" ]; # ou [ "canary" "ptb" "stable" ]
};
```

O módulo compila Equicord com o companion e instala os canais selecionados usando esse mod. Não instale simultaneamente outra variante do mesmo canal por outro módulo: remova o pacote duplicado ou adapte sua própria derivação. Se você usa plugins próprios/uma distribuição especial, prefira integrar o companion ao mod existente.

Depois do rebuild, **reinicie você mesmo o cliente** quando puder sair da chamada. Uma versão que já estava aberta continua executando o código antigo. A shell e os instaladores não derrubam sua chamada para forçar recarga.

## Equibop

Abra o Equibop uma vez para gerar a configuração e então execute:

```sh
quickintosh-discord-install
```

O instalador preserva o build escolhido, acrescenta o companion e usa `equicordDir` quando necessário. Ele requer o ASAR/configuração gerados pelo próprio Equibop. Reinicie o Equibop depois da instalação. Backups ficam em `~/.local/state/nixos-rice/voice-backup/`.

## Vencord / Equicord existentes em diretório gravável

Para um mod já instalado no seu home:

```sh
quickintosh-discord-install --renderer /caminho/do/seu/mod/renderer.js
```

Use o `renderer.js` real do mod, não um arquivo inventado nem arquivos de autenticação. O comando mantém backup e evita duplicar o companion. Para arquivos imutáveis em `/nix/store`, use a opção declarativa acima ou acrescente `shell/src/rosa/discord-bridge.js` ao renderer no `postInstall` da sua derivação Nix.

## Discord gerenciado pelo Shade

O instalador reconhece clientes em execução em diretórios gerenciados `clients/.../resources`, preserva o bootstrap e inclui um hook Electron separado. Ele só modifica formatos reconhecidos. O empacotador público ASAR vem no bundle; formatos ou layouts diferentes exigem adaptação, não são sobrescritos às cegas.

Com esse Discord aberto:

```sh
quickintosh-discord-install
```

Reinicie depois, no momento que preferir. A integração não inclui Shade, seu código privado, chaves ou licenças; instale o cliente legitimamente por conta própria.

## Atualizações e limites

O monitor independente observa os diretórios conhecidos por inotify e reaplica hooks substituídos por updates. Nunca reinicia o cliente. Reparos de bootstrap passam a valer na próxima inicialização; uma mudança nas APIs privadas do Discord ainda pode exigir atualização do companion. Não há garantia de compatibilidade eterna com updates de terceiros.

No modo externo básico, a ilha não inventa participantes, fotos ou botões funcionais. Quando chegam metadados completos do companion, eles têm prioridade.

## Testar sem interromper a chamada

```sh
quickintosh ipc call voice status
```

- `active: true`: chamada detectada.
- `external: true`: fallback PipeWire, sem metadados completos.
- `metadataClients`: clientes que publicaram metadados.
- `controls: true`: controles disponíveis para a sessão publicada.

Se aparecer apenas fallback, confirme qual executável/instalação do Discord você abriu; reinicie o cliente que recebeu o companion, habilite a integração nas Settings e confira Streamer mode. Se nada aparecer, confirme que o Discord usa PipeWire/PulseAudio da sessão e que a ilha não está desabilitada, bloqueada ou oculta em fullscreen.

Mais detalhes e testes: [README técnico da voz](VOICE-CALLS.md).

## Chamadas recebidas na ilha

O companion publica o estado `incoming` para chamadas de DM/grupo que estão tocando para o usuário local. A ilha expande o cartão e oferece atender (verde) e recusar (vermelho) quando os métodos do cliente estão disponíveis. Clicar no restante do cartão recolhe a ilha sem rejeitar a chamada. O cancelamento pelo chamador limpa o cartão. Uma chamada recebida tem prioridade sobre outra chamada conectada.

O Não Perturbe impede a expansão automática. Ative/desative a expansão em Settings → Dynamic Island → Voice calls → Expand incoming calls. Depois de instalar esta versão, reinicie o Discord manualmente quando puder interromper a chamada; o processo já aberto pode continuar com o companion antigo.

Outros aplicativos podem fornecer uma notificação com categoria `call.incoming` (ou `x-quickintosh.call.incoming`) e ações `accept`/`answer`/`call.accept` e `reject`/`decline`/`call.reject`. A ilha invoca as ações publicadas pelo próprio aplicativo; não simula cliques nem captura credenciais. Notificações comuns de mensagem não são tratadas como ligações. O app precisa encerrar a notificação ao cancelar/atender a chamada. Uma chamada atendida pode continuar sendo identificada pelo PipeWire quando o app publica streams ativos com `media.role=Communication` ou `phone`.

Não existe uma API universal Linux para atender chamadas em qualquer aplicativo: apps que não publicam o estado/ações precisam de um adaptador próprio. Navegadores que não expõem a função de comunicação no PipeWire não podem ser classificados como chamada apenas por usarem o microfone. Controles e participantes não são inventados no fallback.

### Toque da shell

Settings → Sound → Incoming Calls permite habilitar o toque da shell, ajustar o volume e escolher Opening (FaceTime), Reflection ou arquivo local. Opening é o padrão tradicional do FaceTime adotado por esta rice; o padrão pode variar conforme a versão/configuração do macOS. As fontes dos arquivos Apple estão em `shell/src/rosa/ringtones/SOURCES.json` e conservam seus direitos originais.

O toque da shell para ao atender, recusar, recolher o cartão, cancelar a ligação, sair/bloquear a shell ou ativar Não Perturbe. Ele não altera as preferências de som dos aplicativos. Para evitar dois toques simultâneos, desative o toque nativo do app quando optar pelo da shell. O Não Perturbe silencia os sons emitidos pela shell; não consegue impedir todo áudio que terceiros decidam reproduzir.

### Fotos e indicadores de acesso

Fotos recebidas como WebP, GIF, JPEG ou PNG do CDN oficial são normalizadas para PNG de 256 px, inclusive antes de o destinatário atender. O cache preserva a última foto durante falhas de rede e as tentativas de download não bloqueiam eventos de mute/deafen. Avatares padrão do Discord também são aceitos. A normalização segue os [formatos e tamanhos documentados pelo Discord](https://github.com/discord/discord-api-docs/blob/main/developers/reference.mdx#image-formatting).

O indicador de microfone representa uma conexão de captura ativa no PipeWire, não uma confirmação de que sua voz está sendo transmitida pela rede. Um cliente pode manter o microfone aberto mesmo sem estar transmitindo na chamada. Streams suspensos, desabilitados e conexões pausadas não ativam o indicador; uma captura real ativa continua sendo informada. As exceções por aplicativo permanecem nas configurações de privacidade.

## Reparação automática independente da shell

Para clientes/mods graváveis já instalados:

```sh
./tools/install-discord-auto-repair.sh
systemctl --user status quickintosh-discord-watch.service
journalctl --user -u quickintosh-discord-repair.service -n 20
```

O instalador copia somente o companion e seu instalador para o perfil local e ativa um monitor inotify por usuário, sem consultas periódicas. A descoberta reconhece os executáveis gerenciados em execução e os módulos oficiais em `~/.config/{discord,discordptb,discordcanary}/app-*/modules/discord_desktop_core*`, mesmo com o cliente fechado. Um lock impede instalações concorrentes com o guard da shell. Os arquivos do companion são substituídos atomicamente, inclusive quando a instalação anterior os deixou somente para leitura. Falhas do guard são tentadas novamente, não marcadas como concluídas.

O monitor não reinicia Discord nem a chamada. Quando uma atualização substitui o bootstrap e o cliente já inicia sem o hook, o reparo prepara a próxima abertura; feche e reabra o cliente quando puder. Node e o empacotador público ASAR do bundle são usados nos clientes empacotados; o módulo oficial não exige reempacotar ASAR. Formatos não reconhecidos são recusados e registrados no journal. Não são lidas credenciais, mensagens ou áudio.

O monitor aguarda eventos de gravação/renomeação nos diretórios de clientes. Atualizações em sequência são agrupadas por três segundos; erros têm até três novas tentativas com espera crescente. Arquivos já corrigidos são verificados pelo cabeçalho ASAR sem extrair o pacote inteiro. Antes da substituição, o instalador compara inode, tamanho e horário para evitar sobrescrever uma atualização concorrente. O antigo timer é desativado e o guard da shell cede ao serviço independente. O teste `tests/test_discord_watch.py` verifica eventos reais, agrupamento e ausência de reparos em repouso num home temporário.

O pacote de reparação inclui também `electron-menu.cjs`, exigido pelo companion.
O empacotador público ASAR vem fixado no bundle do Quickintosh: o instalador
procura `QUICKINTOSH_ASAR`, o comando no PATH ou o bundle registrado. A antiga
pasta `Shade/ShadeSelfbot/node_modules` permanece apenas como compatibilidade.
O serviço usa o comando separado `quickintosh-discord-repair`; não sobrescreve
o lançador `quickintosh-discord-install` gerenciado pelo instalador Arch.
Arquivos já corrigidos não exigem reempacotamento. O teste de instalação usa um
home temporário e systemctl simulado; o teste com o ASAR real confere um roundtrip
do bootstrap e de bytes binários, além da atualização idempotente do companion.

## Cliente oficial e fotos da chamada

As instalações oficiais atualizadas por usuário carregam o companion pelo
`discord_desktop_core/index.js` da versão instalada. O instalador preserva
`module.exports = require('./core.asar')`, acrescenta somente seu próprio hook
e guarda o original em backup. Entradas com formato desconhecido ou redirecionadas
por symlink são recusadas; nenhuma credencial é lida. O monitor acompanha também
a criação e a substituição desses módulos nas versões Stable, PTB e Canary.

Sem esse hook, a detecção externa pode mostrar apenas a inicial do aplicativo:
o processo de áudio não fornece fotos dos participantes. Após instalar o reparo,
a próxima abertura do Discord carrega os metadados e avatares. O reparo não
reinicia o cliente. Uma chamada real e o download das fotos na rede da sessão
ainda precisam ser confirmados após essa abertura; testes com fixtures não
substituem essa confirmação.

### Discord oficial sem mod: múltiplos runtimes

O cliente oficial pode compartilhar `webpackChunkdiscord_app` entre o aplicativo
e runtimes auxiliares. O companion examina todos os caches retornados pelo
callback, em vez de reter somente o último (que pode não conter os stores de
voz). Isso dispensa Vencord/Equicord na descoberta de participantes e avatares.
O teste `voice/test-store-discovery.cjs` reproduz a sequência de runtimes do PTB
e verifica a publicação de avatar. A correção também foi validada em chamadas
reais dos clientes oficiais Stable e PTB, com a foto visível na ilha compacta
e no cartão expandido.

### Instalação automática e atualizações

A instalação Arch inclui os arquivos do reparador e as unidades de usuário,
com backup e rollback pelo instalador. O login e a sessão Quickintosh iniciam
o único monitor automaticamente; não é necessário executar o instalador de
mods. No NixOS, a unidade é instalada com `quickintosh.enable`, mesmo quando
a opção de clientes com Equicord está desabilitada. Essa opção continua opcional.

O monitor atende às pastas oficiais `app-*` e às versões numéricas como
`0.0.118`, observa novos diretórios e repara substituições do módulo de voz.
Em repouso, bloqueia em inotify, sem timer de polling. Gravações em sequência
são agrupadas; a descoberta dos diretórios só se repete quando a estrutura muda.
O serviço não reinicia o Discord nem chamadas. Se um atualizador iniciar o
cliente antes de concluir o reparo, o hook corrigido entra na próxima abertura.
Mudanças incompatíveis futuras do Discord são registradas e recusadas sem
sobrescrever arquivos desconhecidos; não se promete compatibilidade eterna
com uma API interna de terceiros.

### Native call controls in auxiliary runtimes

Discord's auxiliary webpack runtimes can export RPC proxies that advertise
arbitrary properties as functions. Capability discovery rejects these generic
property-access wrappers and selects the real local audio/channel actions. It
uses the client's default audio context and reads `isSelfMute`/`isSelfDeaf`
(or the older getter names) so local state follows the actions immediately.
Tests cover those proxies before genuine exports in Stable/PTB/Canary fixtures.
The repair was also verified in a real official PTB call: mute/unmute,
deafen/undeafen and disconnect, with audio preferences restored afterward.

### Onda da chamada

A bolha compacta sobrepõe duas ondas em 16 barras. O áudio recebido do WebRTC entra pela esquerda em verde. O sinal da entrada conectada ao cliente, antes do processamento interno do Discord, entra pela direita em amarelo translúcido. O medidor lê blocos de 64 ms em memória, sem salvar áudio ou enviá-lo ao companion. O monitor de entrada para quando a bolha sai de exibição ou o cliente sinaliza mudo. Sem um fluxo compatível, a interface usa o estado de fala informado pelo companion, sem medir volume. Em chamadas de grupo, o lado verde representa a mistura dos participantes.
