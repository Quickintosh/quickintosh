"""Protocol 6 adapter for the pinned OpenNOW core and its native Qt player."""
import json
import os
from pathlib import Path
import re
import secrets
import select
import subprocess
import time
import urllib.parse

import cloud_catalog as catalog
from cloud_catalog import CloudError

VERSION = "1.0.8"
PROTOCOL = 6
LIMIT = 1024 * 1024
REQUIRED = {"gfn.deviceAuth", "catalog.libraryPages.v1", "gfn.accountLibrary", "session.allocationSettlement.v1"}


def environment():
    env = os.environ.copy()
    env["OPENNOW_DATA_DIR"] = str(catalog.private(catalog.path()/"opennow"))
    env["QUICKGAMING_GFN_RUNTIME"] = str(catalog.private(catalog.runtime()/"gfn"))
    # Only the actual player is a supervised game. Tools never receive its marker.
    return env


class Core:
    def __init__(self):
        self.sequence = 0
        self.pending = b""

    def __enter__(self):
        program = catalog.binary("gfn")
        if not program:
            raise CloudError("service")
        env = environment()
        env.pop("QUICKGAMING_LAUNCH", None)
        self.child = subprocess.Popen([program], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.DEVNULL, bufsize=0)
        try:
            data = self.call("core.hello",protocolVersion=PROTOCOL,shell="qt",shellVersion=VERSION)
            if data.get("protocolVersion")!=PROTOCOL or not REQUIRED.issubset(data.get("capabilities",())):
                raise CloudError("service")
            return self
        except BaseException:
            self.close()
            raise

    def close(self):
        self.child.stdin.close()
        try:
            self.child.wait(timeout=4)
        except subprocess.TimeoutExpired:
            # Only the short-lived catalogue worker, never a game.
            self.child.terminate()
            try:
                self.child.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.child.kill()
                self.child.wait()
        self.child.stdout.close()

    def __exit__(self,*exc):
        self.close()

    def call(self, method, **params):
        self.sequence += 1
        ident = str(self.sequence)
        request = {"type":"request","method":method,"params":params,"id":ident}
        payload = json.dumps(request, separators=(",",":")).encode()+b"\n"
        if len(payload)>LIMIT:
            raise CloudError("protocol")
        self.child.stdin.write(payload)
        deadline = time.monotonic()+(6 if method=="core.hello" else 35)
        while True:
            remain = deadline-time.monotonic()
            if remain<=0:
                raise CloudError("network")
            if b"\n" not in self.pending:
                if len(self.pending)>LIMIT:
                    raise CloudError("protocol")
                if not select.select([self.child.stdout],[],[],remain)[0]:
                    raise CloudError("network")
                more = self.child.stdout.read(65536)
                if not more:
                    raise CloudError("busy" if method=="core.hello" else "service")
                self.pending += more
                continue
            line,self.pending = self.pending.split(b"\n",1)
            if len(line)>LIMIT:
                raise CloudError("protocol")
            event = json.loads(line)
            if not isinstance(event,dict):
                raise CloudError("protocol")
            if event.get("type")=="event":
                continue
            if event.get("id")!=ident or event.get("type")!="response":
                raise CloudError("protocol")
            if event.get("ok") is not True:
                code = (event.get("error") or {}).get("code")
                raise CloudError({"not_authenticated":"account","auth_required":"account","stale_account":"account",
                                  "device_login_expired":"expired","system_clock_wrong":"clock","canceled":"cancel",
                                  "busy":"busy","catalog_changed":"library","invalid_setting":"option",
                                  "incompatible_protocol":"service"}.get(code,"network"))
            if not isinstance(event.get("result"),dict):
                raise CloudError("protocol")
            return event["result"]


def identify(result):
    session = result.get("session")
    if not isinstance(session,dict):
        raise CloudError("account")
    user = session.get("user") or {}
    provider = session.get("provider") or {}
    if not user.get("userId") or not provider.get("idpId"):
        raise CloudError("account")
    return (catalog.key("gfn",provider["idpId"],user["userId"]),
            catalog.clean(user.get("displayName"),64) or "GeForce NOW")


def partners(core):
    result = core.call("auth.providers.list")
    partners = [{"id":x["idpId"],"label":catalog.clean(x["displayName"],60)}
                for x in result.get("providers",[])[:64] if isinstance(x,dict) and
                isinstance(x.get("idpId"),str) and 0<len(x["idpId"])<=256 and catalog.clean(x.get("displayName"))]
    partners.sort(key=lambda x:x["id"]!=result.get("defaultProviderIdpId"))
    if not partners:
        raise CloudError("service")
    return partners


