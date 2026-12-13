export type Locale = 'pt' | 'en' | 'es';
export const locales: Locale[] = ['pt','en','es'];
export const languageNames = {pt:'Português',en:'English',es:'Español'};
export const repo = 'https://github.com/Quickintosh/quickintosh';
export const copy = {
 pt: {
  title:'Quickintosh — O MELHOR desktop Linux inspirado no macOS.',tagline:'O MELHOR desktop Linux inspirado no macOS.',
  intro:'Um desktop Linux com Hyprland, Dynamic Island e Liquid Glass. Controle a música, organize arquivos e personalize o que fica à vista.',
  explore:'Conheça em movimento', features:'Explore', download:'Instalação', source:'Código aberto',
  heroNote:'Quickintosh real. Seus wallpapers. Um desktop inteiro em movimento.',
  island:'Tudo perto.\nSó quando precisa.',islandIntro:'A Dynamic Island abre espaço para o que você está fazendo — e sai do caminho quando você termina.',
  chapters:[['Sua música ganha um lugar.','Capa, controles e progresso, em um player que cresce a partir da ilha.'],['Monte o seu ponto de partida.','Combine música, calendário, clima e foco. Personalize os widgets sem sair do desktop.'],['Arquivos, sempre à mão.','Deixe o que está usando na bandeja. Abra, organize e leve para a próxima tarefa.']],
  states:'Aconteceu.\nA ilha acompanha.',statesIntro:'Do início de um download à próxima mensagem. Escolha uma atividade e veja como ela aparece.',
  files:'Solte. Transforme.\nContinue.',filesIntro:'Um lugar para reunir arquivos, escolher uma ação e seguir com o trabalho.',
  glass:'Deixe o fundo\nentrar na conversa.',glassIntro:'O Liquid Glass faz parte da interface: luz, transparência e movimento respondem ao seu wallpaper.',
  lock:'Uma pausa\ncom presença.',lockIntro:'O mesmo cuidado continua na tela de bloqueio, com relógio, música e controles ao alcance.',
  desktop:'Um desktop.\nVários caminhos.',desktopIntro:'Encontre um aplicativo, procure algo, organize os widgets e acompanhe as notificações.',
  personal:'Mude o cenário.\nContinue em casa.',personalIntro:'Temas, wallpapers e preferências que fazem o Quickintosh parecer seu.',
  library:'Encontre seu próximo detalhe favorito.',search:'Buscar uma função',all:'Tudo',empty:'Nenhuma função encontrada. Tente outro termo.',
  groups:['Ilha e widgets','Arquivos','Desktop','Personalização'],
  close:'Fechar', next:'Próximo',previous:'Anterior',
  installTitle:'Dê outro ritmo\nao seu Linux.',installText:'Conheça os métodos de instalação atuais e acompanhe o projeto. O instalador universal está em desenvolvimento.',
  releases:'Ver releases',docs:'Guia de instalação',credit:'Capturas reais em sessão isolada. Eventos, notas e arquivos de demonstração. Snowfall, de Scott Buckley, no player.',
  independent:'Projeto Linux independente. Sem afiliação com a Apple.',motion:'Reduzir movimento',motionOn:'Movimento reduzido',
  workspace:'Seu dia em detalhes.',workspaceIntro:'Veja quanto tempo passou em cada app. Alterne entre dia, semana e mês ou explore como configurar a barra de menus e conectar um drive.',
  labels:['Música','Personalizar widgets','Catálogo','Clima','Foco','Notas','Áudio por app','Clipboard','Arquivos','Arrastar e agir','Transform','Notificações','Vidro claro','Fundo escuro','Tema claro','Tema escuro','Quick Look','Player flutuante','Aparência','Bloqueio','Wallpapers','Dock','Dynamic Island','Central de Controle','Spotlight','Aplicativos','Widgets da mesa','Central de Notificações','Uso de apps', 'Tour pelos ajustes', 'Barra de menus', 'Drives em nuvem'],
  activityLabels:['Bateria','Timer','Não perturbe','Volume','Baixando','Download pronto','Bluetooth','VPN','Mensagem','Música']
 },
 en: {
  title:'Quickintosh — The BEST Linux desktop inspired by macOS.',tagline:'The BEST Linux desktop inspired by macOS.',
  intro:'A Linux desktop built on Hyprland with Dynamic Island and Liquid Glass. Control music, organize files and choose what stays in view.',
  explore:'See it in motion',features:'Explore',download:'Installation',source:'Open source',heroNote:'Real Quickintosh. Your wallpapers. A whole desktop in motion.',
  island:'Close at hand.\nOut of the way.',islandIntro:'Dynamic Island makes room for what you’re doing — and steps aside when you’re done.',
  chapters:[['Give your music a place.','Artwork, controls and progress in a player that grows from the island.'],['Make a place to begin.','Bring music, calendar, weather and focus together. Choose your widgets right on the desktop.'],['Keep your files in reach.','Leave what you’re using in the tray. Open, organize and take it to the next task.']],
  states:'It happens.\nThe island follows.',statesIntro:'From a download starting to the next message. Pick an activity to see how it appears.',
  files:'Drop. Transform.\nCarry on.',filesIntro:'A place to gather files, choose an action and get back to what you’re doing.',
  glass:'Let the background\njoin the conversation.',glassIntro:'Liquid Glass is part of the interface: light, transparency and motion respond to your wallpaper.',
  lock:'A pause\nwith presence.',lockIntro:'The same care continues on the lock screen, with clock, music and controls within reach.',
  desktop:'One desktop.\nMany ways through.',desktopIntro:'Find an app, search for something, arrange your widgets and catch up on notifications.',
  personal:'Change the scene.\nFeel at home.',personalIntro:'Themes, wallpapers and preferences that make Quickintosh feel like yours.',
  library:'Find your next favorite detail.',search:'Find a feature',all:'Everything',empty:'No features found. Try a different word.',groups:['Island & widgets','Files','Desktop','Personalization'],
  close:'Close',next:'Next',previous:'Previous',installTitle:'Find a new rhythm\nfor your Linux.',installText:'Explore current installation methods and follow the project. The universal installer is in development.',releases:'View releases',docs:'Installation guide',credit:'Real captures in an isolated session. Demonstration events, notes and files. Snowfall by Scott Buckley in the player.',independent:'Independent Linux project. Not affiliated with Apple.',motion:'Reduce motion',motionOn:'Reduced motion',
  workspace:'Your day in detail.',workspaceIntro:'See where your time goes by day, week or month. Explore the settings for your menu bar or choose a cloud drive to connect.',
  labels:['Now Playing','Customize widgets','Widget library','Weather','Focus','Notes','Per-app audio','Clipboard','File Tray','Drag & act','Transform','Notifications','Light glass','Dark backdrop','Light theme','Dark theme','Quick Look','Floating player','Appearance','Lock Screen','Wallpapers','Dock','Dynamic Island','Control Center','Spotlight','Applications','Desktop widgets','Notification Center','App usage', 'Settings tour', 'Menu Bar', 'Cloud drives'],
  activityLabels:['Battery','Timer','Do Not Disturb','Volume','Downloading','Download ready','Bluetooth','VPN','Message','Music']
 },
 es: {
  title:'Quickintosh — El MEJOR escritorio Linux inspirado en macOS.',tagline:'El MEJOR escritorio Linux inspirado en macOS.',intro:'Un escritorio Linux con Hyprland, Dynamic Island y Liquid Glass. Controla la música, organiza archivos y elige qué tener a la vista.',explore:'Descúbrelo en movimiento',features:'Explorar',download:'Instalación',source:'Código abierto',heroNote:'Quickintosh real. Tus fondos. Un escritorio entero en movimiento.',
  island:'Siempre a mano.\nSin estorbar.',islandIntro:'Dynamic Island hace sitio para lo que estás haciendo y se aparta cuando terminas.',
  chapters:[['Dale un lugar a tu música.','Portada, controles y progreso en un reproductor que crece desde la isla.'],['Elige tu punto de partida.','Combina música, calendario, clima y concentración. Elige tus widgets desde el escritorio.'],['Tus archivos, a mano.','Deja lo que usas en la bandeja. Abre, organiza y llévalo a la siguiente tarea.']],
  states:'Sucede.\nLa isla te acompaña.',statesIntro:'Desde una descarga hasta el siguiente mensaje. Elige una actividad para ver cómo aparece.',files:'Suelta. Transforma.\nContinúa.',filesIntro:'Un lugar para reunir archivos, elegir una acción y volver a lo que estabas haciendo.',glass:'El fondo también\ntiene algo que decir.',glassIntro:'Liquid Glass forma parte de la interfaz: luz, transparencia y movimiento responden a tu fondo.',lock:'Una pausa\ncon presencia.',lockIntro:'El mismo cuidado continúa en la pantalla de bloqueo, con reloj, música y controles a mano.',desktop:'Un escritorio.\nMuchos caminos.',desktopIntro:'Encuentra una app, busca algo, organiza los widgets y consulta las notificaciones.',personal:'Cambia el escenario.\nSiéntete en casa.',personalIntro:'Temas, fondos y preferencias que hacen que Quickintosh se sienta tuyo.',library:'Encuentra tu próximo detalle favorito.',search:'Buscar una función',all:'Todo',empty:'No se encontraron funciones. Prueba otra palabra.',groups:['Isla y widgets','Archivos','Escritorio','Personalización'],close:'Cerrar',next:'Siguiente',previous:'Anterior',installTitle:'Dale otro ritmo\na tu Linux.',installText:'Consulta los métodos de instalación actuales y sigue el proyecto. El instalador universal está en desarrollo.',releases:'Ver versiones',docs:'Guía de instalación',credit:'Capturas reales en una sesión aislada. Eventos, notas y archivos de demostración. Snowfall, de Scott Buckley, en el reproductor.',independent:'Proyecto Linux independiente. Sin afiliación con Apple.',motion:'Reducir movimiento',motionOn:'Movimiento reducido',
  workspace:'Tu día en detalle.',workspaceIntro:'Consulta el uso de cada app por día, semana o mes. Explora los ajustes de la barra de menús o elige un disco en la nube.',
  labels:['Música','Personalizar widgets','Catálogo','Clima','Concentración','Notas','Audio por app','Portapapeles','Archivos','Arrastrar y actuar','Transform','Notificaciones','Cristal claro','Fondo oscuro','Tema claro','Tema oscuro','Quick Look','Reproductor flotante','Apariencia','Bloqueo','Fondos','Dock','Dynamic Island','Centro de Control','Spotlight','Aplicaciones','Widgets del escritorio','Centro de Notificaciones','Uso de apps', 'Recorrido por Ajustes', 'Barra de menús', 'Discos en la nube'],
  activityLabels:['Batería','Temporizador','No molestar','Volumen','Descargando','Descarga lista','Bluetooth','VPN','Mensaje','Música']
 }
} as const;
export type PageCopy = typeof copy[Locale];
export const featureKeys = ['music-expanded','widget-editor','widget-catalog','weather','focus','notes','audio','clipboard','file-tray','drop-actions','transform','notifications','control-glass','control-dark','desktop-light','desktop-dark','quick-look','floating-player','settings','lock-screen','settings-wallpaper','settings-dock','settings-island','settings-controls','spotlight','applications','desktop-widgets','notification-center','usage','preferences','menu-bar','drives'] as const;
export const activityKeys=['state-power','state-timer','state-focus','state-volume','state-download','state-download-done','state-bt','state-vpn','state-notif','state-music'];
export const photoKeys = new Set(['floating-player','settings','lock-screen','settings-wallpaper','settings-dock','settings-island','settings-controls','spotlight','applications','desktop-widgets','notification-center','menu-bar','drives']);
export function featureLabel(key:string,t:PageCopy):string { const i=featureKeys.indexOf(key as typeof featureKeys[number]);return t.labels[i]||key; }
export function category(key:string):number {return ['file-tray','drop-actions','transform','quick-look'].includes(key)?1:['usage','preferences','menu-bar','drives','settings','settings-wallpaper','settings-dock','settings-island','settings-controls','desktop-light','desktop-dark'].includes(key)?3:['control-glass','control-dark','lock-screen','spotlight','applications','desktop-widgets','notification-center'].includes(key)?2:0;}
