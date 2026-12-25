-- Floating desktop policy and reversible, compositor-owned minimize state.
local M={}
function M.install(hl, modeFor, applyMode, stateDirectory, managed)
    local wm=hl._quickintoshWM or {minimized={}}
    hl._quickintoshWM=wm
    local function selector(w)return 'address:'..w.address end
    local function window(address)for _,w in ipairs(hl.get_windows())do if w.address==address then return w end end end
    local function normal(w)return w and w.workspace and not w.workspace.special end
    local cli=os.getenv('QUICKINTOSH_CLI')
    if not cli or cli=='' then
        local private=(os.getenv('HOME') or '')..'/.local/share/quickintosh/bin/quickintosh'
        local file=io.open(private,'r')
        if file then file:close();cli=private else cli='quickintosh' end
    end
    local ipc="'"..cli:gsub("'","'\\''").."' ipc call windowManager "
    function wm.request(address,restore)
        if not tostring(address):match('^0x%x+$') then return end
        hl.exec_cmd(ipc..(restore and 'restore ' or 'minimize ')..address)
    end
    function wm.mode()
        local ws=hl.get_active_special_workspace() or hl.get_active_workspace()
        return modeFor(ws)
    end
    function wm.publish()
        local runtime=os.getenv('XDG_RUNTIME_DIR')
        if not runtime then return end
        local path=runtime..'/quickintosh-window-mode'
        local file=io.open(path..'.tmp','w')
        if file then file:write(wm.mode()..'\n');file:close();os.rename(path..'.tmp',path) end
    end
    -- Both survive reading the configuration again, as wm.minimized does.
    wm.covered=wm.covered or {}
    if not wm.maximized then
        wm.maximized={}
        for _,w in ipairs(hl.get_windows())do if w.fullscreen==1 then wm.maximized[w.address]=true end end
    end
    -- on_focus_under_fullscreen 0: a new window is tiled for a moment before it floats.
    -- Hyprland's default takes that as a reason to shrink the maximized window.
    -- follow_mouse 2: only a click moves the keyboard, but the pointer still belongs to
    -- what is under it. With 0 nothing is told that the pointer left for another
    -- window, so the Dock kept its icon magnified and labelled.
    local function applyInput(ws)
        if not ws or ws.special then return end
        local macos=modeFor(ws)=='macos'
        hl.config({input={follow_mouse=macos and 2 or 1},misc={on_focus_under_fullscreen=macos and 0 or 2}})
    end
    function wm.select(mode)
        if mode~='macos' and mode~='tiled' and mode~='canvas' and mode~='scrolling' then error('Unknown window mode') end
        local ws=hl.get_active_special_workspace() or hl.get_active_workspace()
        if not ws then return end
        local key=ws.special and ws.name or tostring(ws.id)
        local path=stateDirectory..'/state-'..key
        local file=assert(io.open(path..'.tmp','w'));file:write(mode..'\n');file:close();assert(os.rename(path..'.tmp',path))
        for _,w in ipairs(hl.get_workspace_windows(ws)) do applyMode(w,ws) end
        hl.workspace_rule({workspace=ws.special and ws.name or tostring(ws.id),layout=mode=='scrolling' and 'scrolling' or 'dwindle'})
        applyInput(ws)
        wm.publish()
    end
    local function order(w,mode)hl.dispatch(hl.dsp.window.alter_zorder({mode=mode,window=selector(w)}))end
    -- Hyprland draws every window that was once chosen above a maximized one, whatever
    -- the order. Send them under it, the highest first so they keep their own order.
    local function raise(w)
        order(w,'top')
        if w.fullscreen==0 or modeFor(w.workspace)~='macos' then return end
        local focused=hl.get_active_window()
        if not focused or focused.address~=w.address then return end -- A modal dialog keeps the focus.
        local list=hl.get_workspace_windows(w.workspace)
        for i=#list,1,-1 do
            local other=list[i]
            if other.address~=w.address and other.floating and not other.pinned then order(other,'bottom') end
        end
    end
    -- The rules for the corners below the menu bar match this tag.
    local function tag(w,on)hl.dispatch(hl.dsp.window.tag({tag=(on and '+' or '-')..'quickintosh-maximized',window=selector(w)}))end
    local function tagged(w)
        for _,name in ipairs(w.tags or {})do if name:match('^quickintosh%-maximized%*?$') then return true end end
    end
    local function maximizedOn(ws,except)
        for _,other in ipairs(hl.get_workspace_windows(ws))do
            if other.address~=except and other.fullscreen~=0 then return other end
        end
    end
    local function animate(w,on)hl.dispatch(hl.dsp.window.set_prop({prop='no_anim',value=on and '0' or '1',window=selector(w)}))end
    local function maximize(w,on)
        -- Two maximized windows change places at once: nobody should see one of them shrink.
        local other=on and w.workspace and maximizedOn(w.workspace,w.address)
        if other then
            local both={w.address,other.address} -- Either may be closed before the timer runs.
            animate(w,false);animate(other,false)
            hl.timer(function()
                for _,address in ipairs(both)do local live=window(address);if live then animate(live,true) end end
            end,{timeout=50,type='oneshot'})
        end
        hl.dispatch(hl.dsp.window.fullscreen_state({internal=on and 1 or 0,client=0,action='set',layout_aware=false,window=selector(w)}))
        -- fullscreen_state turns sync off; later requests of the application (YouTube F) need it.
        hl.dispatch(hl.dsp.window.set_prop({prop='sync_fullscreen',value='1',window=selector(w)}))
        tag(w,on)
    end
    -- Called once a new window has its place. It was tiled when it opened, so over a
    -- maximized window Hyprland did not give it the focus.
    function wm.opened(w)
        local ws=hl.get_active_special_workspace() or hl.get_active_workspace()
        if not ws or w.fullscreen~=0 or w.workspace.id~=ws.id or modeFor(ws)~='macos' or not maximizedOn(ws,w.address) then return end
        hl.dispatch(hl.dsp.focus({window=selector(w)}))
        raise(w)
    end
    function wm.minimize(address)
        local w=window(address)
        -- The workspace is the truth: a record can outlive a window that another
        -- route brought back, and must not block minimizing it again.
        if not normal(w) then return false end
        wm.minimized[address]={workspace=w.workspace.id,pid=w.pid}
        hl.dispatch(hl.dsp.window.set_prop({prop='no_anim',value='1',window=selector(w)}))
        -- Persist order and original workspace across shell and Lua restarts.
        wm.serial=math.max((wm.serial or 0)+1,os.time()*1000)
        local cls='qimin_'..wm.serial..'_'..w.workspace.id
        hl.dispatch(hl.dsp.window.move({workspace='special:hidden_'..cls,window=selector(w),follow=false}))
        return true
    end
    -- focus=false: the user moved on to another window during the animation.
    function wm.restore(address,focus)
        local w=window(address);local saved=wm.minimized[address]
        if not w then wm.minimized[address]=nil;return false end
        if saved and w.pid~=saved.pid then wm.minimized[address]=nil;return false end
        if not saved then
            if not w.workspace or not tostring(w.workspace.name):match('^special:hidden_') then return false end
            local ws=hl.get_active_workspace();if not ws then return false end
            local origin=tostring(w.workspace.name):match('^special:hidden_qimin_%d+_(%d+)$')
            saved={workspace=tonumber(origin) or ws.id,pid=w.pid}
        end
        local destination=hl.get_active_workspace()
        if not destination or destination.special then return false end
        hl.dispatch(hl.dsp.window.set_prop({prop='no_anim',value='1',window=selector(w)}))
        hl.dispatch(hl.dsp.window.move({workspace=destination.id,window=selector(w),follow=false}))
        wm.minimized[address]=nil
        wm.restoreTimers=wm.restoreTimers or {}
        local pid=w.pid
        wm.restoreTimers[address]=hl.timer(function()
            local live=window(address)
            if live and live.pid==pid and not wm.minimized[address] then
                hl.dispatch(hl.dsp.window.set_prop({prop='no_anim',value='0',window=selector(live)}))
            end
            wm.restoreTimers[address]=nil
        end,{timeout=50,type='oneshot'})
        if focus~=false then
            hl.dispatch(hl.dsp.focus({workspace=destination.id}))
            hl.dispatch(hl.dsp.focus({window=selector(w)}))
            raise(w)
        end
        return true
    end
    -- The one way to go to a window (switcher, Cmd+`). The state is read here, at
    -- the moment of use: copies kept by the shell are late after a minimize.
    function wm.activate(address)
        local w=window(address)
        if not w then return false end
        local name=w.workspace and tostring(w.workspace.name) or ''
        if name:match('^special:hidden_qimin_') then wm.request(address,true);return true end
        if name:match('^special:hidden_') then
            local mac=hl._quickintoshMacState
            if mac and mac.unhide then mac.unhide(address);return true end
            return wm.restore(address)
        end
        hl.dispatch(hl.dsp.focus({window=selector(w)}))
        raise(w)
        return true
    end
    function wm.zoom(address,fullscreen)
        local w=window(address);if not w then return end
        if fullscreen then
            hl.dispatch(hl.dsp.window.fullscreen({mode='full',action='toggle',window=selector(w)}))
        else
            maximize(w,w.fullscreen~=1)
        end
    end
    hl.on('window.minimize',function(w,on)
        if on and normal(w) then wm.request(w.address,false) end
        if not on and w and wm.minimized[w.address] then wm.request(w.address,true) end
    end)
    -- Maximizing has many routes: this file, the application's own button, a drag. Hyprland
    -- keeps one maximized window per workspace and shrinks the one before it, so remember
    -- that one, to maximize it again when the user goes back to it.
    local shrunk
    hl.on('window.fullscreen',function(w)
        if not w or not w.workspace then return end
        local address=w.address
        wm.covered[address]=nil
        if w.fullscreen~=0 then
            if shrunk and shrunk.address~=address and shrunk.workspace==w.workspace.id and modeFor(w.workspace)=='macos' then
                wm.covered[shrunk.address]=true
            end
            shrunk=nil
            -- Fullscreen over a maximized window ends in the maximized one: the record stays.
            if w.fullscreen==1 then wm.maximized[address]=true end
            return
        end
        shrunk=wm.maximized[address] and {address=address,workspace=w.workspace.id} or nil
        wm.maximized[address]=nil
        -- A move between workspaces takes the state off and back on; by then it is back.
        hl.timer(function()
            shrunk=nil
            local live=window(address)
            if not live or live.fullscreen~=0 then return end
            if tagged(live) then tag(live,false) end
            -- One that was fullscreen when the mode was applied still has to follow it.
            if normal(live) and not live.floating and modeFor(live.workspace)=='macos' then applyMode(live,live.workspace) end
        end,{timeout=1,type='oneshot'})
    end)
    hl.on('window.close',function(w)
        if not w then return end
        wm.minimized[w.address]=nil;wm.covered[w.address]=nil;wm.maximized[w.address]=nil
    end)
    -- An application can activate itself while minimized or hidden (a notification, a
    -- link opened elsewhere). Hyprland then opens its parking workspace as an overlay
    -- that keeps the focus, so return the window to the desktop. The timer leaves the
    -- focus change that opened it finished first.
    local function parked(space)return space and tostring(space.name):match('^special:hidden_') end
    hl.on('workspace.special_active',function(space)
        if not parked(space) then return end
        hl.timer(function()
            local open=hl.get_active_special_workspace()
            if not parked(open) then return end
            local focused=hl.get_active_window()
            local target
            for _,w in ipairs(hl.get_windows())do
                if w.workspace and w.workspace.name==open.name and (not target or focused and w.address==focused.address) then target=w end
            end
            if not target then return end
            local mac=hl._quickintoshMacState
            if mac and mac.unhide and not tostring(open.name):match('^special:hidden_qimin_') then mac.unhide(target.address)
            else wm.restore(target.address) end
        end,{timeout=1,type='oneshot'})
    end)
    if managed then return wm end
    -- Hyprland focuses without raising, which left the chosen window typing from
    -- behind another one. Focus only follows a click or a command in this mode.
    hl.on('window.active',function(w)
        if not w or not w.workspace or modeFor(w.workspace)~='macos' then return end
        if wm.covered[w.address] and w.fullscreen==0 then maximize(w,true) end
        raise(w)
    end)
    hl.on('workspace.active',function(ws)applyInput(ws);wm.publish()end)
    hl.on('monitor.focused',function()applyInput(hl.get_active_workspace());wm.publish()end)
    applyInput(hl.get_active_workspace())
    -- At login the configuration is read before there is a workspace.
    hl.on('hyprland.start',function()applyInput(hl.get_active_workspace())end)
    wm.publish()
    return wm
end
return M
