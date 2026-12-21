// Reducer for the controller-facing navigation. The host owns game lifetimes.
// Dispatching launch, resume or close only emits a request. Only a subsequent
// event with a matching session token may change the list of open games.
function unique(records) {
    const seen=new Set(), games=new Set()
    return records.filter(record=>{
        if(!record || !record.token || !record.id || seen.has(record.token) || games.has(record.id))return false
        seen.add(record.token)
        games.add(record.id)
        return true
    })
}

function create(page,records,selected) {
    const sessions=unique(records)
    return {page:page,records:sessions,target:selected || "",tab:"quickHome",index:page==="center"?1:0,selection:0,
        visited:[],focus:"cards",button:0,request:null,pending:"",marked:"",launching:""}
}

const tabs=["quickHome","library","shop","musicBrowse","social"]
const lists={
    quickHome:["383870","1551360","1977170","638230","753640"],
    library:["384190","1551360","1977170","638230","383870","1382070","683320","753640"],
    shop:["1977170","1382070","383870","384190","753640"]
}
function selectedId(state) {
    const list=lists[state.page]
    return list?list[state.selection] || list[0]:state.target
}
function at(state,index) {
    return state.records[Math.min(Math.max(0,index), state.records.length-1)]
}
function snapshot(state) {
    return {page:state.page,selection:state.selection,focus:state.focus,button:state.button,index:state.index,
        target:state.target,token:["openGames","resumeHome","anotherGame"].includes(state.page)?(at(state,state.index)?.token||""):""}
}
function go(state,page,remember) {
    if(remember)state.visited=state.visited.concat([snapshot(state)]).slice(-16)
    state.page=page
    state.index=page==="center"?1:0
    state.button=0
    state.focus="cards"
    state.selection=0
    if(tabs.includes(page))state.tab=page
}
function back(state) {
    state.marked=""
    while(state.visited.length) {
        const previous=state.visited[state.visited.length-1]
        state.visited=state.visited.slice(0,-1)
        if(["anotherGame","openGames","resumeHome"].includes(previous.page)&&!state.records.length)continue
        if(previous.page==="anotherGame" && state.records.some(game=>game.id===previous.target))continue
        if(["closeGame","closingGame","closeFailed"].includes(previous.page))continue
        state.page=previous.page
        state.selection=previous.selection
        state.focus=previous.focus==="header"&&!state.records.length?"cards":previous.focus
        state.target=previous.target
        state.button=previous.page==="anotherGame"?0:previous.button
        const pos=state.records.findIndex(game=>game.token===previous.token)
        state.index=previous.token?Math.max(0,pos):previous.index
        return
    }
    go(state,"quickHome")
}
function manage(state) {
    if(!state.records.length)return
    go(state,state.records.length===1?"resumeHome":"openGames",true)
}
function resume(state,record) {
    if(!record)return
    state.request={action:"resume",token:record.token}
}
function launch(state,id,confirmed) {
    if(!id || state.launching)return
    const running=state.records.find(game=>game.id===id)
    if(running) {resume(state,running);return}
    state.target=id
    if(state.records.length && !confirmed) {
        go(state,"anotherGame",true)
        return
    }
    if(confirmed && state.page!=="anotherGame")return
    state.launching=id
    state.request={action:"launch",id:id}
    go(state,"opening",!confirmed)
}
function closePrompt(state,record) {
    if(!record || state.pending)return
    go(state,"closeGame",true)
    state.index=state.records.indexOf(record)
    state.marked=record.token
}
function closeRequest(state) {
    if(!["closeGame","closeFailed"].includes(state.page) || state.pending)return
    if(!state.records.some(game=>game.token===state.marked))return
    state.pending=state.marked
    state.request={action:"close",token:state.marked}
    state.page="closingGame"
    state.button=0
}
function onClosed(state,token) {
    const selected=at(state,state.index)?.token
    if(!state.records.some(game=>game.token===token))return
    const foreground=state.records[0].token===token
    state.records=state.records.filter(game=>game.token!==token)
    const next=state.records.findIndex(game=>game.token===selected)
    if(["openGames","closeGame","closingGame","closeFailed"].includes(state.page))
        state.index=next>=0?next:Math.max(0,Math.min(state.index,state.records.length-1))
    if(state.page==="sessionMenu" && state.records.length===1)state.index=0
    if(state.pending===token)state.pending=""
    if(state.marked===token || (foreground && ["inGame","sessionMenu","center","resumeHome"].includes(state.page))) {
        back(state)
    }
    if(!state.records.length) {
        if(["anotherGame","openGames","closeFailed","closingGame","closeGame","resumeHome"].includes(state.page))back(state)
        if(state.focus==="header")state.focus="cards"
    }
    if(state.page==="anotherGame")state.button=0
}
function dispatch(before,key,value) {
    const state=Object.assign({},before,{request:null})
    const p=state.page, direction=key==="left" || key==="up"?-1:1
    const horizontal=key==="left" || key==="right"
    const vertical=key==="up" || key==="down"
    const game=at(state,state.index)
    const active=state.records[0]
    if(key==="opened" || key==="resumed") {
        const record=key==="opened"?value:state.records.find(row=>row.token===value)
        if(!record || !record.token || !record.id)return state
        if(key==="opened" && state.records.some(row=>row.id===record.id || row.token===record.token))return state
        const requested=state.launching===record.id || key==="resumed"
        if(state.launching===record.id)state.launching=""
        // An unrelated background launch must not change the target of Resume or Close.
        state.records=unique(requested?[record].concat(state.records):state.records.concat([record]))
        if(requested && (key==="resumed" || p==="opening")) {
            go(state,"inGame")
            state.marked=""
            state.visited=[]
        } else if(p==="anotherGame") {
            state.button=0
            if(state.target===record.id)back(state)
        } else if(game && ["openGames","closingGame","closeGame","closeFailed"].includes(p))state.index=Math.max(0,state.records.findIndex(row=>row.token===game.token))
        return state
    }
    if(key==="ended") {onClosed(state,value);return state}
    if(key==="closeError" && value===state.pending) {
        state.pending=""
        if(state.marked===value && p==="closingGame") {state.page="closeFailed";state.button=0}
        return state
    }
    if(key==="launchError" && value===state.launching) {
        state.launching=""
        if(p==="opening")state.page="startError"
        return state
    }
    if(key==="home") {
        state.visited=[]
        state.marked=""
        go(state,"quickHome")
        return state
    }
    if(key==="back") {
        if(state.focus==="header")state.focus="cards"
        else if(["center","sessionMenu"].includes(p))go(state,p==="center"?"inGame":"center")
        else if(p!=="inGame")back(state)
        return state
    }
    if(p==="opening")return state
    if(key==="guide" && active) {go(state,p==="inGame"?"center":"sessionMenu",true);return state}
    if(key==="manage" && active && !["openGames","resumeHome"].includes(p)) {manage(state);return state}
    if(key==="selectGame" && value>=0 && value<state.records.length) {
        if(p==="anotherGame")manage(state)
        state.index=value
        return state
    }
    if(key==="next" || key==="prev") {
        const i=tabs.indexOf(p)
        if(i>=0)go(state,tabs[(i+tabs.length+(key==="prev"?-1:1))%tabs.length])
        return state
    }
    if(tabs.includes(p)) {
        if(key==="up" && active && !(p==="library" && state.selection>=6))state.focus="header"
        else if(state.focus==="header" && key!=="tile") {
            if(key==="ok")manage(state)
            else if(key==="down")state.focus="cards"
        } else if(key==="y" && p==="quickHome")manage(state)
        else if(lists[p]) {
            const list=lists[p], max=list.length-1
            if(key==="tile"&&value>=0&&value<=max) {state.selection=value;state.focus="cards"}
            if(key==="ok" || key==="play" || key==="tile" && value===before.selection) {
                if(p==="shop")go(state,state.selection===2?"unowned":"owned",true)
                else launch(state,selectedId(state),false)
            } else if(horizontal)state.selection=Math.min(max,Math.max(0,state.selection+direction))
            else if(p==="library" && vertical)state.selection=Math.min(max,Math.max(0,state.selection+6*direction))
        }
    } else if(p==="anotherGame") {
        if(horizontal || vertical)state.button=direction>0?1:0
        if(key==="ok" && !state.button)manage(state)
        else if((key==="ok" && state.button===1)||key==="allow")launch(state,state.target,true)
    } else if(p==="openGames") {
        if(horizontal)state.index=Math.min(state.records.length-1,Math.max(0,state.index+direction))
        if(key==="ok" || key==="resume")resume(state,game)
        if(key==="x" || key==="stop")closePrompt(state,game)
    } else if(p==="resumeHome") {
        if(horizontal)state.button=Math.max(0,Math.min(2,state.button+direction))
        if(key==="resume" || key==="ok"&&state.button===0)resume(state,active)
        if(key==="stop" || key==="x" || key==="ok"&&state.button===1)closePrompt(state,active)
        if(key==="menu" || key==="ok"&&state.button===2)go(state,"sessionMenu",true)
    } else if(["closeGame","closeFailed","closingGame","closedGames"].includes(p)) {
        if((horizontal||vertical) && ["closeGame","closeFailed"].includes(p))state.button=direction>0?1:0
        if(key==="confirmStop" || key==="ok"&&state.button===1)closeRequest(state)
        else if(key==="safe" || key==="ok"&&state.button===0) {
            if(p==="closeFailed")resume(state,game)
            else back(state)
        }
    } else if(p==="inGame") {
        if(key==="ok")go(state,"center")
    } else if(p==="center") {
        if(key==="ok")go(state,"sessionMenu",true)
    } else if(p==="sessionMenu") {
        const links=["resume","home","openGames","gameWindows","switchProfile","gameOptions","stop"]
        if(!state.records.length||state.records.length===1)links.splice(2,1)
        if(vertical)state.index=Math.max(0,Math.min(links.length-1,state.index+direction))
        if(key==="ok") {
            const link=links[state.index]
            if(link==="resume")resume(state,active)
            else if(link==="home") {state.visited=[];go(state,"quickHome")}
            else if(link==="stop")closePrompt(state,active)
            else go(state,link,true)
        }
    }
    return state
}
