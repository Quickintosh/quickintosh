pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import Quickshell.Widgets
import Quickshell
import qs.services

FocusScope {
    id: page
    required property var flow
    readonly property var game: flow.product
    readonly property var community: flow.host.community
    readonly property string played: community.recordedTime(flow.readyEntry || flow.library.find(g=>app && g.steamId===app))
    readonly property var friends: {
        const title=game?.name?.trim().toLowerCase()
        if(!title)return []
        const result=[]
        for(const person of community.people){
            if(person.relation!=="friend" || !person.profile)continue
            const profile=person.profile
            const live=person.online && profile.game?.trim().toLowerCase()===title
            const pos=(profile.recent || []).findIndex(t=>t.trim().toLowerCase()===title)
            if(!live && pos<0)continue
            const seconds=profile.recentSeconds?.[pos]
            const status=live?"In game":person.online?"Online":"Offline"
            result.push({title:person.name,friend:person,live:!!live,
                body:[I18n.tr(status),seconds!=null?I18n.tr("Time in focus")+"  "+community.time(seconds):""].filter(Boolean).join("   ·   ")})
        }
        return result.sort((a,b)=>Number(b.live)-Number(a.live))
    }
    readonly property var prefs: SettingsPreferences.accessibility
    readonly property real u: Math.min(width/1440,height/810)
    readonly property real typeScale: Math.min(1.35,prefs.textScale)
    readonly property real side: width*.058
    readonly property string app: String(game?.steamId || "")
    property var metadata: ({})
    property var art: ({})
    property bool failed: false
    property bool artFailed: false
    property int level: 0
    property int command: 0
    property string section: "media"
    property int index: 0
    property bool expanded: false
    readonly property string studio: metadata.studio || game?.studio || art.studio || ""
    readonly property string summary: game?.summary || art.summary || metadata.description ||
        (game?.origins || []).map(o=>o.label).filter(Boolean).join("   ·   ") ||
        (flow.readyEntry ? I18n.tr("In your library") : "")
    readonly property var localArt: [...new Set([game?.banner,game?.capsule,game?.cover && game?.image].filter(Boolean))]
    readonly property string score: metadata.votes ? Math.round(100*metadata.positive/metadata.votes)+"%  ·  "+Number(metadata.votes).toLocaleString(Qt.locale(),"f",0)+" "+I18n.tr("reviews") : ""
    readonly property var stills: game?.stills?.length ? game.stills : [art.still0,art.still1,art.still2].filter(Boolean)
    readonly property string video: game?.video || art.video || ""
    readonly property var related: flow.market.products.filter(other=>{
        if(!game || other.uid===game.uid)return false
        const series=name=>name.toLowerCase().split(/[:–—]| \d/)[0].trim()
        return (studio && other.studio===studio) || (series(game.name).length>3 && series(game.name)===series(other.name)) ||
            other.tags?.filter(t=>game.tags?.includes(t)).length>=3
    })
    readonly property var media: (video?[{title:I18n.tr("Video preview"),movie:true,image:stills[0] || game?.banner}]:[])
        .concat(!stills.length ? localArt.map(image=>({image:image,title:game.name})) : stills.map((image,i)=>({image:image,title:I18n.tr("Screenshot")+" "+(i+1)})))
    readonly property var sections: [
        {key:"media",title:I18n.tr("Media"),items:media},
        {key:"about",title:I18n.tr("About this game"),items:[{title:studio || game?.name,body:metadata.description || summary}]},
        {key:"reviews",title:I18n.tr("Reviews"),items:(metadata.reviews || []).map(r=>({title:I18n.tr(r.positive?"Recommended":"Not recommended"),body:r.body}))},
        {key:"awards",title:I18n.tr("Achievements"),items:(metadata.achievements || []).map(name=>({title:name,body:game?.name+"  ·  Steam"}))},
        {key:"dlc",title:"DLC",items:metadata.dlc || []},
        {key:"friends",title:I18n.tr("Friends")+(friends.length?"  "+friends.length:""),items:friends},
        {key:"related",title:I18n.tr("Related games"),items:related.map(g=>({title:g.name,game:g,image:g.capsule || g.banner}))}
    ]
    readonly property int tab: Math.max(0,sections.findIndex(s=>s.key===section))
    readonly property var rows: sections[tab].items
    readonly property var current: rows[index] || null
    readonly property bool loading: info.running || artwork.running
    readonly property var buttons: [flow.readyEntry?I18n.tr("Play game"):I18n.tr(game?.origins?.[0]?.provider==="public" && !game?.freeSteam?"View on Steam":"Download"),I18n.tr("Game options")].concat(app?[I18n.tr("Refresh from Steam")]:[])
    function refresh(){
        if(!app || loading)return
        failed=artFailed=false
        info.execute("product",{action:"product",id:app})
        if(!game.artCached || (prefs.gamingGallery && !stills.length) || (prefs.gamingVideos && !video))
            artwork.fetch("product",app,prefs.gamingGallery)
    }
    function reset(){
        info.cancel()
        artwork.cancel()
        metadata=({})
        art=({})
        failed=artFailed=false
        level=command=index=0
        section="media"
        expanded=false
        if(prefs.gamingOnline && !flow.market.playing)Qt.callLater(refresh)
    }
    onAppChanged:if(ready)reset()
    property bool ready:false
    Component.onCompleted:{ready=true;reset();forceActiveFocus()}
    GameMedia {
        id:info
        onResult:(context,request,result)=>{if(request.id===page.app)page.metadata=result.page || ({})}
        onFailure:page.failed=true
    }
    GameMedia {
        id:artwork
        onResult:(context,request,result)=>{if(request.id===page.app)page.art=result.item || ({})}
        onFailure:page.artFailed=true
    }
    function selectTab(i){
        section=sections[Math.max(0,Math.min(sections.length-1,i))].key
        index=0
        level=1
        rail.positionViewAtBeginning()
    }
    function collapse(){
        if(expanded){expanded=false;return true}
        if(level>0){level--;return true}
        return false
    }
    function action(i){
        if(i===2){refresh();return}
        if(i===1 || !flow.readyEntry)flow.open("origins")
        else flow.play()
    }
    function show(i){
        if(!rows[i])return
        level=2
        index=i
        if(current.game){
            const pos=flow.market.products.findIndex(g=>g.uid===current.game.uid)
            if(pos>=0){flow.market.selectedId=current.game.uid;flow.index=pos;reset()}
        } else if(section==="dlc"){
            if(/^[1-9][0-9]{0,9}$/.test(current.id))Quickshell.openUrlExternally("https://store.steampowered.com/app/"+current.id+"/")
        } else expanded=true
    }
    function navigate(b){
        const dx=b===13 || b===9?-1:b===14 || b===10?1:0
        if(b===1){flow.back();return}
        if(expanded){
            if(dx && rows.length>1) index=(index+dx+rows.length)%rows.length
            else if(b===0)expanded=false
            else if(b===11 || b===12)reader.contentY=Math.max(0,Math.min(Math.max(0,reader.contentHeight-reader.height),reader.contentY+(b===11?-1:1)*reader.height*.7))
            return
        }
        if(b===9 || b===10){selectTab(tab+dx);return}
        if(b===11)level=Math.max(0,level-1)
        else if(b===12 || (b===0 && level===1)){
            if(level===0)level=1
            else if(rows.length)level=2
            else if(b===0 && section!=="friends" && section!=="related")refresh()
        } else if(b===0)level===0?action(command):show(index)
        else if(dx){
            if(!level)command=Math.max(0,Math.min(buttons.length-1,command+dx))
            else if(level===1)selectTab(tab+dx)
            else index=Math.max(0,Math.min(rows.length-1,index+dx))
        }
    }
    Keys.onPressed:e=>{
        const b=({[Qt.Key_Up]:11,[Qt.Key_Down]:12,[Qt.Key_Left]:13,[Qt.Key_Right]:14,
            [Qt.Key_Return]:0,[Qt.Key_Enter]:0,[Qt.Key_Escape]:1,[Qt.Key_Q]:9,[Qt.Key_E]:10})[e.key]
        if(b!==undefined && (!e.isAutoRepeat || b>=11))navigate(b)
        e.accepted=true
    }
    component Copy: Text {
        property real px:21
        font.family:"SF Pro Text"
        font.pixelSize:Math.max(12,Math.round(px*page.u*page.typeScale))
        font.weight:Font.Medium
        textFormat:Text.PlainText
        color:"white"
        elide:Text.ElideRight
    }
    Rectangle {anchors.fill:parent;color:"#090b11"}
    Image {
        id:productScene
        width:parent.width;height:parent.height*.88
        source:GameImages.landscape(page.game) || (GameImages.enabled?page.art.banner || "":"")
        sourceSize:Qt.size(1920,1080)
        fillMode:Image.PreserveAspectCrop
        asynchronous:true
    }
    Rectangle {
        anchors.fill:parent
        gradient:Gradient {
            orientation:Gradient.Horizontal
            GradientStop {position:0;color:"#e2090b11"}
            GradientStop {position:1;color:"#12090b11"}
        }
    }
    Rectangle {
        anchors.fill:parent
        gradient:Gradient {
            GradientStop {position:0;color:"#99090b11"}
            GradientStop {position:.29;color:"transparent"}
            GradientStop {position:.79;color:"#fa090b11"}
            GradientStop {position:1;color:"#090b11"}
        }
    }
    Copy {
        x:page.side;y:35*page.u
        text:"‹   "+I18n.tr("Store")+"    /    "+(page.game?.name || "")
        width:parent.width*.6
        TapHandler {onTapped:page.flow.back()}
    }
    Copy {
        anchors.right:parent.right;anchors.rightMargin:page.side;y:35*page.u
        text:page.loading?I18n.tr("Loading…"):page.score
        width:parent.width*.32;horizontalAlignment:Text.AlignRight
    }
    Image {
        id:logo
        x:page.side;y:94*page.u;width:465*page.u;height:125*page.u
        source:page.game?.logo || page.art.logo || ""
        horizontalAlignment:Image.AlignLeft
        fillMode:Image.PreserveAspectFit
        asynchronous:true
    }
    Copy {
        visible:logo.status!==Image.Ready
        x:page.side;y:120*page.u;width:parent.width*.8
        text:page.game?.name || "";px:62;font.weight:Font.Bold
    }
    Copy {
        x:page.side;y:238*page.u;width:parent.width*.82;px:19
        text:[page.played,page.studio,page.metadata.released,...(page.metadata.genres || []),page.metadata.total?page.metadata.total+" "+I18n.tr("Achievements"):""].filter(Boolean).join("    ·    ")
    }
    Copy {
        x:page.side;y:281*page.u;width:parent.width*.56;height:91*page.u
        text:page.summary
        wrapMode:Text.Wrap;maximumLineCount:3;px:20;color:"#e6ffffff"
    }
    Row {
        x:page.side;y:389*page.u;spacing:18*page.u
        Repeater {
            model:page.buttons
            Rectangle {
                required property int index
                required property string modelData
                height:58*page.u;width:actionLabel.implicitWidth+54*page.u;radius:height/2
                color:"transparent"
                GameGlass {
                    anchors.fill:parent
                    scene:productScene
                    primary:parent.index===0
                    solid:page.prefs.increaseContrast || page.prefs.reduceTransparency
                    light:false
                    action:true
                }
                Copy {id:actionLabel;anchors.centerIn:parent;text:parent.modelData;px:20;color:parent.index===0?"#13151c":"white"}
                Rectangle {
                    anchors.fill:parent;anchors.margins:-5*page.u;radius:height/2
                    visible:page.level===0 && page.command===parent.index
                    color:"transparent";border.color:"white";border.width:2
                }
                TapHandler {onTapped:page.action(parent.index)}
            }
        }
    }
    ListView {
        id:tabs
        x:page.side;y:486*page.u;width:parent.width-2*x;height:57*page.u
        orientation:ListView.Horizontal;spacing:30*page.u;clip:true
        model:page.sections;currentIndex:page.tab
        highlightMoveDuration:GameMotion.duration(230)
        delegate:Copy {
            required property int index
            required property var modelData
            height:tabs.height
            verticalAlignment:Text.AlignVCenter
            text:modelData.title;px:21
            color:index===page.tab?"white":"#bfffffff"
            font.weight:index===page.tab?Font.Bold:Font.Medium
            Rectangle {
                anchors.bottom:parent.bottom; width:parent.width;height:3;radius:2
                visible:parent.index===page.tab;color:page.level===1?"white":"#88ffffff"
            }
            TapHandler {onTapped:page.selectTab(parent.index)}
        }
    }
    ListView {
        id:rail
        x:page.side;y:570*page.u;width:parent.width-2*x;height:157*page.u
        orientation:ListView.Horizontal;spacing:22*page.u
        model:page.rows;currentIndex:page.index
        onModelChanged:{
            if(page.index>=count)page.index=Math.max(0,count-1)
            if(!count && page.level===2){page.expanded=false;page.level=1}
        }
        add:Transition {
            NumberAnimation {property:"opacity";from:0;to:1;duration:GameMotion.duration(250);easing.type:Easing.OutCubic}
        }
        highlightMoveDuration:GameMotion.duration(245)
        delegate:Rectangle {
            id:tile
            required property int index
            required property var modelData
            width:(page.section==="about"?750:page.section==="reviews"?450:280)*page.u
            height:rail.height;radius:17*page.u;color:"#20222b"
            scale:page.level===2 && index===page.index?1.035:1
            Behavior on scale {NumberAnimation{duration:GameMotion.duration(220);easing.type:Easing.OutCubic}}
            opacity:page.level!==2 || index===page.index?1:.74
            Behavior on opacity {NumberAnimation{duration:GameMotion.duration(180)}}
            GameArt {
                visible:!!tile.modelData.image
                anchors.fill:parent
                game:({capsule:tile.modelData.image || ""})
            }
            ClippingRectangle {
                anchors.fill:parent
                radius:tile.radius
                color:"transparent"
                visible:!!tile.modelData.friend
                Image {
                    anchors.fill:parent
                    source:GameImages.enabled?tile.modelData.friend?.background || "":""
                    fillMode:Image.PreserveAspectCrop
                    sourceSize.width:620
                    asynchronous:true
                }
                Rectangle {
                    anchors.fill:parent
                    gradient:Gradient {
                        GradientStop {position:0;color:"#40060810"}
                        GradientStop {position:1;color:"#ee060810"}
                    }
                }
            }
            GameAvatar {
                visible:!!tile.modelData.friend
                x:19*page.u;y:10*page.u;width:48*page.u
                picture:tile.modelData.friend?.picture || ""
                presence:tile.modelData.friend?.online?"available":"off"
            }
            Copy {
                anchors.fill:parent;anchors.margins:19*page.u;px:18
                visible:!tile.modelData.image
                anchors.topMargin:tile.modelData.friend?68*page.u:19*page.u
                wrapMode:Text.Wrap
                text:tile.modelData.title+(tile.modelData.body?(tile.modelData.friend?"\n":"\n\n")+tile.modelData.body:"")
            }
            Rectangle {
                visible:!!tile.modelData.movie
                anchors.centerIn:parent;width:52*page.u;height:width;radius:width/2;color:"#ad080a11"
                GameSymbol {anchors.centerIn:parent;size:Math.round(26*page.u);iconName:"play"}
            }
            Rectangle {
                anchors.fill:parent;anchors.margins:-5*page.u;radius:tile.radius+5*page.u
                color:"transparent";border.color:"white";border.width:2
                visible:page.level===2 && page.index===tile.index
            }
            TapHandler {onTapped:page.show(tile.index)}
        }
    }
    Copy {
        x:page.side;y:602*page.u;width:parent.width-2*x
        visible:!page.rows.length
        text:page.section==="friends"?I18n.tr("No shared activity for this game"):page.section==="related"?I18n.tr("No related games in this catalog"):page.loading?I18n.tr("Loading…"):page.failed || page.artFailed?I18n.tr("Could not load game details"):
            page.app && !page.prefs.gamingOnline && !page.metadata.studio?I18n.tr("Refresh from Steam"):I18n.tr("No information available")
    }
    Rectangle {
        anchors.fill:parent;visible:page.expanded;color:"#fb090b11"
        TapHandler {onTapped:page.expanded=false}
        Image {
            anchors.fill:parent;anchors.margins:68*page.u
            source:page.expanded && !page.current?.movie?page.current?.image || "":""
            fillMode:Image.PreserveAspectFit
        }
        Loader {
            anchors.fill:parent;anchors.margins:68*page.u
            active:page.expanded && !!page.current?.movie
            sourceComponent:GamePreview {file:page.video;onComplete:page.expanded=false}
        }
        Flickable {
            id:reader
            visible:!page.current?.image && !page.current?.movie
            anchors.centerIn:parent;width:parent.width*.67;height:parent.height*.7
            contentHeight:body.implicitHeight;clip:true
            Copy {
                id:body;width:reader.width;wrapMode:Text.Wrap;px:26
                text:(page.current?.title || "")+"\n\n"+(page.current?.body || "")
                onTextChanged:reader.contentY=0
            }
        }
    }
    Row {
        anchors.right:parent.right;anchors.rightMargin:page.side;y:754*page.u;spacing:36*page.u
        ControllerPrompt {action:1;caption:I18n.tr("Back");foreground:"white";actionable:true;onActivated:page.navigate(1)}
        ControllerPrompt {
            visible:page.level===0 || page.rows.length>0 || (!!page.app && !["friends","related"].includes(page.section))
            action:0;prominent:true;foreground:"white";actionable:true;onActivated:page.navigate(0)
            caption:page.expanded?I18n.tr("Close"):page.level===0?page.buttons[page.command]:
                !page.rows.length?I18n.tr("Refresh from Steam"):page.section==="dlc" && page.level===2?I18n.tr("Open on Steam"):I18n.tr("Open")
        }
    }
}
