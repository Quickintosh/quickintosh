import {readFile} from 'node:fs/promises';import {join} from 'node:path';import {homedir} from 'node:os';
export async function computerContext(features,workspace,{home=homedir(),config=process.env.XDG_CONFIG_HOME || join(home,'.config')}={}){
 const paths={home,workspace,desktop:join(home,'Desktop'),downloads:join(home,'Downloads'),documents:join(home,'Documents')};
 try{const text=await readFile(join(config,'user-dirs.dirs'),'utf8');for(const [name,key] of [['desktop','DESKTOP'],['downloads','DOWNLOAD'],['documents','DOCUMENTS']]){const match=text.match(new RegExp('^XDG_'+key+'_DIR="([^"\\n]+)"','m'));if(match)paths[name]=match[1].replaceAll('${HOME}',home).replaceAll('$HOME',home)}}catch(error){if(error.code!=='ENOENT')throw error}
 return {platform:'Linux / Hyprland / Quickintosh',paths,accessMode:features.accessMode,capabilities:{shell:true,filesystem:true,screen:!!features.screen,mouseAndKeyboard:!!features.control,systemAudio:!!features.systemAudio,backgroundDesktop:!!features.backgroundDesktop},desktopTools:['screen','screen_info','click','drag','type','key','scroll','system_audio'],additionalMcp:(features.mcp || []).filter(v=>v.enabled).map(v=>({id:v.id,name:v.name}))};
}
