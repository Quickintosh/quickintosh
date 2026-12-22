"""Assign Menu Bar artwork by setting, independently of row order and locale."""
import re

# Match the control's value binding, never a dependency in enabled or visible.
BINDINGS = {
    'workspaceNumbers': 'keyboard',
    'workspaceCustomColor': 'app-icons',
    'showBluetooth': 'bluetooth',
    'showWifi': 'wifi',
    'showEthernet': 'ethernet',
    'brightnessVisible': 'displays',
    'volumeVisible': 'sound',
    'showSystemTray': 'tray',
    'trayOnArrowOnly': 'reveal-tray',
    'showControlCenter': 'controlcenter',
    'showAI': 'siri',
    'weatherVisible': 'weather',
    'showSpotlight': 'spotlight',
    'clockVisible': 'clock',
    'clockTextVisible': 'calendar',
    'clockBadgeVisible': 'notifications',
    'batteryVisible': 'battery',
    'batteryTextVisible': 'battery-text',
    'batteryIconVisible': 'battery-icon',
    'backgroundEnabled': 'background',
    'liquidGlassEnabled': 'desktop',
    'backgroundColor': 'bg-color',
    'backgroundOpacity': 'opacity',
    'roundMenuBackground': 'corners',
    'menuCornerRadius': 'radius',
    'blurEnabled': 'blur',
    'foregroundColor': 'fg-color',
    'logoVisible': 'logo-visible',
}
SPECIAL = {
    'checked: MenuBarMetrics.islandInUse': 'island',
    'modes.indexOf(ShellConfig.options.topbar.workspaceColorMode)': 'wallpaper',
    'checked: MenuBarMetrics.showWorkspaceManager': 'workspace-manager',
    'MenuBarMetrics.hideModes.indexOf': 'hide-bar',
    "inputOverrides['native-glass:menubar:blur_strength']": 'strength',
    'indexOf(ShellConfig.options.topbar.foregroundMode)': 'appearance',
    "root.navigate('desktop')": 'logo-select',
}
ROW = re.compile(r'\b(SettingsRow|ConfigSwitch|ConfigSlider|ColorSetting|SettingsFormRow)\s*\{')
VALUE = re.compile(r'\b(?:checked|value)\s*:\s*ShellConfig\.options\.(?:topbar|edges)\.(\w+)')


def decorate_menu(text):
    rows = list(ROW.finditer(text))
    seen = set()
    result = []
    offset = 0
    for index, row in enumerate(rows):
        end = rows[index + 1].start() if index + 1 < len(rows) else len(text)
        body = text[row.end():end]
        binding = VALUE.search(body)
        icon = (BINDINGS.get(binding[1]) if binding else
                next((name for marker, name in SPECIAL.items() if marker in body), None))
        if not icon or icon in seen:
            raise ValueError(f'Unknown or duplicate Menu Bar icon {icon!r} for {body[:120]}')
        seen.add(icon)
        result.append(text[offset:row.end()])
        path = f'../settings-png/{icon}.png'
        if row[1] == 'SettingsFormRow':
            result.append('\n            SettingsSidebarIcon{Layout.preferredWidth:22;Layout.preferredHeight:22;'
                          'source:Quickshell.shellDir+"/assets/icons/settings/' + path + '"}')
        else:
            result.append(f' routeIcon:"{path}";')
        offset = row.end()
    result.append(text[offset:])
    missing = (set(BINDINGS.values()) | set(SPECIAL.values())) - seen
    if missing:
        raise ValueError(f'Missing Menu Bar controls: {sorted(missing)}')
    return ''.join(result), seen
