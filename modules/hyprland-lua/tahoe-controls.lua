-- Server decorations use the plugin release pinned to this compositor ABI.
local M={}
function M.install(hl)
    local configured=false
    hl._quickintoshConfigureControls=function(enabled,dark)
        if not hl.plugin or not hl.plugin.hyprbars then return end
        local options={enabled=enabled}
        if dark~=nil then options.tahoe_dark=dark;options.bar_color=dark and 0xe61d1d1d or 0xe6ececec end
        hl.config({plugin={hyprbars=options}})
        if configured then return end
        configured=true
        hl.config({plugin={hyprbars={bar_height=32,bar_buttons_alignment='left',bar_button_padding=8,bar_padding=12,
            bar_title_enabled=false,bar_part_of_window=true,bar_precedence_over_border=true,bar_blur=true,icon_on_hover=true,
            on_double_click='hyprctl eval \'local w=hl.get_active_window();if w and hl._quickintoshWM then hl._quickintoshWM.zoom(w.address,false) end\''}}})
        for _,button in ipairs({
            {'close',0xffff5f57,'quickintosh ipc call windowManager close @WINDOW@'},
            {'minimize',0xfffebc2e,'quickintosh ipc call windowManager minimize @WINDOW@'},
            {'maximize',0xff28c840,'quickintosh ipc call windowManager zoom @WINDOW@'},
        }) do
            hl.plugin.hyprbars.add_button({bg_color=button[2],fg_color=0xff000000,size=13,icon=button[1],action=button[3]})
        end
    end
    local config=os.getenv('XDG_CONFIG_HOME') or os.getenv('HOME')..'/.config'
    local file=io.open(config..'/quickintosh/core/window-buttons','r')
    local enabled=true
    if file then enabled=file:read('*a'):match('^%s*(.-)%s*$')~='false';file:close() end
    hl._quickintoshConfigureControls(enabled,true)
end
return M
