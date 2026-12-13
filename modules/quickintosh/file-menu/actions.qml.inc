    function quickActions(path, directory) {
        const items=[{label:I18n.tr("Make Shortcut"), action:"file:shortcut"}]
        if(directory)return items
        const raster=/\.(png|jpe?g|webp)$/i.test(path)
        const picture=raster || /\.(gif|avif)$/i.test(path)
        if(picture || WallpaperSettings.isVideo(path))
            items.push({label:I18n.tr("Set Desktop Picture"),action:"file:wallpaper"})
        if(picture)items.push({label:I18n.tr("Set Lock Screen"),action:"file:lockscreen"})
        if(raster)items.push(
            {label:I18n.tr("Rotate Left"),action:"file:rotate-left"},
            {label:I18n.tr("Rotate Right"),action:"file:rotate-right"},
            {label:I18n.tr("Convert to PNG"),action:"file:png"},
            {label:I18n.tr("Convert to JPEG"),action:"file:jpeg"},
            {label:I18n.tr("Convert to WebP"),action:"file:webp"})
        return items
    }
    function runQuick(action,path) {
        Quickshell.execDetached(["@ACTIONS@",action.slice(5),path])
    }
    property var openChoices: []
    property string choicesPath: ""
    Process {
        id: applications
        stdout: StdioCollector {
            onStreamFinished: {
                if(!text.trim() || applications.command[2]!==root.choicesPath)return
                const apps=JSON.parse(text).slice(0,7).map(app=>({label:app.name,action:"file:launch:"+app.id}))
                root.openChoices.splice(0,0,...apps)
            }
        }
    }
    function fileMenu(target) {
        const count=root.targetsOf(target).length
        const single=count===1
        const rows=[]
        function add(label,action){rows.push({label:label,action:action})}
        function divider(){rows.push({separator:true})}
        add(I18n.tr("Open"),"open")
        if(single && !target.isDir){
            root.choicesPath=target.path
            root.openChoices=[{label:I18n.tr("Other Application…"),action:"chooser"}]
            if(!applications.running){
                applications.command=["@ACTIONS@","apps",target.path]
                applications.running=true
            }
            rows.push({label:I18n.tr("Open With"),children:root.openChoices})
        }
        divider()
        rows.push({label:single ? I18n.tr("Move to Trash"):I18n.tr("Move %1 Items to Trash").arg(count),action:"trash",danger:true})
        divider()
        if(single){
            add(I18n.tr("Get Info"),"info")
            add(I18n.tr("Rename"),"rename")
        }
        add(single ? I18n.tr("Compress “%1”").arg(target.name):I18n.tr("Compress"),"compress")
        add(I18n.tr("Duplicate"),"duplicate")
        if(single){
            const actions=quickActions(target.path,target.isDir)
            rows.push(actions.shift())
            if(!target.isDir)add(I18n.tr("Quick Look"),"preview")
            add(I18n.tr("Show in Finder"),"reveal")
            if(actions.length)rows.push({label:I18n.tr("Quick Actions"),children:actions})
        }
        divider()
        add(I18n.tr("Copy"),"copy-files")
        add(I18n.tr("Cut"),"cut-files")
        add(single ? I18n.tr("Copy Path"):I18n.tr("Copy Paths"),"copy-path")
        return rows
    }
