"""Compare local review images with screenshots from successful private runs.

The three vertical regions separate navigation, the page, and the prompts.
Pixel differences are evidence to inspect, never an automatic sign-off.
No example art, user data or snapshots are fetched or checked into the tree.
"""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

PAD_MAP = {
    "padXbox": "Xbox", "pad360": "360", "padXboxOne": "One", "padElite": "Elite",
    "padSense": "Dual", "padEdge": "Edge", "padPS4": "PS4", "padPS3": "PS3",
    "padSwitch": "Layout_switch", "padSwitch2": "Layout_switch2", "padL": "Layout_joyLeft",
    "padR": "Layout_joyRight", "padJoy": "Layout_joyPair", "padSteam": "Layout_steam",
    "padF310": "Layout_f310", "padRetro": "Layout_pro2", "padUltimate": "Layout_ultimate2",
    "padG7": "Layout_gameSirG7", "padCube": "Layout_gamecube", "padAccess": "Layout_access",
    "padAdaptive": "Layout_adaptive", "padArcade": "Layout_arcade", "padWheel": "Layout_wheel",
    "padStick": "Layout_joystick",
}
PAGES = {
    "displays":{"monitors":"prefOutputs","resolution":"prefResolution","keepDisplay":"prefPreviewMode"},
    "consoleAccess":{"safeArea":"prefFrame","buttonStyle":"prefStyles","keyboardOptions":"prefTyping","language":"prefRegion"},
    "connections":{"wifi":"radioOpen","wifiDetails":"radioInfo","forgetNetwork":"radioForget","wifiName":"radioHidden",
                   "wifiPassword":"radioPassword","wifiFailed":"radioRejected","bluetooth":"blueOpen","btDevice":"blueAudio","btPair":"blueWarn",
                   "forgetDevice":"blueForget"},
    "consolePrefs":{"settings":"quickSettings","settingsSearch":"prefSearch","display":"prefDisplay",
                    "appearance":"prefVisual","accessibility":"prefAccess","connectivity":"prefNetwork",
                    "notificationOptions":"prefNotices","microphone":"prefInput","systemAudio":"prefSound","services":"prefHealth",
                    "librarySettings":"prefLibrary","events":"prefEvents","people":"prefPeople","system":"prefSystem"},
    "collections": {"collections":"groupMenu", "newCollection":"groupName", "collection":"groupOne"},
    "mediaApps":{"mediaApps":"selectMedia"},
    "editorSafety":{"editTitle":"safetyTitle","pickApp":"tuneApps"},
    "runtimes":{"runnerUnavailable":"tuneMissingProton","protonDownload":"tuneGEList","protonFailed":"tuneGEFail","protonInstalling":"tuneGERetry",
                "protonReady":"tuneGEReady","protonVersions":"tuneGESelected"},
    "settingsGame":{"arguments":"tuneArgsKept","editArgument":"tuneArgEdit","environment":"tuneEnvAdded","editEnvironment":"tuneEnvEdit",
                    "gameOptions":"deskInfo","gameInfo":"tuneInfo","launchOptions":"tuneLaunch",
                    "padOutput":"tuneOutput","bindingType":"tuneTypes","keyBinding":"tuneRecord","keyDetected":"tuneReadKeys","gameControls":"tuneControls","compatibility":"appProton","gamePerformance":"appPerformance",
                    "runnerChoice":"tuneRunners","wineOptions":"appWine","winePrefix":"tunePrefix","protonVersions":"tuneVersions",
                    "protonAdvanced":"tuneAdvanced","gamescope":"appScaling",
                    "artwork":"appArtwork","newGame":"appAdd"},
    "emptyLibrary":{"welcomeLibrary":"navWelcome"},
    "emptyFavorites":{"noFavorites":"navEmptyFavorites"},
    "libraryError":{"libraryError":"navLoadError"},
    "navigation": {"quickHome": "navHome", "library": "navLibrary", "organize": "navOrganizer", "filter":"navFilter", "libraryView":"navView",
                   "favorites":"navStarred","searchGames":"navFind","noResults":"navNoResults"},
    "consoleGallery": {ref: "studio"+step for ref, step in PAD_MAP.items()},
    "padLinks":{"padIdentify":"joinIdentify","noPads":"joinEmpty","pairPad":"joinRoot","pairHelp":"joinHelp",
                "foundPads":"joinSearch","padConnected":"joinDevice","padDisconnect":"joinDetach"},
    "players": {"controllers": "deckOpen", "padOrder": "deckOrder", "padDriver": "deckDriver",
                "padSwap":"deckSwap","padTransfer":"deckTransfer","padModels":"deckModels",
                "padModels-second":"deckModelsNext","padModels-last":"deckModelsLast",
                "padDetail": "deckDetails", "remap":"deckEdit", "gesture":"deckGesture", "padGeneral": "deckGeneral", "padRename":"deckRename", "padSticks": "deckAxis",
                "padVibration": "deckFeedback", "padSetup1": "deckSetup", "padSetup2": "deckFormat",
                "padProfiles": "deckProfiles"},
    "padProfiles":{"padCreate":"presetType","padProfiles":"presetList","padProfile":"presetDetail",
                   "profileRules":"presetRules","profileRule":"presetPick","padExport":"presetExport",
                   "padImport":"presetReview","padImportError":"presetInvalid","padDelete":"presetDelete","padReset":"presetReset"},
    "padNavigation":{"padNavigation":"steerOpen","keyboardOptions":"steerKeyboard",
                     "buttonStyle":"steerStyle","repeatKeys":"steerRepeat","oneHand":"steerHand","holdSettings":"steerGestures",
                     "padRecovery":"steerRecovery"},
    "padDiagnostics":{"padDiagnostic":"padUiReport","padHardware":"diagHardware","padCapabilities":"diagCaps",
                      "padLive":"diagLive","padRouting":"diagRoute","padConflict":"diagConflict","padPermissions":"diagPermissions","padEvents":"diagHistory","padReport":"diagReport"},
    "padSensors":{"padMotion":"sensorLive","padGyro":"sensorCursor","padSensors":"sensorData",
                  "gyroCalibrate":"sensorBias","padTouch":"sensorTouch","touchGestures":"sensorGestures","padLight":"sensorModels","padColor":"sensorPalette"},
    "padTuning":{"leftAxis":"axisLeft","deadzones":"axisZones","axisCurve":"axisPoint",
                 "padTriggers":"axisTriggers","triggerLeft":"axisLT","drift":"axisOffset",
                 "circularity":"axisTrace","axisCompare":"axisLive","calibCenter":"axisRestCal",
                 "calibRange":"axisStops","calibDone":"axisAll","rumbleTest":"axisMotorList"},
    "padConsole": {"combo":"padUiChord","layerSettings":"padUiLayerReady","padAction": "padUiBind", "remapTest":"padUiPreview","remapReverted":"padUiExpired", "padDiagnostic": "padUiReport",
                   "padSetup3": "padUiTest", "padSetup4":"padUiSticks","padSetup5":"padUiTriggers","padSetup6":"padUiFeedback",
                   "padSetup7":"padUiPreset","padSetup8":"padUiDesktop","padSetupExit":"padUiExit","padSetup9": "padUiReview"},
    "player": {"center": "musicPanelScene", "customStrip": "stripPreview", "player": "playerScene",
               "queue": "queueScene"},
    "panelkeys": {"center-white": "musicPanelWhite"},
    "inbox": {"inbox": "mailBatch"},
    "store": {"shop": "shopOpen", "sources": "shopSources", "downloads": "shopDL",
              "downloadReady":"shopReady","queueEmpty":"shopDL","sourceURL":"shopSourceKeys","sourcePreview":"shopPreview","origin":"shopOrigin"},
    "shopFilters": {"originPriority":"shopTransferRanks","storeFilters":"shopTransferFilters","wishlist":"shopTransferWishes","source":"shopTransferEdition"},
    "queueGallery": {"sourceDetails":"shopTransferManage","downloadInfo":"shopTransferDetail","pausedJob":"shopTransferPause","cancelDownload":"shopTransferAsk",
                     "downloads":"shopTransferList","downloadOrder":"shopTransferPriority","downloadManage":"shopTransferOptions",
                     "addTransfer":"shopTransferAdd","storage":"shopTransferSpace","sources":"shopTransferSources",
                     "schedule":"shopTransferSchedule","storeAccount":"shopTransferAccounts","queueHistory":"shopTransferHistory"},
    "queueGame":{"inGameDownloads":"shopTransferOverlay"},
    "audio": {"musicBrowse": "albumHearing", "songActions":"albumSong","musicImports":"albumImport","trackSettings":"albumEffects","customEq":"albumEQ", "song": "albumNow", "lyrics": "albumLyrics"},
    "listening": {"musicShelf":"tuneCollection","musicHistory":"tuneHistory","playlist":"tunePlaylist","playlistOrder":"tuneMoved","musicBrowse":"tuneBrowse","song":"tunePlaying","lyrics":"tuneLyrics","lyricsMissing":"tuneMissing"},
    "profile": {"social": "socialHome", "nameEntry":"socialName", "profile": "socialMe","profileEdit":"socialProfile","profileAvatars":"socialPhotoMenu","profileArt":"socialWallpaper","profileRemove":"socialCancelDelete","privacy":"socialPrivacy","selectProfile":"socialNew","awards": "socialAwards"},
    "chat": {"friends": "socialContacts","chatWrite":"socialDraft", "messages":"socialConversations","chat":"socialChat","quickReply":"socialQuick"},
    "socialGallery": {"social":"boardHome","friends":"boardFriends","messages":"boardSelect","chat":"boardChat","friendCard":"boardContact","profile":"boardRecent"},
    "capture": {"capture":"videoMenu", "replayEnable":"videoEnable", "replayDuration":"videoDuration",
                "captureOptions":"videoOptions", "captureDest":"videoDestination", "recordStarted":"videoStarted", "captureAudio":"videoAudio", "captureVideo":"videoQuality",
                "recordStop":"videoStop", "recordPaused":"videoPaused", "clipSaved":"videoSaved"},
    "clips": {"clips":"clipsBrowse", "trim":"clipsMove", "trimReview":"clipsReview", "clipName":"clipsName",
              "deleteCapture":"clipsTrash", "exportClip":"clipsExport"},
    "cards":{"anotherGame-multi":"cardAsk","openGames-multi":"cardBrowse","openGames-second":"cardOther"},
    "awards":{"trophy":"awardLive"},
    "switch": {"quickHome-running":"attachLibrary","openGames-multi": "twoList", "quickHome-multi": "twoHeader", "anotherGame-running":"anotherGame",
               "anotherGame-allow":"twoAllow","resumeHome":"twoView","openGames-second":"twoNext","closeGame-multi":"twoConfirm"},
    "video": {"opening": "launchScene","startDelay": "launchDelay"},
    "library": {"startError": "launchFailed"},
}