def sign_in(core, partner, display, pause):
    if partner and not any(item["id"]==partner for item in partners(core)):
        raise CloudError("service")
    params = {"providerIdpId":partner} if partner else {}
    challenge = core.call("auth.device.start",**params)
    attempt = challenge["attemptId"]
    done = False
    try:
        delay = max(1,int(challenge["intervalSeconds"]))
        display(challenge["verificationUri"],challenge["userCode"],challenge["verificationUriComplete"])
        deadline = time.monotonic()+1200
        while time.monotonic()<deadline:
            pause(delay)
            answer = core.call("auth.device.poll",attemptId=attempt)
            if answer.get("status")=="authorized":
                completion = core.call("auth.device.complete",attemptId=attempt)
                identify(completion)
                done = True
                return completion
            if answer.get("status") not in ("pending","slow_down"):
                raise CloudError({"expired":"expired", "access_denied":"denied"}.get(answer.get("status"),"network"))
            delay = max(1,float(answer.get("retryAfterMs",delay*1000))/1000)
        raise CloudError("expired")
    finally:
        if not done:
            try:
                core.call("auth.device.cancel",attemptId=attempt)
            except (CloudError,OSError,ValueError):
                pass


def games_from_page(page,account):
    for game in page["games"]:
        if not isinstance(game,dict):
            raise CloudError("library")
        for variant in game.get("variants",()):
            if (not isinstance(variant,dict) or variant.get("libraryStatus") not in ("MANUAL","PLATFORM_SYNC")
                    or variant.get("librarySelected") is not True):
                continue
            # An unverified, favorited or different store edition is not an entitlement.
            store = catalog.clean(variant.get("store"),44)
            match = re.fullmatch(r"https://store\.steampowered\.com/app/([1-9][0-9]{0,9})(?:/[^?#]*)?(?:[?#].*)?",
                                 variant.get("storeUrl") or "") if store.upper()=="STEAM" else None
            item = catalog.route("gfn",account,game.get("id"),variant.get("id"),store,game.get("title"),
                                 game.get("developerName") or game.get("publisherName"),game.get("description"),
                                 game.get("boxArtUrl") or game.get("imageUrl"),
                                 game.get("heroImageUrl") or game.get("keyArtUrl") or game.get("screenshotUrl"),
                                 match[1] if match else "")
            if item:
                yield item


def library(core, account, progress):
    traversal = secrets.token_hex(16)
    request = {"traversalId":traversal,"limit":100}
    seen = set()
    count = size = 0
    signature = None
    while True:
        page = core.call("catalog.library.list",**request)
        scope = page.get("scope",{})
        current = (page.get("catalogRevision"),page.get("catalogContext"),scope)
        if (not isinstance(page.get("games"),list) or page.get("traversalId")!=traversal
                or catalog.key("gfn",scope.get("providerIdpId"),scope.get("userId"))!=account
                or page.get("freshness")!="fresh" or (signature is not None and signature!=current)):
            raise CloudError("library")
        signature = current
        size += len(json.dumps(page).encode())
        count += len(page["games"])
        if size>catalog.MAX_CATALOG or count>catalog.MAX_GAMES or len(seen)>512:
            raise CloudError("library")
        yield from games_from_page(page,account)
        progress(count)
        if page.get("hasNextPage") is False:
            break
        cursor = page.get("nextCursor")
        if (page.get("hasNextPage") is not True or not isinstance(cursor,str) or not 0<len(cursor)<=4096
                or cursor in seen or not current[1] or type(current[0]) is not int):
            raise CloudError("library")
        seen.add(cursor)
        request.update(cursor=cursor,catalogRevision=current[0],catalogContext=current[1])


def inspect(core, account, item):
    if identify(core.call("auth.session.get"))[0]!=account:
        raise CloudError("account")
    result = core.call("catalog.launch.inspect",appId=item["game"],variantId=item["variant"])
    scope = result.get("scope") or {}
    if (result.get("appId")!=item["game"] or result.get("variantId")!=item["variant"]
            or catalog.key("gfn",scope.get("providerIdpId"),scope.get("userId"))!=account
            or result.get("freshness")!="fresh"):
        raise CloudError("library")
    decision = result.get("decision",{}).get("status")
    if decision!="ready":
        raise CloudError({"subscription_required":"subscription","link_required":"link",
                          "selection_required":"selection","ownership_required":"ownership",
                          "patching":"maintenance","maintenance":"maintenance"}.get(decision,"unavailable"))


