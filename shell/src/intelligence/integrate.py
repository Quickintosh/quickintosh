from pathlib import Path
import shutil,sys,json
r=Path(sys.argv[1]);here=Path(__file__).parent;python=sys.argv[2]
out=r/'intelligence';shutil.copytree(here,out,ignore=shutil.ignore_patterns('__pycache__','test_*','node_modules','siri.png'))
# Use the same PNG for the web composer and the menu bar.
out.chmod(0o755)
shutil.copyfile(r/'assets/icons/settings-png/assistant-menubar.png',out/'siri.png')
shutil.copyfile(here/'IntelligenceEdgeGlow.qml',r/'components/IntelligenceEdgeGlow.qml')
p=r/'components/qmldir';p.write_text(p.read_text()+'\nIntelligenceEdgeGlow IntelligenceEdgeGlow.qml\n')
p=r/'services/IntelligenceState.qml';p.write_text((here/'IntelligenceState.qml').read_text().replace('@PYTHON@',json.dumps(python)))
p=r/'services/qmldir';p.write_text(p.read_text()+'\nsingleton IntelligenceState IntelligenceState.qml\n')
p=r/'services/IntelligencePopupState.qml';p.write_text((here/'IntelligencePopupState.qml').read_text().replace('@PYTHON@',json.dumps(python)))
p=r/'services/qmldir';p.write_text(p.read_text()+'\nsingleton IntelligencePopupState IntelligencePopupState.qml\n')
p=r/'ui/settings/pages/AiSettingsPage.qml';s=p.read_text();s=s.replace('import QtQuick\n','import QtQuick\nimport QtQuick.Dialogs\n',1);a=" readonly property var providers:['anthropic','openai','google','ollama']";assert a in s
s=s.replace(a," readonly property var providers:['chatgpt','anthropic','openai','google','ollama']\n Component.onCompleted:IntelligenceState.refresh()\n"+(here/'Settings.qml.inc').read_text())
s=s.replace("choices:['Anthropic (Claude)','OpenAI','Google (Gemini)','Ollama']","choices:['ChatGPT','Anthropic (Claude)','OpenAI','Google (Gemini)','Ollama']")
s=s.replace("AiConfig.provider!=='ollama'","AiConfig.provider!=='ollama' && AiConfig.provider!=='chatgpt'")
s=s.replace("SettingsCard{title:'Speech Recognition'", "SettingsCard{visible:AiConfig.provider!=='chatgpt';title:'Speech Recognition'")
s=s.replace("SettingsCard{title:'Conversation History'", "SettingsCard{visible:AiConfig.provider!=='chatgpt';title:'Conversation History'")
s=s.replace("SettingsCard{title:'Custom Instructions'", "SettingsCard{visible:AiConfig.provider!=='chatgpt';title:'Custom Instructions'")
for title in ['Speech Recognition','Conversation History','Custom Instructions']:
 anchor="SettingsCard{title:I18n.tr('"+title+"')"
 assert anchor in s,title
 s=s.replace(anchor,"SettingsCard{visible:AiConfig.provider!=='chatgpt';title:I18n.tr('"+title+"')",1)
p.chmod(0o644);p.write_text(s)
p=r/'ui/topbar/statusarea/ai/AiConfig.qml';s=p.read_text();anchor='    property string _home:';assert anchor in s
s=s.replace(anchor,'''    FileView {
        path:root.keysLoaded ? root._path:""
        watchChanges:true
        onFileChanged:reload()
        onLoaded:{
            if(_saveTimer.running)return
            try{const value=JSON.parse(text());for(const key of ['provider','cloudModel','ollamaModel','ollamaHost','whisperModel','whisperLang','systemPrompt'])if(value[key]!==undefined && root[key]!==value[key])root[key]=value[key]}catch(error){}
        }
    }
'''+anchor,1)
p.chmod(0o644);p.write_text(s)
p=r/'shell.qml';s=p.read_text();a='function ai(): void { appRoot.aiOpened = !appRoot.aiOpened }';assert a in s
s=s.replace(a,"function ai(): void {if(AiConfig.provider==='chatgpt'){appRoot.aiOpened=false;Quickshell.execDetached([@PYTHON@,Quickshell.shellDir+'/intelligence/control.py','open','--mode','voice'])}else appRoot.aiOpened=!appRoot.aiOpened}".replace('@PYTHON@',json.dumps(python)))
a='onToggleAI:           appRoot.aiOpened           = !appRoot.aiOpened';assert a in s
s=s.replace(a,"onToggleAI:{if(AiConfig.provider==='chatgpt'){appRoot.aiOpened=false;Quickshell.execDetached([@PYTHON@,Quickshell.shellDir+'/intelligence/control.py','open','--mode','text'])}else appRoot.aiOpened=!appRoot.aiOpened}".replace('@PYTHON@',json.dumps(python)))
# The assistant is independent: only its explicit toggle dismisses it.
helper='''
    function openAccountAssistant(mode) {
        IntelligencePopupState.present(mode)
    }
'''.replace('@PYTHON@',json.dumps(python))
s=s.replace('    property bool aiOpened:',helper+'    property bool aiOpened:',1)
for mode in ['voice','text']:
 old="appRoot.aiOpened=false;Quickshell.execDetached(["+json.dumps(python)+",Quickshell.shellDir+'/intelligence/control.py','open','--mode','"+mode+"'])"
 assert old in s
 s=s.replace(old,"appRoot.openAccountAssistant('"+mode+"')")
