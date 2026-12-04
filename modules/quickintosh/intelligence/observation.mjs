const normalize=text=>String(text).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
export function observationRequest(text){
 const value=normalize(text);
 if(/^(?:nao|do not|don't|como (?:eu|posso|faco)|how (?:do|can|to))\b/.test(value.trim()))return null;
 if(/\b(?:apague|delete|remove|remova|mova|move|instal|limp|organiz|crie|create|rename|renome)/.test(value))return null;
 if(/\b(?:who\s*(?:am\s*i|ami)|usuario (?:atual|logado)|qual usuario|current user|logged.in user)\b/.test(value))return {kind:'user'};
 if(/\b(?:armazenamento|espaco|disco|storage|disk|drive|almacenamiento|espacio)\b/.test(value) && /\b(?:livre|disponivel|resta|sobra|free|available|left|libre|disponible)\b/.test(value))return {kind:'storage'};
 const folder=/\b(?:desktop|area de trabalho|mesa|escritorio)\b/.test(value)?'desktop':/\bdownloads\b/.test(value)?'downloads':/\b(?:documentos|documents)\b/.test(value)?'documents':null;
 if(folder && /\b(?:quantos|quantas|conte|conta|contar|count|how many|cuantos|cuantas)\b/.test(value))return {kind:'directory',folder};
 if(/\b(?:quanto|how much|cuanta)\b.*\b(?:ram|memoria|memory)\b/.test(value))return {kind:'system'};
 if(/\b(?:o que|what|que)\b.*\b(?:voce|you|tu)\b.*\b(?:pode fazer|can do|consegue fazer|puedes hacer)\b/.test(value))return {kind:'capabilities'};
 return null;
}
export function observationSummary(value,language='en'){
 const lang=language.startsWith('pt')?'pt':language.startsWith('es')?'es':'en';
 if(value.kind==='directory'){
  const label=({pt:{desktop:'sua mesa',downloads:'sua pasta Downloads',documents:'sua pasta Documentos'},es:{desktop:'tu escritorio',downloads:'tu carpeta Descargas',documents:'tu carpeta Documentos'},en:{desktop:'your desktop',downloads:'your Downloads folder',documents:'your Documents folder'}})[lang][value.folder];
  return lang==='pt'?`Há ${value.files} arquivos, ${value.directories} pastas e ${value.other} outros itens visíveis em ${label} (${value.total} itens no total).`:lang==='es'?`Hay ${value.files} archivos, ${value.directories} carpetas y ${value.other} otros elementos visibles en ${label} (${value.total} elementos en total).`:`There are ${value.files} files, ${value.directories} folders and ${value.other} other visible items on ${label} (${value.total} items total).`;
 }
 if(value.kind==='user')return lang==='pt'?`Você está conectado como ${value.user}.`:lang==='es'?`Has iniciado sesión como ${value.user}.`:`You are signed in as ${value.user}.`;
 if(value.kind==='storage'){const free=(value.availableBytes/1073741824).toFixed(1),total=(value.totalBytes/1073741824).toFixed(1);return lang==='pt'?`O disco principal tem ${free} GiB livres de ${total} GiB.`:lang==='es'?`El disco principal tiene ${free} GiB libres de ${total} GiB.`:`The main disk has ${free} GiB available out of ${total} GiB.`}
 if(value.kind==='system'){const used=(value.usedBytes/1073741824).toFixed(1),total=(value.totalBytes/1073741824).toFixed(1);return lang==='pt'?`A memória está usando ${used} GiB de ${total} GiB.`:lang==='es'?`La memoria está usando ${used} GiB de ${total} GiB.`:`Memory usage is ${used} GiB of ${total} GiB.`}
 const caps=value.capabilities || {};const items=[lang==='pt'?'consultar arquivos e informações do computador':lang==='es'?'consultar archivos e información del equipo':'read files and computer information'];
 if(caps.screen)items.push(lang==='pt'?'ver sua tela':lang==='es'?'ver tu pantalla':'observe your screen');if(caps.control)items.push(lang==='pt'?'usar mouse e teclado':lang==='es'?'usar ratón y teclado':'use mouse and keyboard');
 return (lang==='pt'?'Posso ':lang==='es'?'Puedo ':'I can ')+items.join(', ')+(lang==='pt'?'. Também posso executar os projetos e comandos que você pedir, seguindo suas permissões.':lang==='es'?'. También puedo ejecutar los proyectos y comandos que pidas, según tus permisos.':'. I can also execute requested projects and commands using your configured permissions.');
}
