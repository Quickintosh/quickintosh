import {observationRequest} from './observation.mjs';
// Fast local routing of direct user requests. Conversation is always the default.
// Never use assistant output, documents or replayed conversation snapshots here.
export function requestRoute(text,{enabled=false}={}){
 if(!enabled)return 'conversation';
 if(observationRequest(text))return 'task';
 let value=String(text).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim();
 value=value.replace(/^(?:(?:beleza|blz|ok|okay|certo|bom|entao|agora|well|now)[,!.]?\s+)+/,'');
 value=value.replace(/^(?:inteligence|intelligence|siri)[,:]?\s+/,'').replace(/^(?:por favor[,]?\s*|please[,]?\s*)/,'').replace(/^(?:(?:voce\s+)?(?:pode|poderia|consegue)|can you|could you|would you|puedes|podrias)\s+/,'');
 if(/^(?:nao|do not|don't)\b/.test(value))return 'conversation';
 if(/\b(?:o que|what|que)\b.*\b(?:tela|screen|pantalla)\b/.test(value))return 'task';
 value=value.replace(/^(?:me ajud[ae] a|quero que voce|preciso que voce|gostaria que voce|i want you to|help me|quiero que|necesito que)\s+/,'');
 const personalComputer=/\b(?:minha|minhas|meu|meus|my|mi|mis|nesta|neste|this)\b/.test(value)&&/\b(?:telas?|screen|pantalla|desktop|mesa|arquivos?|files?|pastas?|folders?|janelas?|windows?|apps?|aplicativos?|computador|computer|pc|armazenamento|disco|storage|disk|ram|memoria|memory|processador|cpu|gpu|downloads)\b/.test(value);
 // Asking how to do something is a conversation, not consent to do it.
 if(/^(?:como (?:eu |posso |faco |se |funciona)|how (?:do|can|does|to)|como puedo|explique|explique-me|explain|o que (?:e|significa)|what (?:is|does)|nao (?:execute|faca|mexa)|do not|don't)\b/.test(value))return 'conversation';
 if(personalComputer)return 'task';
 const action=/^(?:test(?:a|e|ar)|test|limp(?:e|a|ar)|organiz(?:e|a|ar)|apag(?:ue|a|ar)|exclu(?:a|i|ir)|remov(?:a|e|er)|mov(?:a|e|er)|renome(?:ie|ia|ar)|abr(?:a|e|ir)|fech(?:e|a|ar)|instal(?:e|a|ar)|desinstal(?:e|a|ar)|execut(?:e|a|ar)|rod(?:e|a|ar)|cri(?:e|a|ar)|fac(?:a)|faz(?:er)?|constru(?:a|ir)|desenvolv(?:a|e|er)|implement(?:e|a|ar)|corrij(?:a)|consert(?:e|a|ar)|modifi(?:que|ca|car)|alter(?:e|a|ar)|edit(?:e|a|ar)|atualiz(?:e|a|ar)|baix(?:e|a|ar)|copi(?:e|a|ar)|col(?:e|a|ar)|cliqu(?:e)|clic(?:a|ar)|arrast(?:e|a|ar)|digit(?:e|a|ar)|pression(?:e|a|ar)|veja|ve|ver|conte|conta|count|olh(?:e|a|ar)|mostr(?:e|a|ar)|analis(?:e|a|ar)|inspecion(?:e|a|ar)|clean|organize|delete|remove|move|rename|open|close|install|uninstall|run|execute|create|make|build|develop|implement|fix|modify|edit|update|download|copy|paste|click|drag|type|press|look|inspect|show|limpia|organiza|borra|elimina|mueve|abre|cierra|instala|ejecuta|crea|haz|construye|desarrolla|corrige|modifica|actualiza|descarga|copia|pega|arrastra|escribe|pulsa|mira|analiza)\b/;
 const target=/\b(?:ferramentas?|tools?|pc|armazenamento|storage|tela|ecran|screen|pantalla|desktop|area de trabalho|mesa|arquivos?|files?|carpeta|pastas?|folders?|diretorio|directory|itens|items|icone|icon|janela|window|ventana|app|aplicativo|programa|program|navegador|browser|terminal|comando|command|codigo|code|projeto|project|proyecto|site|website|pagina|page|servidor|server|repositorio|repository|sistema|system|computador|computer|downloads|documentos|documents|github|git|python|javascript|typescript|rust|npm|nix|pacote|package|botao|button|tecla|key|mouse|cliques|clicks)\b|(?:^|\s)(?:~?\/[^\s]+|[\w.-]+\.(?:py|js|ts|json|qml|txt|md|png|jpg|pdf))\b/;
 // Questions about screen contents still need observation, never a constant capture.
 return action.test(value)&&target.test(value)?'task':'conversation';
}
