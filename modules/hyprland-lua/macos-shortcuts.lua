-- macOS shortcut policy. Invoked only for the Quickintosh desktop.
-- Command is SUPER, Option is ALT. Existing per-action overrides take priority.
local M = {}
local tabbedEditors = {
    code=true, ['code-oss']=true, vscodium=true, cursor=true, zed=true,
    ['dev.zed.zed']=true, ['org.kde.kate']=true, ['org.gnome.texteditor']=true,
}
M.defaults = {
    -- Super+A/W/D always opens the same space, even when an editor has focus.
    -- Adding Control gives those three keys back to the application.
    ['Command A']='SUPER + A', ['Close window']='SUPER + W',
    ['Command D']='SUPER + D', ['Toggle fullscreen']='CTRL + SUPER + F',
    ['Next workspace']='CTRL + right', ['Previous workspace']='CTRL + left',
    ['Spotlight']='SUPER + SPACE', ['Clipboard history']='SUPER + SHIFT + V',
    ['Toggle dock']='CTRL + SHIFT + SUPER + D',
    ['Emoji picker']='CTRL + SUPER + SPACE',
    ['Lock screen']='CTRL + SUPER + Q', ['Default browser']='SUPER + ALT + B',
    ['Open shell settings']='CTRL + SUPER + comma',
    ['Control center']='CTRL + SUPER + C', ['Toggle bar']='CTRL + SUPER + B',
    ['Toggle infinite desktop']='CTRL + SUPER + I',
    ['Toggle float / canvas focus mode']='CTRL + SUPER + T',
    ['Toggle pin']='CTRL + SUPER + Z',
    ['Focus window left / pan by mode']='CTRL + ALT + SUPER + left',
    ['Focus window right / pan by mode']='CTRL + ALT + SUPER + right',
    ['Focus window up / pan by mode']='CTRL + ALT + SUPER + up',
    ['Focus window down / pan by mode']='CTRL + ALT + SUPER + down',
    ['Toggle scratchpad (special workspace)']='CTRL + SUPER + S',
    ['Toggle stream scratchpad (top slide)']='CTRL + SUPER + W',
    ['Toggle right scratchpad (slide from right)']='CTRL + SUPER + D',
    ['Toggle left scratchpad (slide from left)']='CTRL + SUPER + A',
    ['Move window to right scratchpad']='ALT + SUPER + D',
    ['Move window to left scratchpad']='ALT + SUPER + A',
    ['Move window to stream scratchpad']='ALT + SUPER + W',
    ['Stream: show special workspaces']='CTRL + SHIFT + SUPER + S',
    ['Notification center']='CTRL + SUPER + N',
    ['Toggle night light']='CTRL + SHIFT + SUPER + N', ['Toggle dark mode']='CTRL + SUPER + M',
    ['Screenshot menu (freeze, select: Copy/Save/Editor/OCR/Lens)']='SUPER + SHIFT + S',
    ['Turn off monitors']='CTRL + ALT + SUPER + M',
    ['Center active window']='CTRL + SUPER + R',
    ['Zoom in']='CTRL + SUPER + equal', ['Zoom out']='CTRL + SUPER + minus',
    ['Reset cursor zoom']='CTRL + SUPER + 0', ['Reset canvas zoom']='CTRL + SHIFT + SUPER + 0',
    ['Scrolling: widen column']='CTRL + SHIFT + SUPER + equal',
    ['Scrolling: narrow column']='CTRL + SHIFT + SUPER + minus',
    ['Move window left']='CTRL + SHIFT + SUPER + left',
    ['Move window right']='CTRL + SHIFT + SUPER + right',
    ['Move window up']='CTRL + SHIFT + SUPER + up',
    ['Move window down']='CTRL + SHIFT + SUPER + down',
    ['GPU Screen Recorder: save replay clip']='CTRL + ALT + SUPER + C',
    ['GPU Screen Recorder: start/stop recording']='CTRL + ALT + SUPER + R',
    ['Recognize music']='CTRL + ALT + SUPER + F',
    ['Shell profiles']='CTRL + ALT + SUPER + P',
    ['Show keys']='CTRL + SUPER + slash',
    ['Toggle window borders']='CTRL + SUPER + Y',
    ['Color picker']='CTRL + SUPER + U',
}
for i=1,9 do
    M.defaults['Workspace '..i]='SUPER + '..i
    M.defaults['Command '..i]='CTRL + SUPER + '..i
    M.defaults['Move window to workspace '..i]='SHIFT + SUPER + '..i
