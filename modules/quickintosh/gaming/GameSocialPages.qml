pragma ComponentBehavior: Bound
import QtQuick
import qs.services

GameSheet {
    id:page
    required property var hub
    readonly property var social:hub.community
    onShoulder:next=>{
        const browser=social.host.browser
        if(mode!=="home" || !browser || browser.settingsOpen || browser.editing)return
        social.close()
        browser.go(next?4:3)
    }
    readonly property var snapshot:hub.snapshot
    readonly property var profile:hub.person
    readonly property var progress:hub.progress
    readonly property var friend:hub.contact
    readonly property var award:hub.selectedAward
    readonly property var game:hub.current
    readonly property string mode:hub.mode
    readonly property bool focusedPlayer:["home","friends","requests","blocked","friend","friendOptions","profiles","avatar","profile","privacy"].includes(mode)
    readonly property var selectedPlayer:mode==="friend" || mode==="friendOptions"?friend:selected?.player || null
    readonly property var identity:selectedPlayer?.profile || selected?.local || profile
    readonly property var achievements:progress.achievements || []
    readonly property int unlocked:achievements.reduce((n,a)=>n+(a.unlocked?1:0),0)
    readonly property string awardSource:!progress.watchReadable?I18n.tr("File unavailable"):
        progress.watchChanged?I18n.tr("File changed since import"):
        I18n.tr(progress.steamCounts?"Steam cache":"Imported file")
    readonly property var backups:progress.backups || []
    readonly property var save:progress.save || ({})
    trackVisibleRows:mode==="updates"
    onRowsViewed:entries=>{
        if(mode==="updates" && social.prepared && !hub.typing)
            social.manageUpdates("read",entries.map(r=>r.item).filter(item=>item?.unread))
    }
    readonly property var focusGame:mode==="activity"?selected?.game:
        selectedPlayer?.online && selectedPlayer?.profile.game ?
            social.host.browser?.games.find(item=>item.name===selectedPlayer.profile.game) : hub.accent
    function stats(seconds,count) {
        const fields=[]
        if(seconds!==null && seconds!==undefined)fields.push(I18n.tr("Time in focus")+"  "+social.time(seconds))
        if(count!==null && count!==undefined)fields.push(I18n.tr("Imported achievements")+"  "+count)
        return fields.join("    ·    ")
    }
    function row(id,label,icon="",detail="",value="") {return {id:id,label:I18n.tr(label),icon:icon,detail:detail,value:String(value)}}
    function toggle(id,label,icon,value,detail="") {return {id:id,label:I18n.tr(label),icon:icon,toggle:!!value,detail:detail}}
    function terminal(id,label,icon,detail="") {return {id:id,label:I18n.tr(label),icon:icon,terminal:true,detail:detail}}
    function locked(item,disabled=true) {
        if(!disabled)return item
        return Object.assign({},item,{disabled:true,terminal:true})
    }
    function copies(item) {return social.host.commerce.format(item.bytes)+"    ·    "+(item.count===1?I18n.tr("1 file"):I18n.tr("%1 files").arg(item.count))}
    function people(list) {
        return list.map(p=>({id:"person:"+p.id,label:hub.title(p),detail:hub.previews && p.excerpt?p.excerpt:hub.subtitle(p),player:p,
            avatar:p.profile.avatar || "game",picture:p.picture,presence:hub.presence(p),value:p.unread?String(p.unread):""}))
    }
    function confirm(key,label,icon) {return [terminal("back","Cancel","back"),terminal(key,label,icon)]}
    full:true
    cinematic:true
    breadcrumb:mode==="profile"?I18n.tr("My profile"):I18n.tr("Social")
    statusText:heading
    sceneMass:.82
    artworkTop:.215
    artworkHeight:.24
    artworkWidth:.32
    busy:social.busy || social.pendingDetail || !social.state
    heading:hub.feedback || (social.busy?I18n.tr("Loading…"):game?game.name:hub.title(profile)+"    ·    "+hub.status(snapshot.network))
    symbol:mode==="updates"?"bell":mode==="saves" || mode==="restore"?"save":mode==="awards" || mode==="achievement" || mode==="imports"?"award":
        mode==="activity" || mode==="sources"?"chart":mode==="address"?"key":mode==="connect"?"globe":mode==="clear" || mode==="removeImport"?"trash":"users"
    landscape:GameImages.landscape(focusGame)
    artwork:!focusedPlayer && (game || mode==="activity") && !["achievement","restore"].includes(mode)?
        focusGame?.logo || focusGame?.capsule || focusGame?.image || "":""
    feature:focusedPlayer?avatarHero:mode==="address"?identifier:mode==="achievement"?badgeArt:null
    shortcut:["home","friends"].includes(mode)?I18n.tr("Add friend"):mode==="game" && !hub.playing?I18n.tr("Local sources"):
        mode==="awards"?I18n.tr("Import achievements"):mode==="address"?I18n.tr("Copy code"):
        mode==="friend" && friend?.relation==="friend"?I18n.tr("Messages"):""
    title:{
        if(social.error)return social.reason(social.error)
        if(mode==="home" || mode==="friends" || mode==="requests" || mode==="blocked")
            return selectedPlayer?hub.title(selectedPlayer):I18n.tr(mode==="home"?"Friends and profiles":mode==="friends"?"Friends":mode==="blocked"?"Blocked":"Requests")
        if(mode==="friend" || mode==="friendOptions")return hub.title(friend)
        if(mode==="profile" || mode==="profiles")return hub.title(identity)
        if(mode==="achievement")return award?.name || ""
        return I18n.tr(({options:"Profile options",avatar:"Profile picture",address:"My friend code",privacy:"Privacy",connect:"Connect to friends?",
            remove:"Remove contact?",block:"Block contact?",activity:"Play activity",game:"Local data",
            sources:"Local sources",awards:"Achievements",saves:"Folder backups",restore:"Restore this folder?",imports:"Import achievements",
            removeImport:"Remove imported data?",updates:"Notifications",quick:"Quick replies",clear:"Clear notifications?"})[mode] || "QuickGaming")
    }
    description:{
        if(social.error || hub.feedback)return ""
        if(busy)return I18n.tr("Loading…")
        if(selectedPlayer)return [hub.subtitle(selectedPlayer),selectedPlayer.profile.bio,
            stats(selectedPlayer.profile.seconds,selectedPlayer.profile.earned)].filter(Boolean).join("\n")
        if(mode==="home" || mode==="profile")return [profile.bio,stats(snapshot.seconds,snapshot.earned)].filter(Boolean).join("\n") || I18n.tr("Your profile is stored on this device.")
        if(mode==="friends")return hub.contacts.length?I18n.tr("Friends online")+"   "+hub.contacts.filter(p=>p.online).length:I18n.tr("Share your code to play together.")
        if(mode==="profiles")return I18n.tr(hub.inGame?"Close games to switch profiles.":"Each player has their own friends, local activity and backup settings.")
        if(mode==="privacy")return I18n.tr("Only accepted friends can see what you share.")
        if(mode==="connect")return I18n.tr("QuickGaming uses the public Tox network. Friends may see your IP address. You’ll disconnect when you leave QuickGaming.")
        if(mode==="address")return I18n.tr("Share this code with people you trust.")
        if(mode==="avatar")return I18n.tr("Photos stay on this device.")
        if(mode==="remove")return I18n.tr("The local conversation will be deleted.")
        if(mode==="block")return I18n.tr("This person won’t be able to send you messages or requests.")
        if(mode==="activity")return stats(snapshot.seconds,snapshot.earned)
        if(mode==="game")return progress.focus?I18n.tr("Time in focus")+"    "+social.time(progress.focus.seconds)+"\n"+I18n.tr("Last in focus")+"    "+social.date(progress.focus.played):
            I18n.tr(hub.playing?"Time is measured while this window is in focus.":"Choose which local files QuickGaming can use for this game.")
        if(mode==="sources")return I18n.tr("Choose a folder to back up or an achievements file to read.")
        if(mode==="achievement")return award?.description || ""
        if(mode==="awards"){
            const when=progress.steamCounts?.stamp || progress.updated
            return [awardSource,when?social.date(when):""].filter(Boolean).join("\n")
        }
        if(mode==="imports")return I18n.tr(game?.uid?.match(/^steam:[1-9][0-9]{0,9}$/)?
            "Choose achievement_progress.json from the Steam account or a JSON or XML export.":
            "Choose a JSON or XML export for this game. Changes are checked while the game is open.")
        if(mode==="removeImport")return I18n.tr("This removes the imported achievements and pins from this profile. The original file stays on disk.")
        if(mode==="saves")return I18n.tr(hub.playing?"Close the game to copy or restore files.":"Only files in the selected folder will be copied.")
        if(mode==="restore")return I18n.tr("This will replace the entire folder. A recovery copy is made first.")+"\n"+(save.path || "")
        if(mode==="updates" && !snapshot.updates?.length)return I18n.tr("No new notifications")
        if(mode==="quick")return I18n.tr("Review the reply before sending.")
        return ""
    }
    rows:{
        if(!social.state || social.pendingDetail)return []
        const network=row(hub.disconnected?"connect":"disconnect",hub.disconnected?"Connect":"Disconnect","globe","",hub.status(snapshot.network))
        if(mode==="me")return [
            row("profile","Edit profile","edit"),
            row("privacy","Privacy","shield"),
            row("options","Profile options","more-horizontal")]
        if(mode==="conversations")return people(hub.contacts)
        if(mode==="options")return [
            row("address","My friend code","key"),
            row("profiles","Switch profile","users"),
            ...(snapshot.games.length?[row("activity","Play activity","clock")]:[]),
            row("updates","Notifications","bell","",social.newUpdates || ""),network]
        if(mode==="home")return [
            ...people(hub.contacts),
            {id:"me",label:hub.title(profile),detail:I18n.tr("My profile"),avatar:profile.avatar,picture:profile.picture,presence:hub.disconnected?"off":profile.status},
            row("friends","Friends","users","",hub.contacts.length),
            ...(hub.contacts.length?[row("conversations","Messages","message-circle","",social.unread || "")]:[]),
            row("requests","Requests","mail","",hub.requests.length),
            ...(snapshot.games.length?[row("activity","Play activity","chart","",social.time(snapshot.seconds))]:[]),
            row("updates","Notifications","bell","",social.newUpdates || ""),
            network,row("profiles","Profiles","user","",snapshot.profiles.length)]
        if(mode==="friends")return people(hub.contacts).concat([
            row("add","Add friend","user-plus"),row("address","My friend code","key"),row("requests","Requests","mail","",hub.requests.length),network])
        if(mode==="requests")return people(hub.requests).concat([row("add","Add friend","user-plus"),row("address","My friend code","key")])
        if(mode==="blocked")return people(hub.blocked).concat([terminal("back","Back","back")])
        if(mode==="connect")return confirm("join","Connect","globe")
        if(mode==="profiles" && social.signingIn && social.firstPlayer)
            return [row("name","Create local profile","plus")]
        if(mode==="profiles")return snapshot.profiles.map(p=>locked({id:"profile:"+p.id,label:hub.title(p),avatar:p.avatar,picture:p.picture,terminal:true,
            local:p,value:p.id===profile.id?I18n.tr("Current profile"):""},hub.inGame || (!social.signingIn && profile.id===p.id)))
            .concat(hub.inGame?[]:[row("create","New profile","plus")])
        if(mode==="background")return [
            row("customBackground","Choose file","image"),
            ...(profile.background?[row("resetBackground","Use automatic background","refresh-cw")]:[])]
        if(mode==="removeProfile")return confirm("confirmRemoval","Remove from this device","trash")
        if(mode==="profile")return [
            row("name","Display name","edit","",profile.name || "—"),
            row("bio","About me","text",profile.bio),
            row("avatar","Profile picture","camera"),
            row("background","Profile background","image"),
            {id:"status",label:I18n.tr("Status"),value:hub.status(profile.status),icon:"user",stepper:true},
            row("address","My friend code","key"),row("privacy","Privacy","shield"),
            row("profiles","Switch profile","users"),
            locked(row("removeProfile","Remove from this device","trash",profile.hasBackups?I18n.tr("This profile has local backups."):hub.inGame?I18n.tr("Close games to switch profiles."):""),hub.inGame || profile.hasBackups)]
        if(mode==="avatar") {
            const actions=[row("portrait","Choose photo","image")]
            if(profile.picture)actions.push(row("removePortrait","Remove photo","minus"))
            if(social.signingIn)actions.unshift(row("back",profile.picture?"Use this photo":"Use default picture","check-circle"))
            return actions
        }
        if(mode==="privacy")return [
            toggle("show_game","Share current game","game",profile.show_game),
            toggle("show_time","Share time in focus and recent games","clock",profile.show_time),
            toggle("show_awards","Share imported achievements","award",profile.show_awards),
            toggle("alerts","In-game alerts","bell",profile.alerts),
            row("blocked","Blocked","shield","",hub.blocked.length)]
        if(mode==="address")return [locked(terminal("copy","Copy code","copy",page.narrow?profile.address:""),!profile.address),terminal("back","Back","back")]
        if(mode==="friend" && friend?.relation==="friend")return [
            row("talk","Message","message-circle"),
            ...(friend.profile.badges?.length?[row("badgesFriend","Achievements","award")]:[]),
            row("friendOptions","Contact options","more-horizontal")]
        if(mode==="friend" || mode==="friendOptions") {
            if(!friend)return [terminal("back","Back","back")]
            if(friend.relation==="blocked")return [terminal("back","Back","back"),row("remove","Unblock","user-check")]
            const items=[]
            if(friend.relation==="request")items.push(hub.disconnected?network:terminal("accept","Accept request","user-check"))
            if(friend.relation==="friend"){
                if(mode==="friend")items.push(row("talk","Messages","message-circle","",friend.unread || ""))
                if(friend.profile.recent?.length)items.push(row("recentFriend","Recent games","game",friend.profile.recent.join("   ·   ")))
                if(friend.profile.badges?.length)items.push(row("badgesFriend","Achievements","award",friend.profile.badges.join("   ·   ")))
                items.push(row("portrait","Contact photo","image",I18n.tr("Only on this device.")))
                items.push(row("customBackground","Profile background","image",I18n.tr("Only on this device.")))
                if(friend.background)items.push(row("clearContactBanner","Remove banner","minus"))
                if(friend.picture)items.push(row("removePortrait","Remove photo","minus"))
                items.push(toggle("mute","Mute notifications","bell-off",friend.muted))
            }
            items.push(row("remove",friend.relation==="request"?"Decline":friend.relation==="pending"?"Cancel request":"Remove friend","user-minus"),
                       row("block","Block","slash"))
            return items
        }
        if(mode==="badgesFriend" || mode==="recentFriend")return (friend?.profile[mode==="badgesFriend"?"badges":"recent"] || []).map((t,i)=>({
            value:mode==="recentFriend" && friend?.profile.recentSeconds?.[i]!=null?social.time(friend.profile.recentSeconds[i]):"",
            id:"back",label:t,icon:mode==="badgesFriend"?"award":"game",terminal:true}))
        if(mode==="remove")return confirm("confirmRemove",friend?.relation==="blocked"?"Unblock":"Remove","user-minus")
        if(mode==="block")return confirm("confirmBlock","Block","slash")
        if(mode==="quick")return ["Let’s play?","I’m in a game.","One moment!","Good game!","Thanks!","See you later!"].map((label,i)=>({
            id:"reply:"+i,label:profile.replies?.[String(i)] || I18n.tr(label),icon:"message-circle",terminal:true}))
        if(mode==="activity")return snapshot.games.length ? snapshot.games.map(t=>({id:"played:"+t.game,item:t,label:t.title,
            game:hub.game(t),value:social.time(t.seconds),detail:social.date(t.played)})):[terminal("back","Back","back",I18n.tr("Your activity will appear after you play."))]
        if(mode==="game"){
            if(game?.streamKey || game?.uid?.startsWith("cloud:") || social.host.running.games.some(g=>g.uid===game?.uid && g.streamKey))
                return [terminal("back","Back","back",I18n.tr("Cloud saves and achievements are managed by the game or provider."))]
            const result=[]
            if(achievements.length || progress.steamCounts)result.push(row("awards","Achievements","award",
                awardSource,(progress.steamCounts?.unlocked ?? unlocked)+" / "+(progress.steamCounts?.total ?? achievements.length)))
            if(save.path)result.push(row("saves","Folder backups","save",save.readable?save.path:I18n.tr("Folder unavailable"),backups.length || ""))
            if(!hub.playing)result.push(row("sources","Local sources","settings"))
            else if(!progress.watch)result.push(row("imports","Import achievements","document"))
            result.push(terminal("back","Back","back"))
            return result
        }
        if(mode==="sources")return [row("folder",save.path?"Change backup folder":"Choose backup folder","folder",save.path || ""),
            row("imports",progress.watch?"Achievements file":"Import achievements","document",progress.watch || "")]
        if(mode==="awards"){
            const result=achievements.map(a=>({id:"award:"+a.provider+":"+a.code,label:a.name,item:a,icon:a.pinned?"star":a.unlocked?"award":"locked",
                detail:a.description,tint:a.unlocked?"#ffda96":"#b8c2d3",value:a.unlocked?I18n.tr("Unlocked"):I18n.tr("Locked")}))
            if(progress.steamCounts)result.push(locked({id:"total",icon:"award",label:I18n.tr("%1 of %2 unlocked").arg(progress.steamCounts.unlocked).arg(progress.steamCounts.total),
                progress:progress.steamCounts.unlocked/progress.steamCounts.total}))
            if(progress.watch && progress.watchChanged)result.unshift(row("refreshAwards","Refresh imported data","clock"))
            result.push(row("imports","Achievements file","document",progress.watch))
            return result
        }
        if(mode==="achievement")return [
            toggle("pin","Pin achievement","star",award?.pinned),
            terminal("back",award?.unlocked?"Unlocked":"Locked",award?.unlocked?"award":"locked",
                [award?.stamp?social.date(award.stamp):"",award?.provider==="Steam"?"Steam":I18n.tr("Local file")].filter(Boolean).join("   ·   "))]
        if(mode==="imports"){
            const result=[row("watch","Choose file","folder",progress.watch)]
            if(progress.watch){
                result.push(terminal("refreshAwards","Refresh imported data","clock",awardSource))
                result.push(row("unwatch","Remove imported data","minus"))
            }
            return result
        }
        if(mode==="removeImport")return confirm("removeImported","Remove imported data","trash")
        if(mode==="saves"){
            const items=[]
            if(save.readable && !hub.playing)items.push(terminal("backup","Back up now","save",save.path))
            if(save.readable)items.push(toggle("auto","Copy when the game closes","clock",save.auto))
            if(!hub.playing)items.push(row("folder","Change backup folder","folder",save.readable?"":I18n.tr("Folder unavailable")))
            for(const b of backups)items.push(locked({id:"copy:"+b.id,label:social.date(b.date),detail:copies(b),icon:"drive",
                value:I18n.tr(b.reason==="automatic"?"Automatic":b.reason==="restore"?"Before restore":"Manual"),item:b},hub.playing || !save.writable))
            if(!hub.playing)items.push(terminal("unlink","Unlink folder","minus",I18n.tr("Existing copies will be kept.")))
            items.push(terminal("back","Back","back"))
            return items
        }
        if(mode==="restore")return [terminal("back","Cancel","back"),terminal("restoreNow","Restore","save",hub.selectedCopy?copies(hub.selectedCopy):"")]
        if(mode==="updates")return snapshot.updates.map(item=>({id:"read:"+item.token,label:social.label(item.kind),item:item,detail:social.detailText(item),
            value:social.date(item.date),icon:social.icon(item.kind),terminal:!social.action(item)}))
            .concat([snapshot.updates.length?row("clear","Clear notifications","trash"):terminal("back","Back","back")])
        if(mode==="clear")return confirm("clearUpdates","Clear notifications","trash")
        return []
    }
    Component {
        id:avatarHero
        Item {
            GameAvatar {
                anchors.verticalCenter:parent.verticalCenter
                width:Math.round(Math.min(parent.height*.8,parent.width*.50))
                picture:page.selectedPlayer?.picture || (!page.selectedPlayer?page.identity.picture || "":"")
                presence:page.selectedPlayer?page.hub.presence(page.selectedPlayer):page.hub.disconnected?"off":page.profile.status || ""
            }
        }
    }
    Component {
        id:identifier
        Text {
            text:(page.profile.address || "").match(/.{1,19}/g)?.join("\n") || "…"
            font.family:"monospace";font.pixelSize:Math.round(Math.min(width/12.5,height/6.2,31*page.unit))
            lineHeight:1.27;verticalAlignment:Text.AlignVCenter;color:"#f2f6ff"
            textFormat:Text.PlainText
        }
    }
    Component {
        id:badgeArt
        Item {
            GameSymbol {
                anchors.verticalCenter:parent.verticalCenter
                iconName:page.award?.unlocked?"award":"locked"
                size:Math.round(Math.min(parent.height*.78,parent.width*.53))
                foreground:page.award?.unlocked?"#ffda96":"#d9e2f0"
            }
        }
    }
}
