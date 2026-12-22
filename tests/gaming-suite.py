"""Repeat private native QuickGaming scenarios, independently and one at a time."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

SCRIPT = Path(__file__).resolve().with_name("gaming-headless.sh")
# Explicit sequences keep controller tests reproducible without user data, a
# production session, real accounts, proprietary images, or remote downloads.
ROUTES = {
    "product":"quickGuide navHome navHub navHubMusic navHubEdit navHubTheme navHubSave navHubDiscard navHubReset navHubPick navHubPhoto navHubWidgets navHubCustom navHubMovie navHubStop navHubBack navLibrary navShop navProduct navProductAbout navProductRead navProductClose navProductReviews navProductAwards navProductDlc navProductFriends navProductRelated navProductBack navBackLibrary navBackHome quickSettings quickExit quickDesktop",
    "crossbar":"quickGuide navHome navLibrary navShop navStoreUp navStoreDown navMedia navMediaUp navMediaDown navSocial navSocialUp navSocialDown navProfileLeft navAddRight navDirectoryBack navSettings navFirst quickSettings quickExit quickDesktop",
    "topbar":"quickGuide navHome navPlay navMore navTop navSearchIcon navTopBack navTopLibrary navTopFilter navTopGrid navTopReturn quickSettings quickExit quickDesktop",
    "welcome": "quickGuide firstPlayer firstName firstAvatar firstSelect firstHome firstCancel firstLeave quickGuide returningPlayer firstHome",
    "controls": "",
    "visibility": ("quickGuide navLibrary navOrganizer groupOptions groupHide groupHiddenOnly groupRestore groupListCheck "
                   "groupEnd quickSettings quickExit quickDesktop"),
    "collections": ("quickGuide navLibrary navOrganizer groupMenu groupName groupCreated groupOne groupGames "
                    "groupAdd groupRemove groupDetails groupRename groupChanged groupList groupView groupHidden groupBack "
                    "groupReset groupManage groupConfirm groupCancel groupDelete groupEnd quickSettings quickExit quickDesktop"),
    "runtimes": ("shortcuts quickGuide tuneMissingProton tuneFixProton tuneVersions tuneAuto tuneGE tuneGEList tuneGEStart tuneGECancel "
                 "tuneGEFail tuneGERetry tuneGEReady tuneGEUse tuneGESelected safetyExit safetyDiscard quickSettings quickExit quickDesktop"),
    "settingsGame": ("shortcuts quickGuide deskInfo tuneInfo tuneGalleryBack tuneLaunch tuneArguments tuneArgText tuneArgsFilled tuneArgsKept "
                     "tuneArgEdit tuneArgChanged tuneArgSort tuneArgCancel tuneArgSort tuneArgDone tuneArgAdd tuneArgRemove tuneArgsClose "
                     "tuneEnv tuneVariables tuneVariableValue tuneEnvAdded tuneEnvEdit tuneEnvKept tuneCustomName tuneInvalidName tuneCustomValue tuneCustomSaved tuneEnvBulk tuneEnvInvalid tuneEnvEmpty tuneEnvClear tuneEnvRestore tuneEnvClose "
                     "tuneControls tuneChooseProfile tuneProfiles tuneProfileBack tuneUseProfile tuneOutput tuneCheck tuneManaged tuneMapping tuneInputs tuneOrigin tuneTypes tuneKeys tuneModifier tuneTargets tuneAssigned tuneRecord tuneRejectKeys tuneReadKeys tuneCancelKeys tuneReadAgain tuneCommitKeys tuneRestoreKey tuneMapped tuneClearQuestion tuneClearCancel tuneReset tuneOriginal tuneRuntime tuneRunners appWine tunePrefix tuneDefaultPath tuneWinePath tuneWineBack appProton tuneVersions tuneAuto tuneAdvanced tuneResetProton tuneAdvBack tuneGE appGE "
                     "tuneGEBack tuneScope tuneScopeOn appScaling appPerformance appArtwork appBanner appSave appVerify tuneMenu tuneClose "
                     "appAdd tuneApps tuneCancel tuneFolders tuneFolderClose tuneProgram tuneFileClose tuneEmptyBack "
                     "quickSettings quickExit quickDesktop"),
    "editorSafety": ("quickGuide deskInfo tuneInfo safetyTitle safetyBlank safetyReject safetyRestore safetyRecovered "
                     "safetyChange safetyExit safetyKeep safetyExit safetyDiscard safetyClean appAdd safetySource "
                     "safetyAccountBack appAdd tuneApps safetySelectApp safetySaveApp safetyAppList "
                     "safetyHome quickSettings quickExit quickDesktop"),
    "emptyLibrary":"quickGuide navWelcome navAddFirst navReturnFirst quickSettings quickExit quickDesktop",
    "emptyFavorites":"quickGuide navLibrary navFilter navEmptyFavorites navExplore navBackHome quickSettings quickExit quickDesktop",
    "libraryError":"quickGuide navLoadError navRetryList navLoadError navDiagnostics navReturnError quickSettings quickExit quickDesktop",
    "keyNavigation": ("quickSearch quickSearchLaunch keyNavMove keyNavShelf keyNavLibrary keyNavMenu keyNavBack keyNavSearch "
                      "keyNavText keyNavErase keyNavReenter keyNavSubmit keyNavClear keyNavStore keyNavMedia keyNavSocial keyNavSettings "
                      "keyNavExit keyNavStay keyNavLeave keyNavConfirm quickDesktop"),
    "navigation": ("quickGuide navHome navKeysBound navKeysClosed navHomeBound navFavorites navRecent navLibrary navOrganizer navView navPosters navFilter navStarred navStarredNext navAll navLocalResults navLocalBack navNoGames navReset navFind navNone navRevise navCancelEdit navNoResults navClear "
                   "navShop navMedia navSocial navBackMedia navBackShop navBackLibrary navBackHome "
                   "navSocialTab navSettings navFirst quickSettings quickExit quickDesktop"),
    "padConsole": ("shortcuts quickGuide quickSettings padUiOpen padUiDevice padUiSetup padUiLayout padUiTest padUiSticks "
                   "padUiTriggers padUiFeedback padUiPreset padUiDesktop padUiReview padUiExit padUiStay padUiSave padUiButtons padUiEdit "
                   "padUiChord padUiLayer padUiModifier padUiLayerReady padUiLayerTest padUiLayerBack padUiNormal padUiBind padUiPreview padUiDiscard padUiBind padUiPreview padUiExpired padUiResume padUiBind padUiPreview padUiKeep padUiMap padUiProfile "
                   "padUiWrite padUiSubmit padUiCreated padUiBack padUiReport pickSave pickKeys pickWrite pickReplace pickBack "
                   "padUiBack padUiHome padUiClose quickExit quickDesktop"),
    "padProfiles": ("shortcuts quickGuide quickSettings padUiOpen padUiDevice presetOpen presetKeys presetType "
                    "presetAdded presetDetail presetUse presetReset presetResetBack presetMenu presetRename presetNamed presetDuplicate presetCopy "
                    "presetList presetRules presetGame presetTarget presetPick presetApply presetClear presetRemove "
                    "presetBack presetExport presetPath presetSave presetImport presetReview presetRefuse "
                    "presetInvalid presetRetry presetAccept presetAddedCopy presetDelete presetCancel presetDeleted "
                    "padUiBack padUiHome padUiClose quickExit quickDesktop"),
    "padNavigation": ("shortcuts quickGuide quickSettings padUiOpen padUiDevice steerOpen steerDesktop steerOff "
                      "steerKeyboard steerLayout steerQwerty steerTest steerWrite steerFinish steerKeysBack "
                      "steerRepeat steerDelay steerRestore steerSpeedBack steerStyle steerXbox steerAuto steerStyleBack "
                      "steerAccess steerGestures steerHand steerHandExit steerReturnAccess steerOne steerModify steerUndo steerMap steerReturn steerHandBack steerAccessBack "
                      "steerRecovery steerCancel steerAgain steerTrial steerDiscard steerRoot padUiBack padUiHome "
                      "padUiClose quickExit quickDesktop"),
    "padDiagnostics": ("shortcuts quickGuide quickSettings padUiOpen padUiDevice padUiReport "
                       "diagHardware diagGuid diagCaps diagLive diagRoute diagConflict diagKeep diagServices diagProbe diagEvents "
                       "diagStart diagHistory diagEnd diagPermissions diagReport diagSave pickKeys pickWrite "
                       "pickReplace pickBack diagRoot padUiBack padUiHome padUiClose quickExit quickDesktop"),
    "padSensors": ("shortcuts quickGuide quickSettings padUiOpen padUiDevice sensorOpen sensorRead sensorLive sensorData "
                   "sensorPlot sensorGyro sensorCursor sensorHold sensorBias sensorMeasure sensorReject sensorRetry "
                   "sensorSamples sensorDone sensorBack sensorTouch sensorSecond sensorPointer sensorGestures sensorMap sensorRoot sensorOff "
                   "sensorDevice sensorLight sensorReturn sensorModels sensorPalette sensorCancel sensorCustom sensorEnd "
                   "padUiHome padUiClose quickExit quickDesktop"),
    "padTuning": ("shortcuts quickGuide quickSettings padUiOpen padUiDevice axisOpen axisLeft axisZones axisInner "
                  "axisLimit axisRadial axisBackLeft axisGain axisCurve axisExponential axisCustom axisPoint axisCurveBack "
                  "axisCompare axisLive axisRest axisBackLeft axisBackRoot axisTriggers axisLT axisLower axisTriggersBack "
                  "axisTriggerStart axisTriggerRange axisTriggerIncomplete axisTriggerReview axisTriggerSave axisToRoot "
                  "axisDrift axisOffset axisCircle axisTrace axisRetry axisDriftBack axisDriftExit axisRestCal "
                  "axisUnstable axisRetryCenter axisStops axisNoApply axisAll axisSaved axisReset axisPreview axisDiscard "
                  "axisFeedback axisMuted axisEnabled axisGlobal axisPower axisHaptic axisMotorList axisPulse axisStop "
                  "axisTriggerPulse axisTriggerStop axisMotorBack padUiBack padUiHome padUiClose quickExit quickDesktop"),
    "padLinks": ("shortcuts quickGuide quickSettings padUiOpen joinIdentify joinClose joinEmpty joinEmptyScan joinCancelScan joinBack joinRoot "
                 "joinHelp joinModels joinXbox joinRootBack joinSearch joinConfirm joinWait joinDevice joinEdit joinGeneral "
                 "joinDetach joinKeep joinDisconnect joinDone joinReturn joinHome padUiClose quickExit quickDesktop"),
    "players": ("shortcuts quickGuide quickSettings deckShow deckOpen deckOrder deckSwap deckSwapStale deckOrderBack deckDriver deckTransfer deckTransferBack deckDriverBack "
                "deckPair deckReturn deckDetails deckButtons deckEdit deckChoose deckCancel deckGesture deckGestureBack deckEditBack deckSense "
                "deckAxis deckFeedback deckProfiles deckDevice deckSetup deckFormat deckDraft deckSetupBack deckDiscard deckSetupClose "
                "deckGeneral deckRename deckRenameBack deckPlayerList deckListBack deckLayout deckModels deckModelsNext deckModelsLast deckModelsCancel deckParent deckHome deckUnplug deckClose quickExit quickDesktop"),
    "guide": "guideIdle guideHold quickSettings quickSystem quickExit quickStay quickExit quickDesktop",
    "search": "quickSearchAlias quickSearch quickSearchLaunch quickSettings quickExit quickDesktop",
    "wizard": "wizardStart wizardLayout wizardKeys wizardPair wizardHat wizardReview wizardTry wizardCancel wizardRetry wizardSave done",
    "raw": "rawStart rawListen rawA rawB rawHat rawAxis rawTrial rawUndo rawReset rawBack done",
    "island": "isle compactPad expandPad collapsePad padPower padCharge padFull priority dashboard done",
    "pairing": "isle pairedPad removedPad reconnectedPad lateRadio quietPad done",
    "banners": "isle compactPad banner360 bannerConnected bannerCharge done",
    "keyboard": "shortcuts library homeCommands righttab gamekeys unicodeKeys keyLocale keyFinish done",
    "profiles": "shortcuts deviceLobby profileEmpty profileDraft profileCreate profileSelect profileUsed profileRule profileApply profileSet profileCopy profileManage profileDelete profileDeleted profileClear profileCleared done",
    "focus": "shortcuts stickLobby stickDevice stickDown stickUp stickSetup stickBack stickDown stickGeneral stickBack stickJump stickScroll stickRoot stickExit stickGuide done",
    "calibration": "shortcuts stickLobby stickDevice stickDown stickGeneral stickBackHeld stickListen stickSample calibrateButtons calibrateIdle calibrateCenter calibrateRange calibrateInspect calibrateStop done",
    "identify": "shortcuts deviceLobby padInspect identifyStart identifyShort identifyStart identifyHold identifyStart identifyDpad listenStart listenHold done",
    "multiplayer": "shortcuts deviceLobby keepButton keepCharge keepHotplug keepOrder dropFocused done",
    "report": "shortcuts deviceLobby padInspect pickSave pickKeys pickWrite pickReplace pickBack done",
    "diagnostics": "shortcuts deviceLobby padInspect padStatus padProbe padRecord padEvents padStop padDenied done",
    "tile": "shortcuts ccTile ccExpanded ccRestored done",
    "accessibility": "shortcuts deviceLobby longNames longAccess padHelp pairHelp padHelpBack done",
    "inspection": "shortcuts deviceLobby padInspect liveAxes liveMapping done",
    "chords": "shortcuts deviceLobby chordAdd chordSave chordHold chordVerify chordCancel done",
    "desktop": "shortcuts guide launchpad finishedSearch radial list desktop cursor edit edited widget child restored power center controls system notifications popover widgets titles application dock dockmenu spotlight done",
    "windows": "shortcuts swindows switcher cancelSwitch windows exitWindows done",
    "center": "quickGuide idleF1 libraryOverlay musicPanel mappedPause mappedResume mappedNext mappedPrevious musicPause musicResume musicNext musicPrevious musicQueue musicExpand musicForward musicRewind musicSeek musicRemove musicJump musicDone inboxPanel inboxOpen inboxDismiss inboxAlert inboxConfirm inboxEmpty centerBack audioList audioChanged overlayBack quickSettings quickExit quickDesktop",
    "panelkeys": "attachLive attachQuiet playCenter musicPanelWhite keysMusic keysPause keysResume keysQueue keysDown keysUp keysNext keysPrevious keysReturn keysHome keysSilence keysLoud keysDismiss keysBack resumeScene attachEnded quickSettings quickExit quickDesktop",
    "displays": ("quickGuide quickSettings prefDisplay prefOutputs prefLeaveOutputs prefResolution prefPreviewMode prefRevert "
                 "prefPreviewIdle prefAutoRevert prefModeBack prefFrequency prefPreviewRate prefConfirmRate prefRateBack prefDisplayHome quickExit quickDesktop"),
    "consoleAccess": ("quickGuide quickSettings prefDisplay prefBounds prefRestartBounds prefFrame prefDontSave prefSaved prefUnscale "
                      "prefVisual prefStyles prefPlayStation prefNintendo prefRestoreStyle prefSystem prefRegion prefTranslate prefLanguageBack "
                      "prefClock prefClockRestore prefTyping prefAlphabet prefChangeOrder prefTypeFlag prefPreviewKeyboard prefCheckKeys prefReturnKeys "
                      "prefRepeatDelete prefRestoreDelete prefSystemReturn quickExit quickDesktop"),
    "connections": ("quickGuide quickSettings prefNetwork radioOpen radioInfo radioAuto radioLimit radioTest radioResume radioBack radioJoin radioConfirm radioPassword "
                    "radioCancel radioAgain radioRejected radioRetry radioSuccess radioVerified "
                    "radioForget radioPreserve radioRemove radioRemoved radioHidden radioHiddenName radioHiddenMode "
                    "radioHiddenCancel radioWarn radioKeep radioReturn blueOpen blueScan blueDevice blueWarn blueCancel bluePair blueConnected blueDisconnect blueDetached blueRejoin blueList "
                    "blueDetails blueAudio blueVoice blueChoose blueSwitched blueForget blueKeep blueRemove blueRemoved blueReturn radioHome quickExit quickDesktop"),
    "consolePrefs": ("shortcuts quickGuide quickSettings prefProfile prefProfileBack prefSearch prefLetters prefSearchResult prefFocus "
                     "prefBackResult prefHome prefStreaming prefStreamingBack prefStreamSearch prefStreamFocus prefStreamRoot prefStreamReturn prefDisplay prefSound prefSoundMute prefMixer prefMixerMute prefMixerLevel prefMixerRestore prefMixerGone prefSoundBack prefInput prefMicMute prefMicGain prefDisplayReturn prefTone prefToneBack "
                     "prefVisual prefAccess prefRepeat prefReturn prefNetwork prefTV prefTVPin prefTVForget prefWifi prefBT prefLibrary prefAccounts prefStorage prefDownloads "
                     "prefEvents prefClips prefDuration prefDurationBack prefCaptureReturn prefNotices prefChange prefPeople prefPrivacy "
                     "prefSystem prefHealth prefSystemBack quickExit quickDesktop"),
    "strip": "quickGuide libraryOverlay stripEnter stripHide stripMove stripCommit stripCancel stripSave stripClose overlayBack libraryOverlay stripVerify stripRestore stripRestored overlayBack quickSettings quickSystem stripConfig stripReturn quickExit quickDesktop",
    "mailfocus": "quickGuide libraryOverlay mailBatch mailSelect mailArrive mailAction mailDuring mailDismiss mailExit mailQuiet mailLoud mailQuick centerBack overlayBack quickSettings quickExit quickDesktop",
    "inbox": "quickGuide libraryOverlay mailBatch mailExpand mailShift mailBack mailNext mailConfirm mailNew mailClear centerBack overlayBack quickSettings quickExit quickDesktop",
    "video": "quickGuide videoFrame videoOff stillArt recordOpening launchScene launchDelay launchReturn quickSettings quickExit quickDesktop",
    "mediaApps": "quickGuide media chooseMedia selectMedia disableMedia enableMedia saveMedia mediaKeep mediaReturn quickSettings quickExit quickDesktop",
    "library": "library waitWrapper waitChoice waitExpired waitReturn launchFailed launchOther launchReview launchBack launchAgain launchDismiss quickSettings quickExit quickDesktop",
    "clips": ("quickGuide clipsMedia clipsBrowse clipsSwitch clipsReturn clipsOptions clipsName clipsRename clipsAgain "
              "clipsTrash clipsCancel clipsClose clipsFilter clipsAll clipsCut clipsMove clipsReview clipsEdit clipsSave clipsDone "
              "clipsExport clipsDirectory clipsExported clipsPlay clipsPaused clipsBack clipsLeave mediaReturn quickSettings quickExit quickDesktop"),
    "recovery": "quickGuide libraryOverlay draftGallery draftPrompt draftSaved draftDiscard draftDone draftBack centerBack overlayBack quickSettings quickExit quickDesktop",
    "guarded": ("attachLive playCenter guardDirect guardIdentity guardShared guardActive guardRelease guardConsent "
                "guardDismiss guardClosed guardRestore attachEnded quickSettings quickExit quickDesktop"),
    "capture": "attachLive playCenter centerTools centerPlayers centerSound centerBack videoMenu videoOptions videoCounter videoQuiet videoQuietOn videoDestination videoPicker videoFolder videoDefault videoAudio videoQuality videoReady videoDuration videoCanceled videoEnable videoPrompt videoEnabled liveMotion videoBuffered videoSaved videoStarted videoRecording videoPaused videoResumed videoStop videoDone videoGallery videoPlay videoQuit attachEnded quickSettings quickExit quickDesktop",
    "recordAudio": ("attachLive playCenter centerTools centerPlayers centerSound centerBack videoMenu videoOptions "
                    "videoDestination videoPicker videoFolder videoAudio videoSoundOn videoRecordReady videoStarted "
                    "videoRecording liveMotion videoStop videoDoneAudio videoQuit attachEnded quickSettings quickExit quickDesktop"),
    "stream": ("guideIdle guideHold cloudVersions streamPick streamQueue streamPlay streamBlocked streamMenu streamTools streamQuality streamStale streamFresh streamToolsBack streamRail streamDrop streamAgain "
               "streamLeft streamShelf streamResume streamReopen streamMenu streamDone quickSettings quickExit quickDesktop"),
    "cloud": ("quickGuide cloudStore cloudStoreChoice cloudStoreReturn cloudVersions cloudRemote cloudDenied cloudSettings cloudVideo cloudRate cloudStats cloudScale cloudOptions cloudFsr cloudVideoBack cloudInput "
              "cloudNetwork cloudServers cloudResult cloudChoose cloudRestoreZone cloudXbox "
              "cloudDisconnect cloudRemoved cloudDevice cloudCancel cloudReturn quickSettings quickExit quickDesktop"),
    "store": "quickGuide shopOpen shopKeys shopSearch shopOptions shopAccounts shopOwned shopSources shopSourceKeys shopSourceCancel shopPreview shopConfirm shopOrigin shopReview shopDL shopPrefs shopRate shopTransfer shopPause shopResume shopComplete shopReady shopExtract shopLinked shopLeave quickSettings quickExit quickDesktop",
    "audio": "quickGuide albumLanding albumOpen albumImport albumTracks albumSong albumLike albumNow albumLyrics albumQueue albumJump albumEffects albumEQ albumGain albumGainReset albumPreset albumPresetSaved albumPaused albumHearing albumReturn albumStop albumRecent albumRecentOpen albumBack quickSettings quickExit quickDesktop",
    "profile": "quickGuide socialHome socialMe socialName socialProfile socialPhotoMenu socialPhotoPicker socialPhoto socialPhotoRemove socialWallpaper socialCustom socialReset socialCancelDelete socialAddress socialPrivacy socialProfiles socialNew socialSwitch socialConsent socialBack socialGame socialSources socialImport socialAwards socialChanged socialRefresh socialPin socialUnwatch socialKeep socialFolder socialBackup socialRestore socialRestored socialData socialRemove socialBack quickSettings quickExit quickDesktop",
    "chat": "quickGuide localReady localLeave socialHome socialFirstCode socialBack socialHome socialConversations socialContacts socialPerson socialChat socialQuick socialEditReply socialSaveReply socialDraft socialQueued socialBack quickSettings quickExit quickDesktop",
    "updates": "quickGuide socialHome socialBatch socialUpdates socialIncoming socialEnd socialClear socialMore socialCleared socialBack quickSettings quickExit quickDesktop",
    "activity": "quickGuide socialHome socialContacts socialBack libraryOverlay feedMessage feedChat feedReturn feedHide feedSnapshot feedArrival feedClear centerBack overlayBack quickSettings quickExit quickDesktop",
    "reopen": "attachLive awardReady attachLeave attachAgain awardReady attachLeave attachAgain awardReady attachLeave attachAgain awardReady attachEnded quickSettings quickExit quickDesktop",
    "awards": "attachLive attachQuiet awardEnable awardLive attachQuiet attachLeave attachAgain attachQuiet awardNoCopy attachEnded awardCopied quickSettings quickExit quickDesktop",
    "time": "attachLive attachQuiet attachLibrary localTime localLeave localHolding localLeave attachResume attachLeave attachAgain attachQuiet attachEnded quickSettings quickExit quickDesktop",
    "cards": ("attachLive attachLibrary anotherGame twoGames twoHeader cardHome cardAsk cardBrowse cardOther cardBack cardAgain "
              "cardDismiss cardReturn twoClose twoAfterClose attachEnded quickSettings quickExit quickDesktop"),
    "switch": "attachLive attachLibrary gameSession gameInbox gameInboxBack gamePanelResume libraryAgain anotherGame twoView twoCancel twoAllow twoGames twoHeader twoList twoNext twoConfirm twoCancelClose twoSwitch twoOther twoClose twoAfterClose attachEnded quickSettings quickExit quickDesktop",
    "closeParked": "attachLive attachLibrary anotherGame twoGames twoHeader twoList twoNext twoConfirm twoBackgroundClosed twoClose twoFinal quickSettings quickExit quickDesktop",
    "background": "deskGame deskApp deskLibrary deskWarning deskResume attachLibrary attachEnded quickSettings quickExit quickDesktop",
    "reenter": "attachLive attachLibrary anotherGame twoGames twoLeave twoRefocus attachAgain twoRecovered twoHeader twoOther twoClose twoAfterClose attachEnded quickSettings quickExit quickDesktop",
    "more": "attachLive attachLeave deskExtra attachAgain deskExtraReady twoHeader attachResume deskExtraGone attachEnded quickSettings quickExit quickDesktop",
    "frames": "timingPad library measure",
    "baseline": "",
    "current": "",
    "connected": "",
}
# A photo pack is optional and is never downloaded by these tests.
PHOTO_ROUTES = {
                "shopFilters": ("quickGuide shopOpen shopTransferList shopTransferAccountsPage shopTransferRanks "
                                "shopTransferOff shopTransferReorder shopTransferDiscard shopTransferSave shopTransferSourceFirst "
                                "shopTransferFilters shopTransferPurchase shopTransferMatch shopTransferAll shopTransferWish "
                                "shopTransferWishes shopTransferEdition shopTransferRemoveWish shopLeave quickSettings quickExit quickDesktop"),
                "queueGallery": ("quickGuide shopOpen shopTransferList shopTransferDetail shopTransferPause shopTransferAsk "
                                 "shopTransferInfo shopTransferResume shopTransferMoving shopTransferPriority shopTransferFront "
                                 "shopTransferOptions shopTransferAdd shopTransferSources shopTransferManage shopTransferAccounts "
                                 "shopTransferSpace shopTransferNetwork shopTransferSchedule shopTransferStart shopTransferEnable shopTransferDisable "
                                 "shopTransferReturn shopTransferHistory shopTransferBack shopTransferFiltered shopTransferAll shopLeave quickSettings quickExit quickDesktop"),
                "queueGame": ("attachLive attachQuiet playCenter shopTransferOverlay shopTransferToggle shopTransferOn "
                              "shopTransferClose resumeScene shopTransferStill attachEnded quickSettings quickExit quickDesktop"),
                "socialGallery": ("quickGuide boardHome boardFriends boardNext boardSelect boardPrivate boardChat boardContact boardOptions boardTalk boardReturn "
                                  "boardMe boardRecent boardDetails boardBack quickSettings quickExit quickDesktop"),
                "listening": ("quickGuide tuneMusic tuneDiscover tuneSuggest tuneDiscoverBack tuneCollection tunePlaylist tuneReorder tuneMoved tuneSavedOrder tuneOrderBack tuneHistory tuneCollectionBack tunePlaying tuneBrowse tuneAlbum tuneAlbumPlay tuneBack tunePlayer "
                              "tuneLyrics tuneSize tuneSync tuneMissing tuneList tuneQuit quickSettings quickExit quickDesktop"),
                "player": "attachLive attachQuiet playCenter musicPanelScene stripPreview playerScene queueScene restoreScene "
                          "resumeScene attachEnded quickSettings quickExit quickDesktop",
                "gallery": "shortcuts studioLight studioXbox studio360 studioOne studioElite studioDual studioEdge studioPS4 studioPS3 "
                "studioLayout_switch studioLayout_switch2 studioLayout_joyLeft studioLayout_joyRight studioLayout_joyPair "
                "studioDark studioLayout_steam studioLayout_f310 studioLayout_pro2 studioLayout_ultimate2 studioLayout_gameSirG7 "
                "studioLayout_gamecube studioLayout_access studioLayout_adaptive studioLayout_symmetric studioLayout_asymmetric "
                "studioLayout_arcade studioLayout_wheel studioLayout_joystick studioClose done"}
PHOTO_ROUTES["consoleGallery"] = (
    "shortcuts quickGuide quickSettings studioXbox "
    + PHOTO_ROUTES["gallery"].split("studioXbox ")[1].replace("studioDark ", "").split("studioClose")[0]
    + "studioClose quickExit quickDesktop"
)
VIRTUAL = {"stream","cloud","runtimes","consolePrefs", "consoleAccess", "settingsGame", "clips", "queueGallery", "shopFilters", "padConsole", "padTuning", "padSensors", "padNavigation", "padDiagnostics", "padProfiles", "players", "padLinks", "consoleGallery", "gallery", "controls", "guide", "wizard", "raw", "island", "banners", "keyboard", "profiles",
           "focus", "calibration", "identify", "multiplayer", "report", "diagnostics", "tile", "chords", "accessibility", "inspection",
           "desktop", "windows", "frames", "connected"}
METRICS = {"baseline", "current", "connected"}
ANIMATED = {"guide", "search", "frames", "video"}
GROUPS = {
    "smoke": ("controls", "guide", "search", "library", "center"),
    "pads": ("controls", "players", "padLinks", "padConsole", "padTuning", "padSensors", "padNavigation", "padDiagnostics", "padProfiles", "wizard", "raw", "island", "pairing", "banners",
             "keyboard", "profiles", "focus", "calibration", "identify", "multiplayer",
             "report", "diagnostics", "tile", "chords", "accessibility", "inspection", "desktop", "windows"),
    "console": ("topbar", "crossbar", "displays", "consoleAccess", "connections", "consolePrefs", "clips", "guide", "search", "center", "inbox", "strip", "panelkeys", "keyNavigation", "mailfocus", "video", "navigation", "emptyLibrary", "emptyFavorites", "libraryError", "visibility", "collections", "settingsGame", "runtimes", "editorSafety", "library", "recovery", "guarded", "capture", "recordAudio", "store",
                "audio", "mediaApps", "profile", "chat", "activity", "updates", "awards"),
    "games": ("cloud", "stream", "time", "cards", "switch", "closeParked", "background", "reenter", "reopen", "more"),
    "performance": ("baseline", "current", "connected", "frames"),
    "all": tuple(ROUTES),
}


def run(args, name):
    steps = PHOTO_ROUTES[name] if name in PHOTO_ROUTES else ROUTES[name]
    result = args.out/name
    flags = dict(QI_MODE=args.mode, QI_RENDER=args.renderer, QI_SCALE=args.scale,
                 QI_THEME=args.theme, QI_FONT=str(args.font), QI_FAST_CHECK="1",
                 QI_VOLATILE="0" if name in ("search","keyNavigation") else "1", QI_SURFACES=steps,
                 QI_SHOTS=str(int(args.screenshots)), QI_SHOTS_FOR=" ".join(args.shots_for), QI_RECORD=str(int(args.record)),
                 QI_NO_MOTION=str(int(name not in ANIMATED and not args.motion)),
                 QI_SOLID=str(int(args.solid)), QI_CONTRAST=str(int(args.contrast)))
    if name=="video":
        flags["QI_VIDEOS"]="1"
    if name in VIRTUAL:
        flags["QI_VIRTUAL"] = str(args.fixture)
    if name in METRICS:
        flags["QI_IDLE"] = name
    if name=="controls":
        flags["QI_EXTENDED"] = "1"
    if args.game_cache:
        flags["QI_GAME_CACHE"] = str(args.game_cache.resolve())
        flags["QI_EXAMPLES"] = " ".join(args.examples)
    if args.photos:
        flags["QI_PRODUCTS"] = str(args.photos)
    if name in ("player","listening"):
        flags["QI_ALBUMS"] = str(args.albums.resolve())
    # Keep the outer fixture writer independent of the invoking desktop too.
    # gaming-headless.sh creates the private home, display and D-Bus itself.
    env = dict(PATH=os.environ["PATH"], LANG="C.UTF-8", **flags)
    log = args.out/(name+".log")
    before = time.monotonic()
    with log.open("xb") as output:
        job = subprocess.run(["bash", SCRIPT, args.bundle, args.source, result, args.lang],
                             stdout=output, stderr=subprocess.STDOUT, env=env)
    lines = log.read_text(errors="replace").splitlines()
    checked = [s.split()[1] for s in lines if re.fullmatch(r"PASS \w+",s)]
    expected = steps.split()
    ok = job.returncode==0 and (not expected or checked==expected)
    if name=="controls":
        ok = ok and len(checked)==25 and checked[-1]=="locked"
    item = dict(name=name, ok=ok, seconds=round(time.monotonic()-before,2), steps=checked)
    stats = result/("frames.json" if name=="frames" else "stats.json")
    if ok and (name in METRICS or name=="frames"):
        item["stats"] = json.loads(stats.read_text())
    print("PASS" if ok else "FAIL", name, len(checked), "steps", item["seconds"], "s", flush=True)
    if not ok:
        print("See", log, file=sys.stderr)
        for line in lines[-4:]:
            print(line[:180], file=sys.stderr)
    return item


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path, help="New private results directory")
    parser.add_argument("cases", nargs="+", choices=(*GROUPS,*ROUTES,*PHOTO_ROUTES))
    parser.add_argument("--fixture", type=Path, help="gaming-virtual test executable")
    parser.add_argument("--photos", type=Path, help="Optional existing local controller photo pack")
    parser.add_argument("--albums", type=Path, help="Local cover art for the private player comparison")
    parser.add_argument("--game-cache", type=Path, help="Use pre-existing artwork for the listed example games in the temporary library")
    parser.add_argument("--examples", nargs="+", default=[], metavar="ID", help="App IDs in the local test cache, in display order")
    parser.add_argument("--shots-for", nargs="+", default=[], metavar="STEP", help="Only keep PNGs of selected steps")
    parser.add_argument("--lang", choices=("pt_BR","es","en"), default="pt_BR")
    parser.add_argument("--theme", choices=("dark","light"), default="dark")
    parser.add_argument("--scale", choices=("0.75","1","1.25","1.5","2"), default="1")
    parser.add_argument("--font", type=float, default=1)
    parser.add_argument("--renderer", choices=("gles2","pixman"), default="gles2")
    parser.add_argument("--mode", default="1366x768")
    parser.add_argument("--screenshots", action="store_true", help="Save a PNG of each step")
    parser.add_argument("--record", action="store_true", help="Record intro, launch and open-game transitions on the private compositor")
    for flag in ("solid","contrast","motion","fail-fast"):
        parser.add_argument("--"+flag, action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[1-9][0-9]{2,3}x[1-9][0-9]{2,3}",args.mode) or not .8<=args.font<=1.5:
        parser.error("Use WIDTHxHEIGHT and a text scale from 0.8 to 1.5")
    for path in (args.bundle/"runtime/bin/quickintosh",args.source/"Gaming.qml"):
        if not path.is_file():
            parser.error(f"Missing {path}")
    cases = list(dict.fromkeys(item for key in args.cases for item in GROUPS.get(key,(key,))))
    if {"gallery", "consoleGallery"}.intersection(cases) and not (args.photos and (args.photos/"index.json").is_file()):
        parser.error("controller gallery needs --photos")
    if "listening" in cases and (not args.albums or any(not (args.albums/(album+".jpg")).is_file()
                for album in ("midnight","currents","depression","discovery","fantasy","youth","dawn"))):
        parser.error("listening needs the seven local cover photos from the design comparison")
    if "player" in cases and (not args.albums or any(not (args.albums/(album+".jpg")).is_file()
                for album in ("midnight", "currents", "depression", "discovery"))):
        parser.error("player needs --albums with midnight, currents, depression and discovery JPGs")
    if bool(args.game_cache)!=bool(args.examples) or any(not key.isascii() or not key.isdigit()
                  or not (args.game_cache/key/"index.json").is_file() for key in args.examples):
        parser.error("Provide --game-cache and --examples with locally cached numeric app IDs")
    if args.shots_for and (args.screenshots or not all(re.fullmatch(r"\w+",step) for step in args.shots_for)):
        parser.error("Use --screenshots or --shots-for followed by step names")
    if VIRTUAL.intersection(cases) and not (args.fixture and args.fixture.is_file() and os.access(args.fixture,os.X_OK)):
        parser.error("Selected cases need --fixture")
    if args.out.exists():
        parser.error("Choose a new directory for each run")
    args.out.mkdir(mode=0o700, parents=True)
    report = dict(language=args.lang, theme=args.theme, mode=args.mode, renderer=args.renderer, scale=args.scale,
                  font=args.font, source=args.source.resolve().name, bundle=args.bundle.resolve().name,
                  contrast=args.contrast, solid=args.solid, screenshots=args.screenshots, selected_shots=args.shots_for, examples=args.examples, record=args.record, cases=[])
    for name in cases:
        item = run(args,name)
        report["cases"].append(item)
        (args.out/"results.json").write_text(json.dumps(report,indent=2)+"\n")
        if args.fail_fast and not item["ok"]:
            break
    return int(not all(item["ok"] for item in report["cases"]))


if __name__=="__main__":
    sys.exit(main())
