from pathlib import Path
import json
import sys
import session_ui

root = Path(sys.argv[1])
here = Path(__file__).parent
(root/'tahoedock/games.py').write_text((here/'library/games.py').read_text().replace('@gio@',sys.argv[3]))
(root/'Gaming.qml').write_text((here/'Gaming.qml').read_text().replace('@python@',sys.argv[2]))
path = root/'shell.qml'
text = path.read_text()
anchor = 'function gameMode(): void'
assert text.count(anchor)==1
path.write_text(text.replace(anchor,'''function gaming(): void { Controllers.openQuickGaming() }
        function controllers(): void { Controllers.open("controllers") }
        function gamingOverlay(): void { Controllers.open("overlay") }
        '''+anchor).replace('id: appRoot','''id: appRoot
    Gaming { active: appRoot.interfaceShown; locked: lockScreen.locked; onRequestPanel: name => { if(name==="notifications") appRoot.notifCenterOpened=true } }
    Connections {
        target: Controllers
        function onPageChanged() { if (Controllers.page) appRoot.ccOpened = false }
    }''',1))
path = root/'settingsapp/SettingsContent.qml'
text = path.read_text()
anchor = "result.push(card('Game Mode',"
assert anchor in text
text = text.replace(anchor, """result.push(card('QuickGaming',[button('Game library','Open','gaming'),button('Game Controllers','Manage','controllers'),button('Gaming Overlay','Open','gamingOverlay')]))
   result.push(card('Game Mode',""")
anchor = "if(name==='game-mode'){SettingsState.change("
assert text.count(anchor)==1
path.write_text(text.replace(anchor,"""if(['gaming','controllers','gamingOverlay'].includes(name)){SettingsState.open(['quickintosh','ipc','call','rice',name]);return}
  """+anchor,1))
session_ui.install(root)
for index, lang in enumerate(['en','pt_BR','es']):
    path = root/f'assets/i18n/{lang}.json'
    catalog = json.loads(path.read_text())
    for line in (here/'translations.txt').read_text().splitlines():
        parts = line.split('|')
        if index==0:
            catalog.setdefault(parts[0],parts[0])
        else:
            catalog[parts[0]] = parts[index]
    path.write_text(json.dumps(catalog,ensure_ascii=False,indent=1)+'\n')
with (root/'qmldir').open('a') as file:
    file.write('\nGaming Gaming.qml\nsingleton GameMotion GameMotion.qml\nsingleton GameImages GameImages.qml\nsingleton GamePresentation GamePresentation.qml\n')
for name in ('GameMotion.qml', 'GameImages.qml', 'GamePresentation.qml'):
    (root/name).write_text((here/name).read_text())
for component in ('GamingWindow', 'GameIntro', 'GameSheet', 'GameSceneBackground', 'GameAtmosphere', 'GameCover', 'GameMediaHome', 'GameMusicTabs', 'GameSplitList', 'GameCollection', 'GameEqualizer', 'GameIdentity', 'GamePortraits', 'GameDownloads', 'GameTransferList', 'GameTransferGraph', 'GameTransferDetail', 'GameSourcePreview', 'GameShortcuts', 'GameDecision', 'GameSafeArea', 'GameDisplay', 'GameSettingsPages', 'GameSettingsArt', 'GamePads', 'GamePadLobby', 'GamePadPairing', 'GamePadModels', 'GamePadMap', 'GamePadGlyph', 'GamePadTuning', 'GamePadGraph', 'GamePadHardware', 'GamePadTrace', 'GamePadNavigation', 'GamePadDiagnostics', 'GamePadProfiles', 'GamePadSetup', 'GamePadRow', 'GameStripEditor', 'GameSymbol', 'GameAvatar', 'GameSettings', 'GameCommunity', 'GameSocial', 'GameSocialPages', 'GameSocialBoard', 'GameChat', 'GameCommerce', 'GameCloud', 'GameStreamFocus', 'GameShop', 'GameShopHero', 'GameShopPages', 'GameTextEntry', 'GameCenter', 'GameControlSheet', 'GameConnections', 'GameCapture', 'GameCaptureIndicator', 'GameCaptureMenu', 'GameReplay', 'GameClipShelf', 'GameClipPrompt', 'GameTrim', 'GameClipViewer', 'GameRunning', 'GameRunningSheet', 'GameSession', 'GameActivation', 'GameStatusNotice', 'GameWindows', 'GameSwitch', 'GameRoute', 'GameBrand', 'GameGlass', 'GamePlayButton', 'GameOrganizer', 'GameLibraryHeading', 'GameHeader', 'GameLaunchScene', 'GameOpening', 'GamePreferences', 'GameMedia', 'GamePreview', 'GameBackdrop', 'GameArt', 'GameHero', 'GameOptionButton', 'GameField', 'GameTextArea', 'GameLaunchEntries', 'GameProton', 'GameFrameBudget', 'GameRunOptions', 'GameArtwork', 'GameGallery', 'GameEditor', 'GameLibrary', 'GameLibraryEmpty', 'GameApplicationPicker', 'GamePanelButton', 'GamePanelText', 'GamePager', 'GameNotice', 'GameMusic', 'GameTransport', 'GameNowOverlay', 'GameAudio', 'GameMusicHub', 'GameMusicPages', 'GameMusicNow', 'GameInbox', 'GameMessageIcon', 'GameOverlay'):
    source = {'GameSceneBackground': here/'views/Cinema.qml',
              'GameAtmosphere': here/'views/Atmosphere.qml'}.get(component, here/(component+'.qml'))
    (root/(component+'.qml')).write_text(source.read_text().replace('@python@',sys.argv[2]))
    with (root/'qmldir').open('a') as file:
        file.write(f'{component} {component}.qml\n')
for module in ("editor", "providers", "stores", "runner", "proton", "play", "gaming_session", "game_identity", "game_network", "game_capture", "video_store", "game_contacts", "game_records", "game_social", "music_library", "music_player", "music_mpris", "game_shop", "game_sources", "game_transfers", "cloud_catalog", "cloud_gfn", "game_cloud", "media_store", "game_media", "game_tv"):
    (root/f'tahoedock/{module}.py').write_text((here/f'library/{module}.py').read_text().replace('@toxcore@',sys.argv[4]).replace('@gio@',sys.argv[3]))