s=s.replace('    EmojiPicker{}','    IntelligenceEdgeGlow{}\n    EmojiPicker{}',1)
# Screenshot capture does not dismiss an ongoing conversation.
# Settings and other panels may coexist with the assistant.
p.chmod(0o644);p.write_text(s)
strings={'pt_BR':{'Connect your ChatGPT website account for voice and typed conversations. Uses ChatGPT voice limits, with no Codex fallback. This unofficial connection may require signing in again.':'Conecte sua conta do site do ChatGPT para conversar por voz ou texto. Usa os limites de voz do ChatGPT, sem recorrer ao Codex. Esta conexão não oficial pode exigir um novo login.','Complete sign-in in the ChatGPT window':'Conclua o login na janela do ChatGPT','Voice':'Voz','The native voice connection uses your Codex allowance, not ChatGPT website voice. Voice changes apply to the next conversation.':'A voz nativa usa sua cota do Codex, não a voz do site do ChatGPT. A mudança de voz vale para a próxima conversa.','ChatGPT Account':'Conta do ChatGPT','Not signed in':'Sessão não iniciada','Sign Out':'Terminar sessão','Sign In…':'Iniciar sessão…','Enter this code in your browser':'Digite este código no navegador','Voice uses an experimental ChatGPT connection. Availability and usage limits depend on your account.':'A voz usa uma conexão experimental com o ChatGPT. A disponibilidade e os limites dependem da sua conta.','Unable to connect to ChatGPT. Please try again.':'Não foi possível conectar ao ChatGPT. Tente novamente.'},'es':{'Connect your ChatGPT website account for voice and typed conversations. Uses ChatGPT voice limits, with no Codex fallback. This unofficial connection may require signing in again.':'Conecta tu cuenta del sitio de ChatGPT para hablar o escribir. Usa los límites de voz de ChatGPT, sin recurrir a Codex. Esta conexión no oficial puede requerir iniciar sesión otra vez.','Complete sign-in in the ChatGPT window':'Completa el inicio de sesión en la ventana de ChatGPT','Voice':'Voz','The native voice connection uses your Codex allowance, not ChatGPT website voice. Voice changes apply to the next conversation.':'La voz nativa usa tu cuota de Codex, no la voz del sitio de ChatGPT. Los cambios se aplican a la próxima conversación.','ChatGPT Account':'Cuenta de ChatGPT','Not signed in':'Sesión no iniciada','Sign Out':'Cerrar sesión','Sign In…':'Iniciar sesión…','Enter this code in your browser':'Introduce este código en el navegador','Voice uses an experimental ChatGPT connection. Availability and usage limits depend on your account.':'La voz usa una conexión experimental con ChatGPT. La disponibilidad y los límites dependen de tu cuenta.','Unable to connect to ChatGPT. Please try again.':'No se pudo conectar a ChatGPT. Inténtalo de nuevo.'}}
strings['pt_BR'].update({'Clear conversation':'Limpar','Sign in to ChatGPT again in Settings.':'Entre novamente no ChatGPT nas Settings.','Your ChatGPT usage limit has been reached. Try again after your limit resets.':'Você atingiu o limite de uso do ChatGPT. Tente novamente quando seu limite for renovado.','Inteligence could not connect. Please try again.':'Inteligence não conseguiu conectar. Tente novamente.'})
strings['es'].update({'Sign in to ChatGPT again in Settings.':'Inicia sesión otra vez en ChatGPT en Settings.','Your ChatGPT usage limit has been reached. Try again after your limit resets.':'Has alcanzado el límite de ChatGPT. Inténtalo cuando se restablezca tu límite.','Inteligence could not connect. Please try again.':'Inteligence no pudo conectar. Inténtalo de nuevo.'})
for lang,extra in json.loads((here/'strings.json').read_text()).items():strings.setdefault(lang,{}).update(extra)
for lang,extra in strings.items():
 p=r/'assets/i18n'/f'{lang}.json'
 if p.exists():data=json.loads(p.read_text());data.update(extra);p.chmod(0o644);p.write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n')
