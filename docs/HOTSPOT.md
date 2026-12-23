# Mobile Hotspot

Shares this computer's internet connection over Wi-Fi, like Mobile hotspot on
Windows. Turn it on from the Control Center (add **Mobile Hotspot** under
Connectivity with *Edit Controls…*) or from **Settings > Mobile Hotspot**,
which is also linked from General > Sharing.

The Settings page chooses which connection is shared ("Share my internet
connection from") and shows which adapter shares it. It has the network name, password and band (any, 2.4 GHz or 5 GHz),
the connected devices with their name, IP and MAC address, and a power-saving
switch that turns the hotspot off after 5 minutes without devices. Changing
the name, password or band while the hotspot is on applies at once, and
connected devices have to reconnect. A right click on the control opens the
page. When the hotspot cannot start, the control is dimmed and opens the page,
which says why.

## How it works

`hotspot.py` (standard library only) drives NetworkManager. The hotspot is one
profile, *Quickintosh Hotspot*, in access-point mode with `ipv4.method shared`:
NetworkManager runs dnsmasq for DHCP and DNS and adds the NAT rules. The
password is agent-owned (`psk-flags=1`), so NetworkManager never writes it to
`/etc`. It reaches NetworkManager at activation through a private file in
`$XDG_RUNTIME_DIR`, never on a command line. The user's choices are kept in
`~/.config/quickintosh/hotspot.json` (mode 600), and a first name and password
are generated on first use. If Wi-Fi was off, it is turned on for the hotspot
and off again when the hotspot stops.

Connected devices come from `iw station dump` and the neighbour table. Their
names come from a reverse DNS question to the hotspot's own dnsmasq, which
knows the name each device gave when it asked for an address. None of this
needs root.

`Hotspot.qml` holds the state for the Control Center and Settings. It is
refreshed by NetworkManager events, and the device list is read every 5
seconds only while the page or Control Center shows it and the hotspot is on.
Power saving runs in `hotspot.py watch`, a small process that lives only while
a hotspot with power saving is on.

## Choosing the connection to share

*Automatic*, the default, shares whatever this computer uses for the
internet. The list also offers each other connection NetworkManager runs:
Ethernet, Wi-Fi on a second card, a VPN, a phone over USB. Choosing one
works like Windows' "Share my internet connection from":

- The hotspot profile gets a routing rule (priority 4210) that sends
  everything arriving from the hotspot adapter to table 4210. That table
  holds an *unreachable* default route as its last resort.
- The chosen connection's device gets a default route in table 4210 with
  `nmcli device modify`. That changes the running device only: the
  connection's saved profile is never edited.
- If the chosen connection drops, hotspot devices lose the internet rather
  than leaking through another connection, which matters for a VPN. A
  reconnect clears the route; the next refresh (the shell's NetworkManager
  events, or the hotspot's watcher every 15 seconds) puts it back.
- Switching between two chosen connections only moves the route. Switching
  between Automatic and a chosen connection restarts the hotspot, because
  the profile's routing changes, and connected devices reconnect.
- If NetworkManager refuses the route, starting is undone and the page says
  the connection can't be shared.

## Limits

- The internet connection must come from another device than the Wi-Fi
  adapter that hosts the hotspot: Ethernet, USB tethering, a VPN over those, or
  a second Wi-Fi adapter. Sharing a Wi-Fi connection over the same adapter
  would need a virtual interface, which needs root; the page explains this.
- Wi-Fi only; Bluetooth sharing is not offered. IPv4 only.
- Bands follow the regulatory domain: a band whose channels are all
  *no IR*, radar-only or disabled is refused immediately instead of after a
  45-second NetworkManager timeout.
- NetworkManager 1.54 and later enable forwarding only on the interfaces it
  manages, so the internet connection must be one NetworkManager runs. A
  link it leaves unmanaged (for example one set up by systemd-networkd)
  can't carry the hotspot's traffic, and only managed connections are
  offered in the list.
- NetworkManager needs the `dnsmasq` binary. `arch/system-setup.sh` installs
  `dnsmasq` and `iw`. On a computer set up earlier, the page offers to install
  dnsmasq in a terminal (pacman, dnf or apt).

## Tests

`tests/test_hotspot.py` replaces nmcli, ip and iw with a fake world. It covers
adapter choice and every reason a hotspot cannot start, the profile settings,
the password never appearing in a command, radio restoration, band rules,
live changes, device listing, DNS names, power saving and the JSON command
line. With `QUICKINTOSH_TEST_SOURCE` set to a built shell, it also checks the
integration.

The NetworkManager path was checked on 2026-12-21 in a throwaway Arch VM with
NetworkManager 1.58 and `mac80211_hwsim radios=2`. The second radio was moved
to a network namespace and acted as a phone using `wpa_supplicant` and
`dhcpcd`. Checked as a normal user: the dnsmasq requirement, start with Wi-Fi
off, the phone receiving 10.42.0.x and loading an HTTPS page through NAT, the
device list with the phone's name, a UTF-8 name and new password applied
while on, a wrong-password device not stopping the hotspot, 5 GHz refused
under the world regulatory domain, power saving stopping the hotspot after
the phone left, and Wi-Fi off again after stopping.

Choosing the connection was checked the same way, with a second uplink: a
veth cable that NetworkManager managed, leading to a namespace whose web
server (203.0.113.10) is reachable only through it. The phone reached the
real internet but not that server on Automatic. With the cable chosen, it
reached that server and nothing else. The route came back after the cable
reconnected, both from a refresh and from the watcher alone. The phone had
no internet at all while the cable was down. Automatic worked again
afterwards. Stopping removed the rule and the route, and the cable's saved
profile was never changed. The VM's own link was unmanaged, so its forwarding
was switched on by hand, as NetworkManager does for a managed link. SSH sessions are not
active logind sessions, so the VM had a polkit rule granting tester the
NetworkManager actions that an active desktop session has by default.

The Settings page and Control Center control were driven in a private
headless sway with a stub backend: page states, toggle on/off, a refused
password, renaming, the unavailable control opening Settings, and English,
Portuguese and Spanish.

## Icon

`hotspot.png` is `assets/icons/notch/radio.svg` from the shell (Feather icons,
MIT), rasterized with rsvg-convert at 1024 px, trimmed and fitted to 224 px in
a 256 px canvas like the other Control Center symbols. The Settings page reuses
the reviewed `sharing.png` tile.
