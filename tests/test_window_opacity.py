"""Exercise the production Lua policy without changing the running compositor."""
from pathlib import Path
import subprocess
import tempfile
import unittest


class WindowOpacity(unittest.TestCase):
    def test_persistence_and_scope(self):
        source = (Path(__file__).resolve().parents[1] /
                  'modules/hyprland-lua/hyprland.lua').read_text()
        policy = source[source.index('local opaqueClassesFile'):source.index('local function readModeFile')]
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(['lua', '-'], cwd=directory, check=True, input='''
local workspaceStateDir = '.'
local shellActions = {['switcher-next']=true}
local active = 'ardia'
local updates = {}
local hl = {
    get_active_window = function() return {class=active,address='1'} end,
    get_windows = function() return {{class=active,address='1'}, {class=active,address='2'}} end,
    dsp = {window={set_prop=function(v) return v end}},
    dispatch = function(v) updates[v.window] = v.value end,
}
''' + policy + '''
for _, class in ipairs({'ardia','discord-ptb','Discord','com.rtosta.zapzap','org.chromium.Chromium'}) do
    assert(wantsOpaque(class))
end
for _, class in ipairs({'kitty','org.gnome.Nautilus','org.quickintosh.Settings','other'}) do
    assert(not wantsOpaque(class))
end
local function toggle(value)
    local ok, result = pcall(INFINITE_OPACITY.toggle)
    assert(not ok and result:find('INFINITE_OPACITY'))
    refreshState()
    assert((wantsOpaque(active) and 1 or 0) == value)
    assert(updates['address:1'] == value and updates['address:2'] == value)
end
toggle(0)
toggle(1)
active = 'kitty'
toggle(1)
toggle(0)
shellActions = {}
assert(not wantsOpaque('discord'))
''', text=True)


if __name__ == '__main__':
    unittest.main()
