"""Keep menubar identity and shortcut dispatch compatible with Hyprland 0.57."""
from pathlib import Path

def update(root):
    root=Path(root)
    for name, owner in [('globalmenu/GlobalMenuService.qml','root'),('activewindows/ActiveWindow.qml','activeWindowText')]:
        p=root/'ui/topbar/menubar'/name
        s=p.read_text()
        old=f'{owner}.currentToplevel ? {owner}.currentToplevel.wayland : null'
        new=f'({{appId:{owner}.currentToplevel?.lastIpcObject?.class || {owner}.currentToplevel?.wayland?.appId || "",title:{owner}.currentToplevel?.lastIpcObject?.title || {owner}.currentToplevel?.wayland?.title || ""}})'
        if old not in s:raise ValueError('Missing menubar identity binding: '+name)
        p.write_text(s.replace(old,new,1))
    p=root/'ui/topbar/menubar/globalmenu/PopupMenu.qml';s=p.read_text()
    s=s.replace('"hyprctl dispatch \\x27" + root.dispatchArg(step.mods, step.key) + "\\x27"','"hyprctl eval \\x27hl.dispatch(" + root.dispatchArg(step.mods, step.key) + ")\\x27"')
    s=s.replace('["hyprctl", "dispatch", root.dispatchArg(modelData.mods, modelData.key)]','["hyprctl", "eval", "hl.dispatch(" + root.dispatchArg(modelData.mods, modelData.key) + ")"]')
    p.write_text(s)