def regions(core,account,selected=None,measure=False):
    """Accept a provider-scoped selection only from a fresh authorised list.

    The shell sees opaque keys and names, never endpoints. The core verifies
    the provider again at write time and resolves the region at launch.
    """
    current = core.call("auth.session.get")
    if identify(current)[0] != account:
        raise CloudError("account")
    partner = current["session"]["provider"]["idpId"]
    def apply(value):
        core.call("settings.set",key="region",providerIdpId=partner,value=value)
    if selected=="auto":
        apply("")
        return {"regions":[],"region":"auto"}
    discovered=core.call("network.regions.list")
    if (discovered.get("providerIdpId")!=partner or not isinstance(discovered.get("regions"),list)
            or len(discovered["regions"])>256):
        raise CloudError("protocol")
    endpoints={}
    zones=[]
    for item in discovered["regions"]:
        if not isinstance(item,dict):
            continue
        name=catalog.clean(item.get("name"),80)
        address=item.get("url")
        if not name or not isinstance(address,str) or len(address)>256:
            continue
        parts=urllib.parse.urlsplit(address)
        if (parts.scheme!="https" or not parts.hostname or parts.username is not None
                or parts.query or parts.fragment or not address.isprintable() or "\\" in address):
            continue
        identifier=catalog.key(account,partner,address)
        if identifier not in endpoints:
            endpoints[identifier]=address
            zones.append({"key":identifier,"name":name})
    if selected is not None:
        if not isinstance(selected,str) or selected not in endpoints:
            raise CloudError("option")
        apply(endpoints[selected])
        return {"regions":zones,"region":selected}
    prefs=core.call("settings.get")["settings"]
    address=(prefs.get("providerRegions") or {}).get(partner)
    if address is None and prefs.get("regionProviderIdpId")==partner:
        address=prefs.get("region")
    active=next((k for k,v in endpoints.items() if v==address),"auto")
    if measure:
        # Only probe the names resolved by the authenticated core, on demand.
        for offset in range(0,len(zones),32):
            chunk=zones[offset:offset+32]
            targets=[{"url":endpoints[item["key"]]} for item in chunk]
            results=core.call("network.regions.ping",regions=targets).get("results",[])
            delays={r.get("url"):r["pingMs"] for r in results if isinstance(r,dict)
                    and type(r.get("pingMs")) is int and 0<=r["pingMs"]<=60000}
            for item in chunk:
                value=delays.get(endpoints[item["key"]])
                if value is not None:
                    item["ping"]=value
    return {"regions":zones,"region":active}


def settings(core,prefs):
    current = core.call("settings.get")["settings"]
    targets = {
        "autoFullScreen":True, "launchInConsoleMode":True, "controllerMode":True,
        "controllerModePromptDismissed":True, "startAsLastUsedAccount":True,
        "onboardingCompleted":True,
        "autoCheckForUpdates":False, "autoDownloadUpdates":False,
        "lastSeenReleaseHighlightsVersion":VERSION,
        "automaticBugReports":"disabled", "errorReportingConsent":"disabled",
        "resolution":prefs["resolution"], "fps":prefs["fps"],
        "aspectRatio":"16:10" if prefs["resolution"] in ("1280x800","1920x1200","2560x1600") else
                      "21:9" if prefs["resolution"]=="3440x1440" else "16:9",
        "decoderPreference":prefs["decoder"],"saveBandwidth":prefs["saveBandwidth"],
        "upscaling":"fsr1" if prefs["fsr"] else "off",
        "upscalingSharpness":prefs["sharpness"],"upscalingDenoise":prefs["denoise"],
        "statsOverlayPosition":prefs["statsPosition"],
        "statsOverlayScale":prefs["statsScale"]/100,
        "statsOverlayOpacity":prefs["statsOpacity"],
        "networkTest":prefs["networkTest"],"enableL4S":prefs["l4s"],
        "steamBigPictureMode":prefs["controllerLauncher"],
        "keyboardLayout":catalog.locale(catalog.DEFAULTS) if prefs["keyboardLayout"]=="auto" else prefs["keyboardLayout"],
        "swapControllerAB":prefs["swapAB"],
        # Set colour before the codec. The previous codec can be reset by
        # the core when the new colour mode is incompatible.
        "colorQuality":prefs["color"],
        "codec":prefs["codec"].lower(), "maxBitrateMbps":prefs["bitrate"] or 75,
        "gameLanguage":catalog.locale(prefs).replace("-","_"), "enableHdr":prefs["hdr"],
        "muteWhenOutOfFocus":prefs["muteBackground"], "showStatsOnLaunch":prefs["stats"],
        "controllerVibrationIntensity":prefs["vibration"], "controllerLeftStickDeadzone":prefs["deadzone"],
        "controllerRightStickDeadzone":prefs["rightDeadzone"] if prefs["rightDeadzone"]>=0 else prefs["deadzone"],
        "microphoneMode":"voice-activity" if prefs["microphone"] else "disabled",
    }
    for name,value in targets.items():
        if current.get(name)!=value or (name=="codec" and current.get("colorQuality")!=prefs["color"]):
            core.call("settings.set",key=name,value=value)


def launch(account,item,prefs):
    player = catalog.binary("gfn",True)
    if not player:
        raise CloudError("service")
    with Core() as core:
        inspect(core,account,item)
        settings(core,prefs)
    # FIFO can block the Qt Wayland event loop on hidden Mesa surfaces.
    # Keep focus handoff responsive without overriding explicit driver settings.
    env = environment()
    env.setdefault("MESA_VK_WSI_PRESENT_MODE", "mailbox")
    # Same exact variant-ID path as the native client's Decky integration.
    return [player,"--allow-multiple-instances","--console","--fullscreen","--quit-after-session","--launch-app-id="+item["variant"]],env