def stats(image):
    diff = ImageStat.Stat(image)
    return {"mae_rgb": round(sum(diff.mean)/3, 3),
            "pixels_over_24": round(sum(image.convert("L").histogram()[25:])/(image.width*image.height), 6)}


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(source, shot, destination):
    with Image.open(source) as a, Image.open(shot) as b:
        original = a.convert("RGB")
        actual = b.convert("RGB")
    result = {"model": source.name, "shot": shot.name,
              "model_sha256": fingerprint(source), "shot_sha256": fingerprint(shot),
              "model_size": original.size, "native_size": actual.size}
    if original.size == actual.size:
        diff = ImageChops.difference(original, actual)
        result["exact"] = diff.getbbox() is None
        result["full"] = stats(diff)
        for name, top, bottom in (("header", 0, .13), ("body", .13, .88), ("footer", .88, 1)):
            result[name] = stats(diff.crop((0, round(diff.height*top), diff.width, round(diff.height*bottom))))
        diff.point(lambda v: min(255, v*3)).save(destination.with_name(destination.stem+"-diff.png"))
    else:
        result["exact"] = False
        result["size_mismatch"] = True
    original.thumbnail((1120, 675))
    actual.thumbnail((1120, 675))
    gap = 6
    row = Image.new("RGB", (original.width+actual.width+gap, max(original.height, actual.height)), "#121621")
    row.paste(original, (0, 0))
    row.paste(actual, (original.width+gap, 0))
    row.save(destination, quality=95, subsampling=0)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("runs", type=Path, nargs="+")
    parser.add_argument("--require", nargs="+", help="Fail when any of these reference pages is unavailable")
    args = parser.parse_args()
    args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = {"order": ["model", "native"], "difference_scale": 3, "pages": {}, "unavailable": []}
    candidates = {}
    for run in args.runs:
        data = json.loads((run/"results.json").read_text())
        for case in data["cases"]:
            route = case["name"]
            if route not in PAGES:
                continue
            for name, step in PAGES[route].items():
                shot = run/route/(step+".png")
                model = args.models/(name+".jpg")
                if not case["ok"] or step not in case["steps"] or not shot.is_file() or not model.is_file():
                    report["unavailable"].append([run.name, route, step, name])
                    continue
                # A later accessibility run may have a different viewport.
                # Prefer a comparable pair, then respect the caller's order.
                with Image.open(model) as a, Image.open(shot) as b:
                    matched_size = a.size == b.size
                if name not in candidates or matched_size or not candidates[name][0]:
                    candidates[name] = (matched_size, model, shot, run, route, data)
    for name, (_, model, shot, run, route, data) in candidates.items():
        result = compare(model, shot, args.out/(name+".jpg"))
        result["case"] = route
        result["run"] = run.name
        result["source"] = data.get("source")
        result["settings"] = {k: data.get(k) for k in
                              ("language", "theme", "scale", "font", "renderer", "solid", "contrast")}
        report["pages"][name] = result
    pages = report["pages"]
    report["without_comparison"] = sorted(p.stem for p in args.models.glob("*.jpg") if p.stem not in pages)
    (args.out/"report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False)+"\n")
    print(f"{len(pages)} comparisons, {sum(x['exact'] for x in pages.values())} pixel-identical pairs")
    print(f"{len(report['without_comparison'])} references without a paired screenshot in these runs")
    if not pages:
        parser.error("No comparable screenshots from successful cases")
    missing = set(args.require or []) - pages.keys()
    if missing:
        parser.error("Missing required comparisons: "+", ".join(sorted(missing)))


if __name__ == "__main__":
    main()
