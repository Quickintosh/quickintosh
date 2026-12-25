-- What a user may put in ~/.config/quickintosh/local.lua:
-- Quit closes only the focused Kitty window. Other applications still quit completely.
local state = hl._quickintoshMacState
local quit = state and state.quit
if quit then
    function state.quit()
        local w = hl.get_active_window()
        if w and w.class == "kitty" then
            hl.dispatch(hl.dsp.window.close({window = "address:" .. w.address}))
        else
            quit()
        end
    end
end
