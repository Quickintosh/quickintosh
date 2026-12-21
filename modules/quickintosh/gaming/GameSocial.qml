pragma ComponentBehavior: Bound
import QtQuick
import Quickshell.Io
import qs.services

FocusScope {
    id:hub
    required property var community
    readonly property string mode:community.page
    readonly property var snapshot:community.state || ({})
    readonly property var person:community.person
    readonly property var progress:community.progress
    readonly property var current:community.selectedGame
    readonly property var contact:community.people.find(p=>p.id===contactId) || null
    readonly property var accent:current || community.host.entry || community.host.browser?.release || null
    readonly property var contacts:community.people.filter(p=>p.relation==="friend")
    readonly property var requests:community.people.filter(p=>p.relation==="request" || p.relation==="pending")
    readonly property var blocked:community.people.filter(p=>p.relation==="blocked")
    readonly property bool disconnected:snapshot.network==="off"
    readonly property bool typing:form.active || !!picker.item?.typing
    readonly property bool inGame:!!community.games.length
    readonly property bool playing:!!current && community.host.running.games.some(g=>g.uid===current.uid)
    readonly property alias sheet:pages
    readonly property var entry:form.item
    readonly property var conversation:chat.item
    readonly property var personal:identity.item
    readonly property var directory:board.item
    readonly property bool previews:visible && mode==="conversations" && community.preview && !!person.id
    property string previewOwner:""
    function refreshPreviews() {
        const target=previews ? person.id : ""
        if(previewOwner===target)return
        if(community.prepared)community.post("previews",{owner:target || previewOwner,enabled:!!target})
        previewOwner=target
    }
    onPreviewsChanged:Qt.callLater(refreshPreviews)
    onPersonChanged:if(previews)Qt.callLater(refreshPreviews)
    Component.onDestruction:if(previewOwner && community.prepared)community.post("previews",{owner:previewOwner,enabled:false})
    readonly property bool personalVisible:["profile","profiles","privacy","avatar","background","removeProfile"].includes(mode) && !!person.id
    property int replySlot:0
    property string removalId:""
    function editReply() {
        if(mode!=="quick" || !pages.selected)return
        replySlot=pages.index
        editing="reply"
    }
    readonly property bool visiting:mode==="friend" && contact?.relation==="friend"
    readonly property bool boardVisible:(visiting || ["home","friends","conversations","me"].includes(mode)) && community.state!==null
    readonly property var localRecent:community.games[0] || (snapshot.games?.length?game(snapshot.games[0]):null) || accent
    function sharedGame(name) {
        if(!name)return null
        const games=community.host.browser?.games || community.games
        return games.find(g=>!g.hidden && !g.media && g.name===name) || null
    }
    function viewContact() {
        if(!contact)return
        if(mode==="chat"){
            if(stack[stack.length-1]?.name==="friend"){back();return}
            community.post("chat",{id:""})
        }
        open("friend")
    }
    property int recentIndex:0
    property bool inRecent:false
    property string contactId:community.destination?.target || ""
    property var clearSnapshot:[]
    property string previousRow:""
    property string previousProgressRow:""
    property string editing:""
    readonly property var fileBrowser:picker.item?.browser || null
    property string importing:""
    property string afterward:""
    property string waitingForName:""
    property string loginTarget:""
    property string newPlayerFrom:""
    property string feedback:""
    property string draft:""
    property var selectedAward:null
    property var selectedCopy:null
    property var stack:[]
    focus:true
    // Watch metadata only while this linked source is on screen. Reading,
    // validation and importing stay in the bounded local data worker.
    FileView {
        id:source
        path:hub.visible && ["game","sources","awards","imports","achievement"].includes(hub.mode)
            ? hub.progress.watch || "" : ""
        preload:false
        printErrors:false
        watchChanges:!!path
        onFileChanged:inspect.restart()
    }
    Timer {
        id:inspect
        interval:300
        onTriggered:{
            if(!source.path || !hub.visible || !hub.current)return
            if(hub.community.busy){restart();return}
            hub.feedback=""
            hub.community.detail("game")
        }
    }
    function title(person) {return person?.name || I18n.tr("Player")}
    function game(row) {
        return community.host.browser?.games.find(item=>item.uid===row.game) ||
            community.host.running.games.find(item=>item.uid===row.game) ||
            {uid:row.game,name:row.title,steamId:row.app}
    }
    function status(value) {
        return I18n.tr(({busy:"Do Not Disturb",available:"Available",away:"Away",online:"Online",connecting:"Connecting"})[value] || "Offline")
    }
    function presence(friend) {return friend?.online ? friend.profile.status || "available":"off"}
    function subtitle(friend) {
        if(friend?.relation==="request")return I18n.tr("Friend request")
        if(friend?.relation==="pending")return I18n.tr("Request sent")
        if(friend?.relation==="blocked")return I18n.tr("Blocked")
        return friend?.online && friend.profile.game?friend.profile.game:status(presence(friend))
    }
    function restore() {
        if(!visible || editing || importing)return
        if(boardVisible)directory?.forceActiveFocus()
        else if(personalVisible)personal?.forceActiveFocus()
        else if(mode==="chat" || mode==="quick")chat.item?.forceActiveFocus()
        else pages.forceActiveFocus()
    }
    Component.onCompleted:Qt.callLater(restore)
    function go(name,index=0) {
        community.error=""
        feedback=""
        community.page=name
        pages.index=pages.selectable(index)
        Qt.callLater(restore)
        Qt.callLater(pages.reveal)
    }
    function open(name) {
        if(mode===name)return
        stack=stack.concat([{name:mode,index:pages.index,selection:pages.selected?.id,inRecent:inRecent,recent:recentIndex}])
        inRecent=false
        recentIndex=0
        go(name)
    }
    function back() {
        if(editing || importing){editing=importing=afterward="";Qt.callLater(restore);return}
        if(community.error){community.error="";return}
        if(mode==="chat") {community.post("chat",{id:""});draft=""}
        if(community.modifying)return
        if(mode==="game"){community.selectedGame=null;community.progress=({})}
        if(community.signingIn && mode==="profiles"){
            community.close()
            community.host.leaveGame("")
            return
        }
        if(!stack.length){community.close();return}
        const from=mode, previous=stack[stack.length-1]
        stack=stack.slice(0,-1)
        go(previous.name,previous.index)
        restoreRow(previous.selection)
        recentIndex=previous.recent || 0
        inRecent=!!previous.inRecent
        if(from==="friend" && previous.name==="chat" && contact?.relation==="friend")
            community.post("chat",{id:contactId})
    }
    function restoreRow(id) {
        if(!id || pages.selected?.id===id)return
        const index=pages.rows.findIndex(r=>r.id===id)
        if(index>=0 && !pages.rows[index].disabled)pages.index=index
    }
    function navigate(button) {
        if(form.active){form.item?.navigate(button);return}
        if(picker.active){picker.item?.navigate(button);return}
        if(personalVisible && personal?.headerInput(button))return
        if(boardVisible && directory?.headerInput(button))return
        if(button===1){back();return}
        if(button===5 && !community.modifying && community.host.gameVisible){community.close();community.host.resume();return}
        if(mode==="chat" || mode==="quick")chat.item?.navigate(button)
        else if(personalVisible)personal?.navigate(button)
        else if(boardVisible)directory?.navigate(button)
        else pages.navigate(button)
    }
    function submit(key,value) {
        editing=importing=""
        Qt.callLater(restore)
        const jump=afterward
        afterward=""
        if(key==="address"){community.post("add",{value:value});return}
        if(key==="message"){draft=value;community.post("message",{id:contactId,value:value});return}
        if(key==="reply"){community.post("reply",{owner:person.id,slot:replySlot,value:value});return}
        if(key==="background"){
            const target=mode==="friendOptions" || mode==="friend"?contactId:""
            community.post("background",{owner:person.id,id:target,value:value})
            return
        }
        if(key==="portrait"){community.post(key,{owner:person.id,id:mode==="friendOptions" || mode==="friend"?contactId:"",value:value});return}
        if(key==="watch" || key==="folder"){community.detail(key,{path:value});return}
        if(community.signingIn && (key==="create" || key==="name"))newPlayerFrom=key==="create"?person.id:"rename"
        if(key==="create"){community.post("create",{name:value});return}
        community.post("update",{key:key,value:value})
        if(jump){afterward=jump;waitingForName=value}
    }
    function shortcut() {
        if(pages.busy)return
        if(mode==="chat")open("quick")
        else if(mode==="home" || mode==="friends")press("add")
        else if(mode==="game" && !playing)open("sources")
        else if(mode==="awards")open("imports")
        else if(mode==="address")press("copy")
        else if(mode==="friend" && contact?.relation==="friend")press("talk")
    }
    function press(key,delta=0) {
        if(!key || community.busy || loginTarget || newPlayerFrom)return
        community.error=""
        feedback=""
        if(key==="back"){back();return}
        if(["add","address","connect"].includes(key) && !person.name){afterward=key;editing="name";return}
        if(["name","bio","create","message"].includes(key))editing=key
        else if(["alerts","show_game","show_time","show_awards"].includes(key))community.post("update",{key:key,value:!person[key]})
        else if(key==="status") {
            const choices=["available","busy","away"]
            community.post("update",{key:key,value:choices[(choices.indexOf(person.status)+(delta || 1)+3)%3]})
        } else if(key.startsWith("profile:")){
            const target=key.slice(8)
            if(community.signingIn) {
                if(target===person.id) {
                    if(person.name)community.close()
                    else editing="name"
                    return
                }
                loginTarget=target
            }
            community.post("switch",{id:target})
        }
        else if(key==="portrait")importing=key
        else if(key==="clearContactBanner")community.post("background",{owner:person.id,id:contactId,value:""})
        else if(key==="customBackground")importing="background"
        else if(key==="resetBackground")community.post("background",{owner:person.id,value:""})
        else if(key==="removeProfile"){
            if(inGame || person.hasBackups)return
            removalId=person.id
            open(key)
        }
        else if(key==="confirmRemoval"){
            if(mode!=="removeProfile" || removalId!==person.id || inGame || person.hasBackups)return
            community.post("removeProfile",{owner:removalId,confirmed:true})
            removalId=""
            stack=[]
            go("home")
        }
        else if(key==="removePortrait")community.post("portrait",{owner:person.id,id:mode==="friendOptions" || mode==="friend"?contactId:"",value:""})
        else if(key==="address"){open("address");community.post("address")}
        else if(key==="copy"){if(person.address){code.text=person.address;code.selectAll();code.copy();code.deselect();feedback=I18n.tr("Copied")}}
        else if(key==="add"){if(disconnected)open("connect");else editing="address"}
        else if(key==="join"){community.post("connect");back()}
        else if(key==="disconnect")community.post("disconnect")
        else if(key.startsWith("person:")){
            contactId=key.slice(7)
            if(mode==="conversations")press("talk")
            else viewContact()
        }
        else if(key==="talk"){
            if(contact?.relation!=="friend")return
            if(mode==="friend" && stack[stack.length-1]?.name==="chat"){back();return}
            community.post("chat",{id:contactId})
            open("chat")
        } else if(key.startsWith("reply:")) {
            draft=pages.selected.label
            back()
            editing="message"
        } else if(key==="accept" || key==="mute")community.post(key,{id:contactId})
        else if(key==="confirmRemove" || key==="confirmBlock"){
            community.post(key==="confirmBlock"?"block":"remove",{id:contactId})
            community.post("chat",{id:""})
            draft=""
            stack=stack.filter(p=>!["chat","friend","friendOptions"].includes(p.name))
            back()
        } else if(key==="clearUpdates"){community.manageUpdates("clear",clearSnapshot);clearSnapshot=[];back()}
        else if(key==="clear"){clearSnapshot=community.updates.slice();open(key)}
        else if(key==="updates")open(key)
        else if(key.startsWith("read:")){
            const item=community.updates.find(it=>it.token===key.slice(5))
            if(!item)return
            community.manageUpdates("read",[item])
            const task=community.action(item)
            if(task==="chat" || task==="friend") {
                contactId=item.target
                if(task==="chat")community.post("chat",{id:contactId})
                open(task)
            } else if(task==="game"){
                community.selectedGame=game({game:item.target,title:item.kind==="achievement"?item.detail:item.title})
                community.progress=({})
                open("game")
                community.detail("game")
            } else if(task){
                community.close()
                const source=community
                Qt.callLater(()=>source.follow(item))
            }
        }
        else if(key.startsWith("played:")){
            community.selectedGame=game(pages.selected.item)
            community.progress=({})
            open("game")
            community.detail("game")
        } else if(key==="folder" || key==="watch")importing=key
        else if(key==="unlink" && !playing)community.detail("unlink")
        else if(key==="unwatch")open("removeImport")
        else if(key==="removeImported")community.detail("unwatch")
        else if(key==="backup" || key==="auto" || key==="refreshAwards")community.detail(key)
        else if(key.startsWith("award:")){selectedAward=pages.selected.item;open("achievement")}
        else if(key==="pin" && selectedAward)community.detail("pin",{code:selectedAward.code,provider:selectedAward.provider})
        else if(key.startsWith("copy:")){selectedCopy=pages.selected.item;open("restore")}
        else if(key==="restoreNow" && selectedCopy){
            pages.index=0
            community.detail("restore",{id:selectedCopy.id})
        }
        else open(key)
    }
    Connections {
        target:hub.community
        function onProgressChanging(){
            hub.previousProgressRow=pages.selected?.id || ""
        }
        function onResult(op,data) {
            hub.restoreRow(hub.previousProgressRow)
            hub.previousProgressRow=""
            if(hub.mode==="achievement"){
                const award=data.achievements.find(item=>item.provider===hub.selectedAward?.provider && item.code===hub.selectedAward?.code)
                if(award)hub.selectedAward=award
                else {hub.selectedAward=null;hub.back()}
            }
            if(op==="refreshAwards"){
                if(hub.mode==="imports")hub.back()
                if(hub.mode==="sources")hub.back()
                if(hub.mode==="game")hub.open("awards")
                if(hub.mode==="awards"){
                    if(!pages.selected?.item)pages.index=pages.selectable(0)
                    hub.feedback=I18n.tr("Imported data updated")
                }
            }
            if(op==="watch" && hub.mode==="imports"){
                hub.back()
                if(hub.mode==="sources")hub.back()
                if(hub.mode==="game")hub.open("awards")
            }
            if(op==="folder" && hub.mode==="sources"){hub.back();hub.open("saves")}
            if(op==="unwatch"){
                if(hub.mode==="removeImport")hub.back()
                if(hub.mode==="imports")hub.back()
                if(hub.mode==="awards")hub.back()
                hub.selectedAward=null
            }
            if(op==="unlink" && hub.mode==="saves")hub.back()
            if(op==="restore" && hub.mode==="restore")hub.back()
            if(op==="backup" || op==="restore")hub.feedback=I18n.tr(op==="restore"?"Folder restored":"Backup complete")
        }
        function onErrorChanged(){
            if(hub.community.error){hub.loginTarget=hub.newPlayerFrom="";hub.waitingForName="";hub.afterward=""}
        }
        function onStateChanging(){
            // Identity survives inserts and sorting in asynchronous lists.
            hub.previousRow=["updates","friends","requests","blocked","activity","profiles","home","conversations"].includes(hub.mode)
                ? pages.selected?.id || "" : ""
        }
        function onEvent(type) {
            if(type==="achievement" && source.path)inspect.restart()
            if(type!=="state")return
            if(hub.community.signingIn && hub.person.id) {
                if(hub.loginTarget===hub.person.id) {
                    hub.loginTarget=""
                    if(hub.person.name)hub.community.close()
                    else hub.editing="name"
                    return
                }
                if(hub.newPlayerFrom && hub.person.name &&
                   hub.person.id!==hub.newPlayerFrom){
                    hub.newPlayerFrom=""
                    hub.open("avatar")
                    return
                }
            }
            hub.restoreRow(hub.previousRow)
            hub.previousRow=""
            if(hub.waitingForName && hub.person.name){
                const task=hub.afterward
                hub.afterward=hub.waitingForName=""
                if(task)Qt.callLater(()=>hub.press(task))
            }
            if(hub.mode==="chat" && hub.snapshot.messages?.length && hub.snapshot.messages[hub.snapshot.messages.length-1].mine)hub.draft=""
        }
    }
    TextEdit {id:code;visible:false;readOnly:true;textFormat:TextEdit.PlainText}
    Loader {
        id:board
        anchors.fill:parent
        enabled:!form.active && !picker.active
        active:hub.boardVisible
        focus:active
        sourceComponent:GameSocialBoard {hub:hub}
    }
    Loader {
        id:identity
        anchors.fill:parent
        active:hub.personalVisible
        enabled:!form.active && !picker.active
        focus:active
        sourceComponent:GameIdentity {hub:hub}
    }
    GameSocialPages {
        id:pages
        anchors.fill:parent
        visible:!chat.active && !identity.active && !hub.boardVisible
        enabled:!form.active && !picker.active
        hub:hub
        onChoose:(key,delta)=>hub.press(key,delta)
        onDismissed:hub.back()
        onShortcutPressed:hub.shortcut()
        onSecondaryPressed:if(hub.mode==="home" || hub.mode==="friends")hub.open("requests")
    }
    Loader {
        id:chat
        anchors.fill:parent
        active:hub.mode==="chat" || hub.mode==="quick"
        focus:active
        enabled:!form.active
        sourceComponent:GameChat {flow:hub}
    }
    Loader {
        id:form
        anchors.fill:parent
        active:!!hub.editing
        focus:active
        sourceComponent:GameTextEntry {
            context:hub.community.signingIn?"QuickGaming":I18n.tr("Social")
            scene:hub.person?.background || GameImages.landscape(hub.accent,true)
            conversation:hub.editing==="message" && chat.active
            fieldIcon:conversation?"message-circle":hub.editing==="reply" || hub.editing==="bio"?"edit":"user"
            acceptLabel:I18n.tr(conversation?"Send":hub.editing==="address"?"Add":hub.editing==="create"?"Create":"Save")
            title:I18n.tr(({reply:"Edit reply",create:"New profile",name:"Display name",bio:"About me",address:"Friend code",message:"Write message"})[hub.editing] || "Profile")
            initial:hub.editing==="reply"?pages.rows[hub.replySlot]?.label || "":hub.editing==="message"?hub.draft:["name","bio"].includes(hub.editing)?hub.person[hub.editing] || "":""
            placeholder:hub.editing==="reply"?I18n.tr("Leave it empty to restore the original reply."):hub.editing==="address"?I18n.tr("Paste or enter the full code"):""
            limit:({address:100,bio:96,message:1024,reply:160})[hub.editing] || 28
            allowEmpty:hub.editing==="bio" || hub.editing==="reply"
            onAccepted:value=>hub.submit(hub.editing,value)
            onCanceled:hub.back()
        }
    }
    Loader {
        id:picker
        anchors.fill:parent
        active:!!hub.importing
        focus:active
        sourceComponent:Rectangle {
            color:"#f00a101a"
            readonly property alias browser:tree
            readonly property alias typing:tree.typing
            function navigate(button){tree.navigate(button)}
            ControllerFilePicker {
                id:tree
                anchors.fill:parent
                consoleMode:true
                title:I18n.tr(kind==="folder"?"Choose folder":hub.importing==="background"?"Profile background":hub.importing==="portrait"?"Choose photo":"Achievements file")
                kind:hub.importing==="folder"?"folder":"file"
                filters:kind==="folder"?["*"]:hub.importing==="portrait" || hub.importing==="background"?["*.png","*.jpg","*.jpeg","*.webp"]:["*.json","*.xml"]
                onAccepted:value=>hub.submit(hub.importing,value)
                onCanceled:hub.back()
            }
        }
    }
}