end

function M.closeWindow(hl)
    local w=hl.get_active_window()
    if not w then return end
    local cls=(w.class or w.initial_class or ''):lower()
    local tabbed=tabbedEditors[cls]
    for _,name in ipairs({'firefox','librewolf','chromium','chrome','brave','vivaldi','microsoft-edge','ardia','org.gnome.nautilus'}) do
        if cls:find(name,1,true) then tabbed=true;break end
    end
    if tabbed then
        hl.dispatch(hl.dsp.send_shortcut({key='w',mods='CTRL'}))
        return
    end
    for _,name in ipairs({'kitty','alacritty','wezterm','foot','gnome.terminal','konsole'}) do
        if cls:find(name,1,true) then
            hl.dispatch(hl.dsp.send_shortcut({key='w',mods='CTRL SHIFT'}))
            return
        end
    end
    hl.dispatch(hl.dsp.window.close({window='address:'..w.address}))
end

function M.install(hl, bind, shellBind, rice)
    local state = hl._quickintoshMacState or {origins={}}
    hl._quickintoshMacState = state
    local function clients() return hl.get_windows({mapped=true}) end
    local function active() return hl.get_active_window() end
    local function class(w) return w.class or w.initial_class or w.initialClass or '' end
    local function selector(w) return 'address:'..w.address end
    local function excluded(w)
        return not w or not w.address or class(w)=='' or class(w):match('^org%.quickintosh%.') or class(w)=='quickshell'
    end
    local function hidden(w)
        return w.workspace and tostring(w.workspace.name or ''):match('^special:hidden_')
    end
    function state.restore(address)
        for _,w in ipairs(clients()) do
            if w.address==address then
                if hidden(w) and tostring(w.workspace.name):match('^special:hidden_qimin_') then return end
                if hidden(w) then
                    local previous=state.origins[address]
                    local current=hl.get_active_workspace()
                    local ws=previous and previous.pid==w.pid and previous.workspace or (current and current.id or 1)
                    hl.dispatch(hl.dsp.window.move({workspace=ws,window=selector(w),follow=false}))
                    state.origins[address]=nil
                end
                hl.dispatch(hl.dsp.focus({window=selector(w)}))
                return
            end
        end
    end
    function state.unhide(address)
        local list=clients()
        local target
        for _,w in ipairs(list) do if w.address==address then target=w end end
        if not target then return end
        for _,w in ipairs(list) do
            if class(w)==class(target) and state.origins[w.address] then state.restore(w.address) end
        end
        state.restore(address)
    end
    local function hide(w)
        if excluded(w) or hidden(w) or not w.workspace then return end
        state.origins[w.address]={workspace=w.workspace.id>0 and w.workspace.id or w.workspace.name,pid=w.pid}
        local key=class(w):lower():gsub('[^a-z0-9]','')
        hl.dispatch(hl.dsp.window.move({workspace='special:hidden_'..key,window=selector(w),follow=false}))
    end
    local function eachApp(action, others)
        local w=active()
        if excluded(w) then return end
        for _,c in ipairs(clients()) do
            if not excluded(c) and ((class(c)==class(w)) ~= (others==true)) then action(c) end
        end
    end
    local function close(w) hl.dispatch(hl.dsp.window.close({window=selector(w)})) end
    bind('SUPER + Q',function() local w=active();if w and excluded(w) then hl.dispatch(hl.dsp.window.close({window=selector(w)})) else eachApp(close) end end,{description='Quit application (close its windows)'})
    bind('CTRL + SHIFT + SUPER + W',function() eachApp(close) end,{description='Close all application windows'})
    bind('SUPER + H',function() eachApp(hide) end,{description='Hide application'})
    bind('ALT + SUPER + H',function() eachApp(hide,true) end,{description='Hide other applications'})
    local function minimize(w)
        if w and w.workspace and not w.workspace.special and tostring(w.address):match('^0x%x+$') then
            if hl._quickintoshWM and hl._quickintoshWM.request then hl._quickintoshWM.request(w.address,false)
            else hl.exec_cmd('quickintosh ipc call windowManager minimize '..w.address) end
        end
    end
    bind('SUPER + M',function() minimize(active()) end,{description='Minimize window'})
    bind('ALT + SUPER + M',function() eachApp(minimize) end,{description='Minimize all application windows'})
    local function cycle(direction)
        local w=active();if excluded(w) then return end
        local list={}
        for _,c in ipairs(clients()) do if class(c)==class(w) and not hidden(c) then table.insert(list,c) end end
        table.sort(list,function(a,b)return a.address<b.address end)
        for i,c in ipairs(list) do if c.address==w.address then
            local target=list[(i-1+direction)%#list+1].address
            local wm=hl._quickintoshWM
            if wm and wm.activate then wm.activate(target) else state.restore(target) end
            return
        end end
    end
    -- Physical key above Tab also works when us(intl) emits dead_grave.
    bind('SUPER + code:49',function()cycle(1)end,{description='Next window of application'})
    bind('SHIFT + SUPER + code:49',function()cycle(-1)end,{description='Previous window of application'})
    bind('SUPER + TAB',hl.dsp.global('quickshell:switcher-next'),{description='Next application (Command)'})
    bind('SUPER + SHIFT + TAB',hl.dsp.global('quickshell:switcher-prev'),{description='Previous application (Command)'})
    for _,chord in ipairs({'SUPER + Super_L','SUPER + Super_R','SUPER + SHIFT + Super_L','SUPER + SHIFT + Super_R'}) do
        bind(chord,hl.dsp.global('quickshell:switcher-release'),{release=true,non_consuming=true,transparent=true})
    end
    shellBind('CTRL + SUPER + SHIFT + 3','screenshot-fullscreen',{description='Screenshot display (macOS)'})
    shellBind('CTRL + SUPER + SHIFT + 4','screenshot-region',{description='Screenshot selection (macOS)'})
    shellBind('CTRL + SUPER + SHIFT + 5','screenshot-region',{description='Screenshot and recording controls (macOS)'})
    shellBind('SUPER + SHIFT + Q','session',{description='Log out and session options (confirmation)'})
    bind('ALT + SUPER + Escape',hl.dsp.exec_cmd('quickintosh-activity-monitor'),{description='Force Quit review (Activity Monitor)'})
    local function showDesktop()
        if state.desktop then
            local saved=state.desktop;state.desktop=nil
            for address,pid in pairs(saved) do
                for _,w in ipairs(clients()) do if w.address==address and w.pid==pid then state.restore(address) end end
            end
        else
            state.desktop={}
            local ws=hl.get_active_workspace()
            for _,w in ipairs(clients()) do
                if ws and w.workspace and w.workspace.id==ws.id and not excluded(w) and not hidden(w) then
                    state.desktop[w.address]=w.pid;hide(w)
                end
            end
        end
    end
    bind('F11',showDesktop,{description='Show desktop'})
    bind('SUPER + F3',showDesktop,{description='Show desktop (Command Mission Control)'})
    bind('F3',hl.dsp.global('quickshell:switcher-next'),{description='Application overview (F3)'})
    bind('CTRL + up',hl.dsp.global('quickshell:switcher-next'),{description='Application overview'})
    bind('CTRL + down',function()cycle(1)end,{description='Cycle windows of current application'})
    bind('ALT + SUPER + SPACE',hl.dsp.exec_cmd('rice-file-manager --new-window'),{description='Open Finder window (Command Option Space)'})
    for _,spec in ipairs({{'ALT + XF86AudioRaiseVolume','sound'},{'ALT + XF86AudioLowerVolume','sound'},{'ALT + XF86AudioMute','sound'},{'ALT + XF86MonBrightnessUp','displays'},{'ALT + XF86MonBrightnessDown','displays'}}) do
        bind(spec[1],hl.dsp.exec_cmd('quickintosh ipc call macKeyboard settings '..spec[2]),{description='Settings for '..spec[1]})
    end

    -- Synchronous native forwarding preserves the currently focused surface,
    -- including shell text fields. No process launch, clipboard read or focus change.
    local function forward(key, mods, terminal, finder)
        local w=active()
        local cls=w and class(w):lower() or ''
        if cls=='org.gnome.nautilus' and finder then key,mods=finder[1],finder[2] end
        local isTerminal=cls:match('kitty') or cls:match('alacritty') or cls:match('wezterm') or cls=='foot' or cls:match('gnome%.terminal') or cls:match('konsole')
        if isTerminal then
            if not terminal then return end
            key,mods=terminal[1],terminal[2]
        end
        hl.dispatch(hl.dsp.send_shortcut({key=key,mods=mods}))
    end
    local translations={
        {'C','c','CTRL',{'c','CTRL SHIFT'}},{'V','v','CTRL',{'v','CTRL SHIFT'}},
        {'X','x','CTRL'},{'A','a','CTRL'},{'Z','z','CTRL'},
        -- Never send Ctrl+D (EOF) to a terminal. Finder uses its own file action.
        {'D','d','CTRL',nil,{'d','CTRL ALT SHIFT'}},
        {'F','f','CTRL',{'f','CTRL SHIFT'}},{'G','g','CTRL'},
        {'S','s','CTRL'},{'O','o','CTRL'},{'N','n','CTRL',{'n','CTRL SHIFT'}},
        {'T','t','CTRL',{'t','CTRL SHIFT'}},{'P','p','CTRL'},
        {'L','l','CTRL'},{'R','r','CTRL'},{'B','b','CTRL'},{'I','i','CTRL',nil,{'Return','ALT'}},{'U','u','CTRL'},
        {'equal','equal','CTRL',{'equal','CTRL SHIFT'}},
        {'minus','minus','CTRL',{'minus','CTRL SHIFT'}},{'0','0','CTRL',{'0','CTRL SHIFT'}},
        {'comma','comma','CTRL'},
        {'left','Home',''},{'right','End',''},
        {'up','Home','CTRL',nil,{'Up','ALT'}},{'down','End','CTRL',nil,{'Return',''}},
        {'bracketleft','Left','ALT'},{'bracketright','Right','ALT'},
    }
    for i=1,9 do table.insert(translations,{tostring(i),tostring(i),'CTRL'}) end
    for _,spec in ipairs(translations) do
        bind('SUPER + '..spec[1],function() forward(spec[2],spec[3],spec[4],spec[5]) end,{description='Command '..spec[1]})
    end
    for _,spec in ipairs({{'Z','z','CTRL SHIFT'},{'N','n','CTRL SHIFT'},{'T','t','CTRL SHIFT'},
                          {'P','p','CTRL SHIFT'},
                          {'left','Home','SHIFT'},{'right','End','SHIFT'},{'up','Home','CTRL SHIFT'},{'down','End','CTRL SHIFT'},
                          {'G','g','CTRL SHIFT',nil,{'l','CTRL'}},{'period','h','CTRL',nil,{'h','CTRL'}}}) do
        bind('SHIFT + SUPER + '..spec[1],function()forward(spec[2],spec[3],spec[4],spec[5])end,{description='Shift Command '..spec[1]})
    end
    -- Finder overrides retain its native actions and its existing Quick Look.
    local function finderKey(key,mods)
        local w=active()
        if not w then
            local action=key=='Delete' and 'trash' or key=='space' and 'preview' or nil
            if action then hl.dispatch(hl.dsp.exec_cmd('quickintosh ipc call macKeyboard desktop '..action)) end
            return
        end
        local c=class(w):lower()
        if c=='org.gnome.nautilus' then forward(key,mods) end
    end
    bind('SUPER + BackSpace',function()finderKey('Delete','')end,{description='Finder Move to Trash'})
    bind('SUPER + K',function()forward('k','CTRL',nil,{'l','CTRL'})end,{description='Finder Connect to Server (location)'})
    bind('SUPER + Y',function()finderKey('space','')end,{description='Finder Quick Look'})
    -- Common folders use the user's XDG directory settings.
    for _,spec in ipairs({{'SUPER + SHIFT + H','HOME'},{'SUPER + SHIFT + D','DESKTOP'},{'SUPER + SHIFT + O','DOCUMENTS'},{'ALT + SUPER + L','DOWNLOAD'}}) do
        local dir=spec[2]
        local command=dir=='HOME' and 'rice-file-manager "$HOME"' or 'rice-file-manager "$(xdg-user-dir '..dir..')"'
        bind(spec[1],hl.dsp.exec_cmd(command),{description='Open '..dir..' folder'})
    end
    bind('SUPER + SHIFT + C',hl.dsp.exec_cmd('rice-file-manager computer:///'),{description='Finder Computer'})
    bind('SUPER + SHIFT + K',hl.dsp.exec_cmd('rice-file-manager network:///'),{description='Finder Network'})
end
return M
