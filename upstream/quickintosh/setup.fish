#!/usr/bin/env fish

set -g repo (realpath (status dirname))
set -g qs_root ~/.config/quickshell
set -g qs_name quickintosh
set -g qs_dst $qs_root/$qs_name

function _detect_lang
    for v in $QUICKINTOSH_LANG $LC_ALL $LC_MESSAGES $LANG
        test -n "$v"; or continue
        switch (string lower -- $v)
            case 'fr*'
                echo fr
            case 'es*'
                echo es
            case '*'
                echo en
        end
        return
    end
    echo en
end

set -g lang (_detect_lang)
set -g tr_exact_src
set -g tr_exact_dst
set -g tr_frag_src
set -g tr_frag_dst

if test $lang != fr; and test -r $repo/tools/setup-i18n.txt
    set -l col 3
    test $lang = es; and set col 4
    for line in (cat $repo/tools/setup-i18n.txt)
        string match -qr '^[EF]\|\|' -- $line; or continue
        set -l f (string split '||' -- $line)
        if test $f[1] = E
            set -a tr_exact_src $f[2]
            set -a tr_exact_dst $f[$col]
        else
            set -a tr_frag_src $f[2]
            set -a tr_frag_dst $f[$col]
        end
    end
end

function t
    set -l s (string join ' ' -- $argv)
    if test $lang = fr; or test -z "$s"
        printf '%s' $s
        return
    end
    set -l lead (string match -r '^\s*' -- $s)
    set -l body (string sub -s (math (string length -- "$lead") + 1) -- $s)
    set -l idx (contains -i -- $body $tr_exact_src)
    if test -n "$idx"
        set body $tr_exact_dst[$idx]
    else
        set -l mark (printf '\x01')
        set -l stop (printf '\x02')
        for i in (seq (count $tr_frag_src))
            set body (string replace -a -- $tr_frag_src[$i] "$mark$i$stop" $body)
        end
        if string match -q "*$mark*" -- $body
            for i in (seq (count $tr_frag_src))
                set body (string replace -a -- "$mark$i$stop" $tr_frag_dst[$i] $body)
            end
        end
        set body (string replace -r ' \?$' '?' -- $body)
    end
    printf '%s%s' "$lead" $body
end

function msg
    printf '%s\n' (t (string join ' ' -- $argv))
end

function qs_pattern
    echo "(^|/)[^ ]*(qs|quickshell)[^ ]* (-c|--config) $qs_name( |\$)"
end

function qs_running
    pgrep -u (id -u) -f -- (qs_pattern) >/dev/null 2>&1
end
set -g fonts_dst ~/.local/share/fonts/SF
set -g icons_dst ~/.icons
set -g wallpapers_dst ~/Pictures/wallpapers
set -g hypr_dst ~/.config/hypr

set -g setup_only_assets fonts icons_desktop MacOS-Tahoe-Cursor config
set -g managed shell.qml settings.qml installer.qml components services ui tools
set -g required_tools 'magick|convert:imagemagick' brightnessctl:brightnessctl playerctl:playerctl wl-copy:wl-clipboard grim:grim slurp:slurp hyprpicker:hyprpicker jq:jq curl:curl xdg-open:xdg-utils xdg-user-dir:xdg-user-dirs pw-dump:pipewire wpctl:wireplumber nmcli:networkmanager bluetoothctl:bluez upower:upower powerprofilesctl:power-profiles-daemon

set -l orig_argv $argv
argparse skip-deps no-launch doctor uninstall y/yes deps-plan deps-only gui cli -- $argv; or exit 1
set -q _flag_yes; and set -g assume_yes 1

if test (id -u) -eq 0
    msg "Ne lance pas setup.fish en root : les fichiers seraient installes pour root. Il demande sudo lui-meme quand il en a besoin." >&2
    exit 1
end

set -l shell_replaced 0
set -l blocking
set -l warnings

function ask_strict --argument-names question
    set -l hint "o/N"
    test $lang = en; and set hint "y/N"
    test $lang = es; and set hint "s/N"
    while true
        read -l -P (t "$question")" [$hint] " reply; or return 1
        if string match -qri '^(o|oui|y|yes|s|si|sí)$' -- $reply
            return 0
        else if string match -qri '^(n|non|no)?$' -- $reply
            return 1
        end
        msg "    reponse non reconnue : '$reply'. Reponds par o (oui) ou n (non)." >&2
    end
end

function ask --argument-names question
    set -q assume_yes; and return 0
    ask_strict $question
end

function say
    echo "==> "(t "$argv")
end

function have_any
    for c in $argv
        command -q $c; and return 0
    end
    return 1
end

function version_ge --argument-names have want
    test -n "$have"; or return 1
    test (printf '%s\n%s\n' $want $have | sort -V | head -1) = $want
end

function as_root
    if set -q QUICKINTOSH_ROOT_CMD
        $QUICKINTOSH_ROOT_CMD $argv
    else if command -q sudo
        sudo $argv
    else if command -q doas
        doas $argv
    else
        msg "    ni sudo ni doas : lance cette commande en root : $argv" >&2
        return 1
    end
end

function os_field --argument-names file key
    test -r $file; or return 0
    sed -n "s/^$key=//p" $file | head -1 | string replace -ar '["\']' '' | string lower
end

function detect_family --argument-names os_id os_like
    if test -e /run/ostree-booted
        echo ostree
        return
    end
    for id in $os_id (string split ' ' -- $os_like)
        switch $id
            case nixos
                echo nixos
                return
            case arch archarm cachyos endeavouros manjaro garuda artix
                echo arch
                return
            case debian ubuntu linuxmint pop raspbian elementary zorin neon kali
                echo debian
                return
            case fedora rhel centos rocky almalinux nobara
                echo fedora
                return
            case opensuse opensuse-leap opensuse-tumbleweed opensuse-slowroll sles suse
                echo suse
                return
            case void
                echo void
                return
            case alpine
                echo alpine
                return
            case gentoo
                echo gentoo
                return
        end
    end
    for pair in pacman:arch apt-get:debian dnf:fedora zypper:suse xbps-install:void apk:alpine emerge:gentoo
        set -l parts (string split : $pair)
        if command -q $parts[1]
            echo $parts[2]
            return
        end
    end
    echo unknown
end

function pkg_for --argument-names family item
    switch $item
        case mod_graphs
            switch $family
                case arch
                    echo qt6-graphs
                case debian
                    echo qml6-module-qtgraphs
                case fedora
                    echo qt6-qtgraphs
            end
        case mod_vectorimage
            switch $family
                case arch
                    echo qt6-svg
                case debian
                    echo qml6-module-qtquick-vectorimage
                case fedora
                    echo qt6-qtsvg
            end
        case mod_declarative
            switch $family
                case arch
                    echo qt6-declarative
                case debian
                    printf '%s\n' qml6-module-qtquick qml6-module-qtquick-controls qml6-module-qtquick-layouts qml6-module-qtquick-window qml6-module-qtquick-effects qml6-module-qtquick-shapes qml6-module-qtquick-templates qml6-module-qt-labs-folderlistmodel
                case fedora
                    echo qt6-qtdeclarative
            end
        case qt_wayland
            switch $family
                case fedora
                    echo qt6-qtwayland
                case '*'
                    echo qt6-wayland
            end
        case imagemagick
            switch $family
                case fedora
                    echo ImageMagick
                case '*'
                    echo imagemagick
            end
        case pipewire
            switch $family
                case debian
                    echo pipewire-bin
                case fedora
                    echo pipewire-utils
                case '*'
                    echo pipewire
            end
        case networkmanager
            switch $family
                case debian
                    echo network-manager
                case fedora
                    echo NetworkManager
                case '*'
                    echo networkmanager
            end
        case bluez
            switch $family
                case arch
                    printf '%s\n' bluez bluez-utils
                case '*'
                    echo bluez
            end
        case '*'
            echo $item
    end
end

function pkg_available --argument-names family pkg
    switch $family
        case arch
            pacman -Si $pkg >/dev/null 2>&1
        case debian
            set -l cand (apt-cache policy $pkg 2>/dev/null | string match -r 'Candidate: (\S+)')[2]
            test -n "$cand"; and test "$cand" != "(none)"
        case fedora
            dnf -q info $pkg >/dev/null 2>&1
        case '*'
            return 1
    end
end

function pkg_installed --argument-names family pkg
    switch $family
        case arch
            pacman -Qi $pkg >/dev/null 2>&1
        case debian
            dpkg-query -W -f='${Status}' $pkg 2>/dev/null | grep -q 'install ok installed'
        case fedora
            rpm -q $pkg >/dev/null 2>&1
        case '*'
            return 1
    end
end

function pkg_install --argument-names family
    set -l pkgs $argv[2..-1]
    switch $family
        case arch
            as_root pacman -S --needed --noconfirm $pkgs
        case debian
            as_root apt-get install -y $pkgs
        case fedora
            as_root dnf install -y $pkgs
        case '*'
            return 1
    end
end

function install_quickshell --argument-names family os_id os_like
    switch $family
        case arch
            as_root pacman -S --needed --noconfirm quickshell
        case debian
            if pkg_available debian quickshell
                as_root apt-get install -y quickshell
            else if contains -- ubuntu $os_id (string split ' ' -- $os_like)
                msg "    quickshell n'est pas dans les depots de cette version. Le guide officiel indique le PPA ppa:avengemedia/danklinux."
                ask_strict "    Ajouter ce PPA (depot tiers) puis installer quickshell ?"; or return 1
                as_root apt-get install -y software-properties-common; or return 1
                as_root add-apt-repository -y ppa:avengemedia/danklinux; or return 1
                as_root apt-get update; or return 1
                as_root apt-get install -y quickshell
            else
                msg "    quickshell n'est pas dans les depots de cette version de Debian (seulement testing et unstable)."
                return 1
            end
        case fedora
            if pkg_available fedora quickshell
                as_root dnf install -y quickshell
            else
                msg "    quickshell n'est pas dans les depots actifs. Le guide officiel indique le COPR errornointernet/quickshell."
                ask_strict "    Activer ce COPR (depot tiers) puis installer quickshell ?"; or return 1
                as_root dnf copr enable -y errornointernet/quickshell; or return 1
                as_root dnf install -y quickshell
            end
        case '*'
            return 1
    end
end

function quickshell_hint --argument-names family
    switch $family
        case suse
            msg "    openSUSE : depot Open Build Service home:AvengeMedia:danklinux (paquet quickshell), voir https://quickshell.org/docs/v0.3.0/guide/install-setup"
        case gentoo
            msg "    Gentoo (en root) : emerge eselect-repository ; eselect repository enable guru ; emerge --sync guru ; emerge gui-apps/quickshell"
        case nixos
            msg "    NixOS : ajoute quickshell (nixpkgs) a ta configuration ou a ton profil"
        case ostree
            msg "    Systeme immuable : installe quickshell dans une couche (rpm-ostree) ou une boite, puis relance setup.fish"
        case '*'
            msg "    Installe Quickshell 0.2 ou plus avec le gestionnaire de ta distribution ou depuis les sources : https://quickshell.org/docs/v0.3.0/guide/install-setup"
    end
end

function missing_items
    for pair in $argv
        set -l parts (string split -m1 : $pair)
        have_any (string split '|' $parts[1]); or echo $parts[2]
    end
end

function refresh_index --argument-names family
    set -q __idx_refreshed; and return 0
    set -g __idx_refreshed 1
    test $family = debian; and as_root apt-get update
    return 0
end

function install_items --argument-names family
    set -l pkgs
    for item in $argv[2..-1]
        for p in (pkg_for $family $item)
            pkg_installed $family $p; and continue
            if pkg_available $family $p
                contains -- $p $pkgs; or set -a pkgs $p
            else
                msg "    indisponible : $p" >&2
            end
        end
    end
    test (count $pkgs) -eq 0; and return 0
    msg "    installation : $pkgs"
    pkg_install $family $pkgs
end

function module_item --argument-names mod
    switch $mod
        case QtGraphs
            echo mod_graphs
        case QtQuick.VectorImage
            echo mod_vectorimage
        case 'Quickshell*'
            echo quickshell
        case '*'
            echo mod_declarative
    end
end

function qml_missing --argument-names bin
    set -l dir (mktemp -d)
    set -l i 0
    for m in $argv[2..-1]
        set i (math $i + 1)
        if test $m = Quickshell
            printf 'import Quickshell\nShellRoot { Component.onCompleted: Qt.quit() }\n' > $dir/$i.qml
        else
            printf 'import %s\nimport Quickshell\nShellRoot { Component.onCompleted: Qt.quit() }\n' $m > $dir/$i.qml
        end
        env QT_QPA_PLATFORM=offscreen timeout 10 $bin -p $dir/$i.qml --no-color > $dir/$i.log 2>&1 &
    end
    wait
    set i 0
    for m in $argv[2..-1]
        set i (math $i + 1)
        grep -qF "module \"$m\"" $dir/$i.log; and echo $m
    end
    rm -rf $dir
end

function backup --argument-names file
    test -e $file; and cp -a $file $file.bak-(date +%Y%m%d-%H%M%S)
end

function ini_get --argument-names file section key
    test -f $file; or return 0
    awk -F= -v s="[$section]" -v k="$key" '$0==s{f=1;next} /^\[/{f=0} f&&$1==k{sub(/^[^=]*=/,"");print;exit}' $file
end

function ini_set --argument-names file section key value
    set -l tmp (mktemp)
    if test -f $file
        awk -v s="[$section]" -v k="$key" -v v="$value" 'BEGIN{FS="="} { if ($0==s) {insec=1; print; next} if ($0 ~ /^\[/) { if (insec && !done) {print k"="v; done=1}; insec=0 } if (insec && $1==k) { if (!done) {print k"="v; done=1}; next } print } END { if (insec && !done) print k"="v; else if (!done) {print ""; print s; print k"="v} }' $file > $tmp
    else
        printf '[%s]\n%s=%s\n' $section $key $value > $tmp
    end
    mkdir -p (dirname $file)
    cat $tmp > $file
    rm -f $tmp
end

function d_ok
    msg "    [ok] $argv"
end

function d_bad
    msg "    [!!] $argv"
    set -g doctor_bad (math $doctor_bad + 1)
end

function d_info
    msg "    [..] $argv"
end

function run_doctor
    set -g doctor_bad 0
    set -l state_dir ~/.local/state/quickintosh
    set -l log $state_dir/shell.log

    say "Session"
    set -l os_id (os_field /etc/os-release ID)
    d_info "distribution : $os_id, famille "(detect_family "$os_id" (os_field /etc/os-release ID_LIKE))
    if test "$XDG_SESSION_TYPE" = wayland
        d_ok "session Wayland"
    else
        d_bad "la session n'est pas Wayland (XDG_SESSION_TYPE=$XDG_SESSION_TYPE)"
    end
    if set -q HYPRLAND_INSTANCE_SIGNATURE
        set -l hv (Hyprland --version 2>/dev/null | head -1 | string match -r '\d+\.\d+\.\d+')
        if test -z "$hv"
            set hv (hyprctl version 2>/dev/null | string match -r '\d+\.\d+\.\d+' | head -1)
        end
        if test -z "$hv"
            d_info "version de Hyprland introuvable"
        else if version_ge $hv 0.57.0
            d_ok "Hyprland $hv"
        else
            d_bad "Hyprland $hv : la configuration Lua demande 0.57 ou plus"
        end
    else
        d_info "pas dans une session Hyprland : verifications de session ignorees"
    end
    if test -f ~/.config/hypr/hyprland.lua
        d_ok "configuration Lua presente (~/.config/hypr/hyprland.lua)"
    else
        d_bad "~/.config/hypr/hyprland.lua est absent : lance setup.fish pour installer la configuration"
    end
    if grep -rqs quickintosh-start ~/.config/hypr
        d_ok "autostart : quickintosh-start"
    else
        d_bad "l'autostart ne lance pas quickintosh-start (le shell ne sera pas relance apres un plantage) : relance setup.fish"
    end

    say "Quickshell"
    set -l qs_bin
    for c in qs quickshell
        if command -q $c
            set qs_bin $c
            break
        end
    end
    if test -z "$qs_bin"
        d_bad "Quickshell est introuvable dans le PATH"
    else
        set -l qv ($qs_bin --version 2>/dev/null | head -1 | string match -r '\d+\.\d+\.\d+')
        if test -n "$qv"; and not version_ge $qv 0.2.0
            d_bad "Quickshell $qv est trop ancien (0.2.0 minimum)"
        else
            d_ok "Quickshell $qv"
        end
        set -l mods QtQuick Quickshell QtQuick.Layouts QtQuick.Controls QtQuick.VectorImage QtQuick.Effects QtQuick.Window QtQuick.Shapes QtGraphs Qt.labs.folderlistmodel Quickshell.Io Quickshell.Wayland Quickshell.Hyprland Quickshell.Widgets Quickshell.Services.UPower Quickshell.Bluetooth Quickshell.Services.Pipewire Quickshell.Services.Notifications Quickshell.Services.SystemTray Quickshell.Services.Pam Quickshell.Services.Mpris
        set -l missing_mods (qml_missing $qs_bin $mods)
        if test (count $missing_mods) -eq 0
            d_ok "tous les modules QML sont disponibles"
        else
            d_bad "modules QML manquants : $missing_mods"
        end
        if test (count (qml_missing $qs_bin QtMultimedia)) -gt 0
            d_info "QtMultimedia absent : les fonds d'ecran video sont indisponibles (paquet qt6-multimedia)"
        end
    end

    say "Outils"
    set -l missing_tools (missing_items $required_tools)
    if test (count $missing_tools) -eq 0
        d_ok "tous les outils requis sont installes"
    else
        d_bad "outils manquants (paquets) : $missing_tools"
    end
    if command -q fish
        d_ok "fish "(fish --version | string match -r '\d+\.\d+\.\d+')
    end

    say "Services"
    for u in NetworkManager bluetooth upower power-profiles-daemon
        if systemctl is-active --quiet $u.service 2>/dev/null
            d_ok "$u actif"
        else if systemctl cat $u.service >/dev/null 2>&1
            d_bad "$u est installe mais inactif : sudo systemctl enable --now $u"
        else
            d_info "$u n'est pas installe"
        end
    end
    for u in pipewire wireplumber
        if systemctl --user is-active --quiet $u.service 2>/dev/null
            d_ok "$u actif"
        else if systemctl --user cat $u.service >/dev/null 2>&1
            d_bad "$u est inactif : systemctl --user enable --now $u"
        else
            d_info "$u n'est pas gere par systemd (ignore)"
        end
    end
    for n in dunst mako swaync
        pgrep -x $n >/dev/null 2>&1; and d_bad "$n tourne et prend le nom D-Bus des notifications : arrete-le (systemctl --user disable --now $n)"
    end

    say "Installation"
    if test -f $qs_dst/shell.qml
        d_ok "shell installe dans $qs_dst"
        set -l changed
        for e in $managed
            test -e $repo/$e; or continue
            diff -rq $repo/$e $qs_dst/$e >/dev/null 2>&1; or set -a changed $e
        end
        if test (count $changed) -eq 0
            d_ok "l'installation est identique au depot"
        else
            d_info "different du depot : $changed (relance setup.fish pour mettre a jour)"
        end
    else
        d_bad "$qs_dst/shell.qml est absent : lance setup.fish"
    end
    test -f $qs_dst/tools/quickintosh-start; and d_ok "lanceur de demarrage present"; or d_bad "tools/quickintosh-start est absent de l'installation"
    test -f $qs_dst/ui/lockscreen/pam.d/quickintosh-lock; and d_ok "configuration PAM de l'ecran de verrouillage presente"; or d_bad "ui/lockscreen/pam.d/quickintosh-lock est absent"
    if command -q fc-list; and fc-list 2>/dev/null | grep -qi "SF Pro"
        d_ok "police SF Pro installee"
    else
        d_bad "police SF Pro introuvable (fc-list) : lance setup.fish"
    end
    test -d $icons_dst/MacTahoe-dark; and d_ok "theme d'icones MacTahoe-dark"; or d_bad "theme d'icones MacTahoe-dark absent de $icons_dst"
    test -d $icons_dst/MacOS-Tahoe-Cursor; and d_ok "curseur MacOS-Tahoe-Cursor"; or d_bad "curseur MacOS-Tahoe-Cursor absent de $icons_dst"

    say "Etat du shell"
    if qs_running
        d_ok "Quickshell tourne"
    else
        d_bad "Quickshell ne tourne pas : sh $qs_dst/tools/quickintosh-start"
    end
    if test -f $log
        set -l errs (grep -E 'ERROR|FATAL|invalid object|Segmentation|giving up' $log | tail -5)
        if test (count $errs) -eq 0
            d_ok "aucune erreur grave dans $log"
        else
            d_bad "erreurs recentes dans $log :"
            for l in $errs
                msg "         $l"
            end
        end
    else
        d_info "pas encore de journal ($log)"
    end
    if command -q lspci
        for l in (lspci 2>/dev/null | grep -Ei 'vga|3d controller|display controller')
            d_info "carte graphique : "(string replace -r '^\S+ ' '' -- $l)
        end
    end

    echo
    if test $doctor_bad -eq 0
        say "Aucun probleme detecte."
    else
        say "$doctor_bad probleme(s) a regler."
        return 1
    end
end

function ini_unset --argument-names file section key
    test -f $file; or return 0
    set -l tmp (mktemp)
    awk -F= -v s="[$section]" -v k="$key" '$0==s{f=1;print;next} /^\[/{f=0} f&&$1==k{next} {print}' $file > $tmp
    cat $tmp > $file
    rm -f $tmp
end

function baks_of --argument-names file
    find (dirname $file) -maxdepth 1 -name (basename $file).bak-'*' 2>/dev/null | sort
end

function restore_or_remove --argument-names file
    set -l baks (baks_of $file)
    if test (count $baks) -gt 0
        cp -f $baks[-1] $file; and rm -f $baks
        msg "    restaure : $file"
    else if test -e $file
        rm -f $file
        msg "    supprime : $file"
    end
end

function run_uninstall
    say "Desinstallation de Quickintosh"
    if test -e $qs_dst; and test (realpath $repo) = (realpath $qs_dst)
        msg "    le depot est le dossier du shell ($qs_dst) : desinstallation refusee pour ne pas supprimer le depot." >&2
        return 1
    end
    set -l uid (id -u)
    set -l data
    set -a data $qs_dst ~/.config/quickintosh ~/.local/state/quickintosh ~/.cache/quickintosh ~/.local/share/quickintosh ~/.config/macos-shell ~/.local/share/quickshell/battery-history.csv ~/.cache/quickshell/wallpaper_thumbs
    set -a data (find ~/.cache/quickshell -maxdepth 1 \( -name 'spotlight_*' -o -name 'clip_*.lock' \) 2>/dev/null)
    set -a data (find /tmp $XDG_RUNTIME_DIR -maxdepth 1 \( -name 'lens.png' -o -name 'qs-ai-stt-*' -o -name 'shell-gemini*' -o -name 'quickintosh-startup-lock*' \) 2>/dev/null)
    set -l themes (basename -a (find $repo/assets/icons_desktop -mindepth 1 -maxdepth 1 -type d 2>/dev/null) MacOS-Tahoe-Cursor)
    set -l present
    for p in $data $fonts_dst
        test -e $p; and set -a present $p
    end
    for t in $themes
        test -e $icons_dst/$t; and set -a present $icons_dst/$t
    end
    set -l hypr_src $repo/assets/config/hypr
    set -l hypr_rel
    for f in (find $hypr_src -type f 2>/dev/null | sort)
        set -l rel (string replace -- "$hypr_src/" "" $f)
        test -e $hypr_dst/$rel; and set -a hypr_rel $rel
    end
    if test (count $present) -eq 0; and test (count $hypr_rel) -eq 0
        msg "    rien a desinstaller dans $qs_dst"
        return 0
    end
    msg "    sera retire :"
    for p in $present
        msg "      - $p"
    end
    msg "    les reglages systeme ecrits par setup.fish (GTK, Qt, fontconfig) seront aussi restaures, et la configuration Hyprland installee sera retiree (la derniere sauvegarde est restauree si elle existe)"
    msg "    tout est supprime definitivement : tes reglages du shell, le dock, les widgets, les notes et les caches"
    ask "    Continuer ?"; or begin
        msg "    annule"
        return 0
    end
    for f in (find $repo/assets/wallpapers -maxdepth 1 -type f 2>/dev/null)
        rm -f $wallpapers_dst/(basename $f)
    end
    rmdir $wallpapers_dst 2>/dev/null
    pkill -f quickintosh-start >/dev/null 2>&1
    command -q qs; and qs -c $qs_name kill >/dev/null 2>&1
    pkill -f spotlight_clip_watch >/dev/null 2>&1
    for p in $present
        rm -rf $p
    end
    rmdir $qs_root 2>/dev/null
    msg "    fichiers du shell retires"
    command -q fc-cache; and fc-cache -f
    for f in $hypr_rel
        restore_or_remove $hypr_dst/$f
    end
    for d in (find $hypr_dst -mindepth 1 -type d -empty 2>/dev/null | sort -r)
        rmdir $d 2>/dev/null
    end
    rmdir $hypr_dst 2>/dev/null
    if command -q dconf
        set -l dk icon-theme color-scheme font-name document-font-name cursor-theme cursor-size
        set -l dv "'MacTahoe-dark'" "'prefer-dark'" "'SF Pro Text 10'" "'SF Pro Text 10'" "'MacOS-Tahoe-Cursor'" 24
        for i in (seq (count $dk))
            string match -q -- $dv[$i] (dconf read /org/gnome/desktop/interface/$dk[$i]); and dconf reset /org/gnome/desktop/interface/$dk[$i]
        end
        string match -q -- "'close,minimize,maximize:'" (dconf read /org/gnome/desktop/wm/preferences/button-layout); and dconf reset /org/gnome/desktop/wm/preferences/button-layout
        msg "    reglages GTK (dconf) reinitialises"
    end
    for f in ~/.config/qt6ct/qt6ct.conf ~/.config/kdeglobals
        set -l baks (baks_of $f)
        if test (count $baks) -gt 0
            restore_or_remove $f
        else
            string match -q MacTahoe-dark -- (ini_get $f Appearance icon_theme); and ini_unset $f Appearance icon_theme
            string match -q MacTahoe-dark -- (ini_get $f Icons Theme); and ini_unset $f Icons Theme
            string match -q '*SF Pro Text*' -- (ini_get $f Fonts general); and ini_unset $f Fonts general
        end
    end
    set -l fcf ~/.config/fontconfig/fonts.conf
    set -l fcbaks (baks_of $fcf)
    if test (count $fcbaks) -gt 0; or grep -q "SF Pro Text" $fcf 2>/dev/null
        restore_or_remove $fcf
    end
    rmdir ~/.config/fontconfig 2>/dev/null
    say "Desinstallation terminee."
end

function json_list
    set -l out
    for i in $argv
        set -a out \"$i\"
    end
    set -l joined (string join , $out)
    echo "[$joined]"
end

function run_deps_plan
    set -l os_id (os_field /etc/os-release ID)
    set -l family (detect_family "$os_id" (os_field /etc/os-release ID_LIKE))
    set -l supported false
    contains -- $family arch debian fedora; and set supported true
    set -l have
    set -l repo
    set -l skipped
    for pair in $required_tools
        set -l parts (string split -m1 : $pair)
        set -l item $parts[2]
        if have_any (string split '|' $parts[1])
            set -a have $item
        else if test $supported = true
            set -l ok 1
            for p in (pkg_for $family $item)
                pkg_available $family $p; or set ok 0
            end
            if test $ok -eq 1
                set -a repo $item
            else
                set -a skipped "$item|not available in the repositories"
            end
        else
            set -a repo $item
        end
    end
    set -l qs_present false
    for c in qs quickshell
        command -q $c; and set qs_present true
    end
    if test $qs_present = true
        set -a have quickshell
    else
        set -a repo quickshell
    end
    echo "{\"family\":\"$family\",\"supported\":$supported,\"have\":"(json_list $have)",\"repo\":"(json_list $repo)",\"skipped\":"(json_list $skipped)"}"
end

if set -q _flag_deps_plan
    run_deps_plan
    exit 0
end

mkdir -p ~/.local/share/quickintosh
echo $repo >~/.local/share/quickintosh/repo

set -l want_gui 0
if set -q _flag_gui
    set want_gui 1
else if test (count $orig_argv) -eq 0; and not set -q _flag_cli
    set want_gui 1
end
if test $want_gui -eq 1
    if command -q qs; and test -f $repo/installer.qml; and set -q WAYLAND_DISPLAY
        set -lx QUICKINTOSH_SETUP $repo/setup.fish
        exec qs -p $repo/installer.qml >/dev/null 2>&1
    end
    msg "Installateur graphique indisponible (qs, installer.qml ou session Wayland manquant) : installation en terminal."
end

if set -q _flag_doctor
    run_doctor
    exit $status
end

if set -q _flag_uninstall
    run_uninstall
    exit $status
end

if not test -f $repo/shell.qml
    msg "shell.qml introuvable dans $repo : setup.fish doit rester a la racine du depot." >&2
    exit 1
end

say "Prerequis"
set -l family unknown
set -l auto 0
set -l qs_bin

if set -q _flag_skip_deps
    msg "    ignores"
    for c in qs quickshell
        if command -q $c
            set qs_bin $c
            break
        end
    end
else
    set -l os_id (os_field /etc/os-release ID)
    set -l os_like (os_field /etc/os-release ID_LIKE)
    set family (detect_family "$os_id" "$os_like")
    contains -- $family arch debian fedora; and set auto 1
    msg "    distribution : $family"

        set -l req $required_tools
    set -l missing_req (missing_items $req)

    if test $auto -eq 1
        if test (count $missing_req) -gt 0
            msg "    outils requis manquants : $missing_req"
            if ask "    Les installer ?"
                refresh_index $family
                install_items $family $missing_req
            else
                set -a warnings "outils requis manquants : $missing_req"
            end
        end
    else
        test (count $missing_req) -gt 0; and set -a warnings "outils requis manquants : $missing_req"
    end


    for c in qs quickshell
        if command -q $c
            set qs_bin $c
            break
        end
    end
    set -l qs_ver
    set -l qs_ok 1
    if test -z "$qs_bin"
        set qs_ok 0
        msg "    Quickshell absent"
    else
        set qs_ver ($qs_bin --version 2>/dev/null | head -1 | string match -r '\d+\.\d+\.\d+')
        if test -n "$qs_ver"; and not version_ge $qs_ver 0.2.0
            set qs_ok 0
            msg "    Quickshell $qs_ver trop ancien : le shell demande 0.2.0 ou plus"
        end
    end
    if test $qs_ok -eq 0
        if test $auto -eq 1; and ask "    Installer ou mettre a jour quickshell ?"
            refresh_index $family
            install_quickshell $family "$os_id" "$os_like"
        else
            quickshell_hint $family
        end
        set qs_bin
        for c in qs quickshell
            if command -q $c
                set qs_bin $c
                break
            end
        end
        set qs_ver
        test -n "$qs_bin"; and set qs_ver ($qs_bin --version 2>/dev/null | head -1 | string match -r '\d+\.\d+\.\d+')
        if test -z "$qs_bin"; or begin; test -n "$qs_ver"; and not version_ge $qs_ver 0.2.0; end
            set -a blocking "quickshell 0.2 ou plus est requis"
        end
    end

    if test -n "$qs_bin"; and not contains -- "quickshell 0.2 ou plus est requis" $blocking
        msg "    Quickshell $qs_ver ok"
        if test "$qs_bin" != qs
            set -a warnings "la commande qs est absente (seulement $qs_bin)"
        end
        set -l mods QtQuick Quickshell QtQuick.Layouts QtQuick.Controls QtQuick.VectorImage QtQuick.Effects QtQuick.Window QtQuick.Shapes QtGraphs Qt.labs.folderlistmodel Quickshell.Io Quickshell.Wayland Quickshell.Hyprland Quickshell.Widgets Quickshell.Services.UPower Quickshell.Bluetooth Quickshell.Services.Pipewire Quickshell.Services.Notifications Quickshell.Services.SystemTray Quickshell.Services.Pam Quickshell.Services.Mpris
        set -l missing_mods (qml_missing $qs_bin $mods)
        if test (count $missing_mods) -gt 0
            msg "    modules QML manquants : $missing_mods"
            set -l items
            set -l builtin
            for m in $missing_mods
                set -l it (module_item $m)
                if test $it = quickshell
                    set -a builtin $m
                else
                    contains -- $it $items; or set -a items $it
                end
            end
            test (count $builtin) -gt 0; and set -a blocking "ton Quickshell est compile sans : $builtin"
            if test (count $items) -gt 0
                if test $auto -eq 1; and ask "    Installer les paquets Qt correspondants ?"
                    refresh_index $family
                    install_items $family $items
                else
                    msg "    paquets manquants : "(for i in $items; pkg_for $family $i; end)
                end
                set -l still
                for m in (qml_missing $qs_bin $mods)
                    contains -- $m $builtin; or set -a still $m
                end
                if test (count $still) -gt 0
                    set -a blocking "modules QML toujours manquants : $still (Qt 6.8 ou plus est necessaire pour QtGraphs et VectorImage)"
                end
            end
        else
            msg "    modules QML : tous presents"
        end
    end

    if test -d /run/systemd/system; and command -q systemctl
        if test $family != nixos
            set -l sys_off
            for u in NetworkManager bluetooth upower power-profiles-daemon
                systemctl cat $u.service >/dev/null 2>&1; or continue
                systemctl is-active --quiet $u.service; or set -a sys_off $u.service
            end
            if test (count $sys_off) -gt 0
                msg "    services systeme inactifs : $sys_off"
                if ask "    Les activer maintenant ?"
                    as_root systemctl enable --now $sys_off
                else
                    set -a warnings "services inactifs : $sys_off"
                end
            end
            set -l usr_off
            for u in pipewire.socket wireplumber.service
                systemctl --user cat $u >/dev/null 2>&1; or continue
                systemctl --user is-active --quiet $u; or set -a usr_off $u
            end
            if test (count $usr_off) -gt 0
                msg "    services utilisateur inactifs : $usr_off"
                if ask "    Les activer maintenant ?"
                    systemctl --user enable --now $usr_off
                else
                    set -a warnings "services utilisateur inactifs : $usr_off"
                end
            end
        end
    end

    set -l hv
    command -q Hyprland; and set hv (Hyprland --version 2>/dev/null | head -1 | string match -r '\d+\.\d+\.\d+')
    if test -z "$hv"
        if command -q Hyprland
            msg "    version de Hyprland illisible"
        else
            set -a warnings "Hyprland est introuvable (la config hyprlua demande 0.57 ou plus)"
        end
    else if version_ge $hv 0.57.0
        msg "    Hyprland $hv ok"
    else
        set -a warnings "Hyprland $hv : la config hyprlua (Lua) demande 0.57 ou plus"
    end
end

if set -q _flag_deps_only
    for b in $blocking
        msg "    manque : $b"
    end
    for w in $warnings
        msg "    a regarder : $w"
    end
    say "Prerequis termines."
    test (count $blocking) -eq 0; and exit 0; or exit 1
end

say "Polices"
set -l fonts (find $repo/assets/fonts -type f \( -iname '*.otf' -o -iname '*.ttf' \) 2>/dev/null | sort)
if test (count $fonts) -eq 0
    msg "    aucune police dans assets/fonts, etape ignoree"
else
    set -l conflicts
    for f in $fonts
        test -e $fonts_dst/(basename $f); and set -a conflicts (basename $f)
    end
    set -l overwrite 0
    if test (count $conflicts) -gt 0
        msg "    "(count $conflicts)" police(s) existent deja dans $fonts_dst"
        ask "    Ecraser les polices existantes ?"; and set overwrite 1
    end
    mkdir -p $fonts_dst
    set -l installed 0
    for f in $fonts
        set -l name (basename $f)
        if test -e $fonts_dst/$name; and test $overwrite -eq 0
            continue
        end
        cp -f $f $fonts_dst/$name; and set installed (math $installed + 1)
    end
    msg "    $installed police(s) installee(s), "(math (count $fonts) - $installed)" ignoree(s)"
    if test $installed -gt 0
        command -q fc-cache; and fc-cache -f $fonts_dst
    end
end

say "Fonds d'ecran"
set -l wps (find $repo/assets/wallpapers -maxdepth 1 -type f 2>/dev/null | sort)
if test (count $wps) -eq 0
    msg "    aucun fond dans assets/wallpapers, etape ignoree"
else
    mkdir -p $wallpapers_dst
    set -l wp_new 0
    for f in $wps
        set -l name (basename $f)
        test -e $wallpapers_dst/$name; and continue
        cp $f $wallpapers_dst/$name; and set wp_new (math $wp_new + 1)
    end
    msg "    $wp_new fond(s) copie(s) dans $wallpapers_dst"
end

say "Icones"
set -l themes (find $repo/assets/icons_desktop -mindepth 1 -maxdepth 1 -type d 2>/dev/null | sort)
if test (count $themes) -eq 0
    msg "    aucun theme dans assets/icons_desktop, etape ignoree"
else
    mkdir -p $icons_dst
    for t in $themes
        set -l name (basename $t)
        if test -e $icons_dst/$name; or test -L $icons_dst/$name
            if ask "    $icons_dst/$name existe deja. Le remplacer ?"
                rm -rf $icons_dst/$name
            else
                msg "    $name conserve"
                continue
            end
        end
        cp -a $t $icons_dst/$name; and msg "    $name installe"
        command -q gtk-update-icon-cache; and gtk-update-icon-cache -f -q $icons_dst/$name 2>/dev/null
    end
end

say "Curseur"
set -l cursor_src $repo/assets/MacOS-Tahoe-Cursor
if not test -d $cursor_src
    msg "    assets/MacOS-Tahoe-Cursor est absent, etape ignoree"
else
    test -d $cursor_src/cursors; or msg "    attention : $cursor_src ne contient pas de dossier cursors"
    set -l cursor_install 1
    if test -e $icons_dst/MacOS-Tahoe-Cursor; or test -L $icons_dst/MacOS-Tahoe-Cursor
        if ask "    $icons_dst/MacOS-Tahoe-Cursor existe deja. Le remplacer ?"
            rm -rf $icons_dst/MacOS-Tahoe-Cursor
        else
            set cursor_install 0
            msg "    MacOS-Tahoe-Cursor conserve"
        end
    end
    if test $cursor_install -eq 1
        mkdir -p $icons_dst
        cp -a $cursor_src $icons_dst/MacOS-Tahoe-Cursor; and msg "    MacOS-Tahoe-Cursor installe"
    end
end

say "Shell Quickshell ($qs_dst)"
set -l present
for e in $managed assets
    test -e $qs_dst/$e; and set -a present $e
end

set -l do_shell 1
set -l same_dir 0
test (realpath $repo) = (realpath $qs_dst 2>/dev/null); and set same_dir 1
if test $same_dir -eq 1
    set do_shell 0
    msg "    le depot est deja le dossier du shell : copie ignoree"
else if test (count $present) -gt 0
    msg "    deja present : $present"
        if ask "    Remplacer le code du shell ? Une sauvegarde est faite avant."
        set -l backup ~/.local/share/quickintosh/backups/shell-(date +%Y%m%d-%H%M%S)
        mkdir -p $backup
        for e in $present
            cp -a $qs_dst/$e $backup/$e
            rm -rf $qs_dst/$e
        end
        msg "    sauvegarde : $backup"
    else
        set do_shell 0
        msg "    shell conserve tel quel"
    end
end

if test $do_shell -eq 1
    mkdir -p $qs_dst
    for e in $managed
        test -e $repo/$e; and cp -r $repo/$e $qs_dst/$e
    end
    mkdir -p $qs_dst/assets
    for d in $repo/assets/*
        test -d $d; or continue
        contains -- (basename $d) $setup_only_assets; and continue
        rm -rf $qs_dst/assets/(basename $d)
        cp -r $d $qs_dst/assets/(basename $d)
    end
    for f in $repo/assets/*
        test -f $f; and cp -f $f $qs_dst/assets/
    end
    msg "    shell copie dans $qs_dst"
    set shell_replaced 1

    set -l legacy
    for e in $managed assets
        test -e $qs_root/$e; and set -a legacy $e
    end
    if test -f $qs_root/shell.qml; and test -f $qs_root/tools/quickintosh-start; and test (count $legacy) -gt 0
        set -l lbackup ~/.local/share/quickintosh/backups/legacy-(date +%Y%m%d-%H%M%S)
        mkdir -p $lbackup
        for e in $legacy
            cp -a $qs_root/$e $lbackup/$e
            rm -rf $qs_root/$e
        end
        msg "    ancienne installation a la racine de $qs_root deplacee vers $qs_dst (sauvegarde : $lbackup)"
        msg "    les autres dossiers de $qs_root sont intacts et qs -c <nom> les retrouve"
    end
    qs_running; and msg "    Quickshell tourne deja : relance-le completement pour charger la nouvelle copie."
end

say "Configuration Hyprland ($hypr_dst)"
set -l hypr_src $repo/assets/config/hypr
set -l hypr_files (find $hypr_src -type f 2>/dev/null | sort)
if test (count $hypr_files) -eq 0
    msg "    assets/config/hypr est absent, etape ignoree"
else
    set -l hypr_copied 0
    for f in $hypr_files
        set -l rel (string replace -- "$hypr_src/" "" $f)
        set -l dst $hypr_dst/$rel
        test -f $dst; and cmp -s $f $dst; and continue
        backup $dst
        mkdir -p (dirname $dst)
        cp -f $f $dst; and set hypr_copied (math $hypr_copied + 1)
    end
    msg "    $hypr_copied fichier(s) installe(s)"
end

say "Applications GTK (dconf)"
if not command -q dconf
    msg "    dconf est introuvable, etape ignoree"
else
    set -l dconf_keys /org/gnome/desktop/interface/icon-theme /org/gnome/desktop/interface/color-scheme /org/gnome/desktop/interface/font-name /org/gnome/desktop/interface/document-font-name /org/gnome/desktop/wm/preferences/button-layout /org/gnome/desktop/interface/cursor-theme /org/gnome/desktop/interface/cursor-size
    set -l dconf_vals "'MacTahoe-dark'" "'prefer-dark'" "'SF Pro Text 10'" "'SF Pro Text 10'" "'close,minimize,maximize:'" "'MacOS-Tahoe-Cursor'" 24
    set -l pending
    for i in (seq (count $dconf_keys))
        set -l cur (dconf read $dconf_keys[$i])
        if test "$cur" != "$dconf_vals[$i]"
            set -a pending $i
            msg "    $dconf_keys[$i] : "(test -n "$cur"; and echo $cur; or echo "(non defini)")" -> $dconf_vals[$i]"
        end
    end
    if test (count $pending) -eq 0
        msg "    deja a jour"
    else if ask "    Appliquer ?"
        for i in $pending
            dconf write $dconf_keys[$i] $dconf_vals[$i]
        end
        msg "    applique"
    else
        msg "    non modifie"
    end
end

say "Applications Qt (qt6ct, kdeglobals)"
command -q qt6ct; or msg "    qt6ct n'est pas installe"
set -l qt_files ~/.config/qt6ct/qt6ct.conf ~/.config/qt6ct/qt6ct.conf ~/.config/kdeglobals
set -l qt_sections Appearance Fonts Icons
set -l qt_keys icon_theme general Theme
set -l qt_values MacTahoe-dark '"SF Pro Text,10,-1,5,400,0,0,0,0,0,0,0,0,0,0,1"' MacTahoe-dark
set -l qt_pending
for i in (seq (count $qt_files))
    set -l cur (ini_get $qt_files[$i] $qt_sections[$i] $qt_keys[$i])
    if test "$cur" != "$qt_values[$i]"
        set -a qt_pending $i
        msg "    $qt_files[$i] [$qt_sections[$i]] $qt_keys[$i] : '$cur' -> '$qt_values[$i]'"
    end
end
if test (count $qt_pending) -eq 0
    msg "    deja a jour"
else if ask "    Appliquer ?"
    set -l saved
    for i in $qt_pending
        set -l f $qt_files[$i]
        if not contains -- $f $saved
            backup $f
            set -a saved $f
        end
        ini_set $f $qt_sections[$i] $qt_keys[$i] $qt_values[$i]
    end
    sh $repo/tools/quickintosh-colors dark; and msg "    palette de couleurs KDE appliquee"
    msg "    applique"
else
    msg "    non modifie"
end

say "Polices par defaut (fontconfig)"
set -l fc_file ~/.config/fontconfig/fonts.conf
set -l fc_tmp (mktemp)
printf '%s\n' '<?xml version="1.0"?>' '<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">' '<fontconfig>' '  <alias binding="same"><family>sans-serif</family><prefer><family>SF Pro Text</family></prefer></alias>' '  <alias binding="same"><family>system-ui</family><prefer><family>SF Pro Text</family></prefer></alias>' '</fontconfig>' > $fc_tmp
if test -f $fc_file; and cmp -s $fc_file $fc_tmp
    msg "    deja a jour"
else
    if test -f $fc_file
        msg "    $fc_file existe et differe :"
        diff -u $fc_file $fc_tmp | sed 's/^/        /'
    else
        msg "    $fc_file sera cree : sans-serif et system-ui pointent sur SF Pro Text"
    end
    if ask "    Appliquer ?"
        backup $fc_file
        mkdir -p (dirname $fc_file)
        cat $fc_tmp > $fc_file
        command -q fc-cache; and fc-cache -f
        msg "    applique"
    else
        msg "    non modifie"
    end
end
rm -f $fc_tmp

say "Termine."

if test (count $warnings) -gt 0
    msg "    a regarder :"
    for w in $warnings
        msg "      - $w"
    end
end

say "Lancement du shell"
if set -q _flag_no_launch
    msg "    ignore"
else if test -z "$qs_bin"
    msg "    quickshell est introuvable : shell non lance"
else if test (count $blocking) -gt 0
    msg "    shell non lance, il manque :"
    for b in $blocking
        msg "      - $b"
    end
else if test -z "$HYPRLAND_INSTANCE_SIGNATURE"
    msg "    pas dans une session Hyprland : lance $qs_bin -c $qs_name -d -n"
else
    set -l running 0
    qs_running; and set running 1
    if test $running -eq 1; and test $shell_replaced -eq 0
        msg "    Quickshell tourne deja et son code n'a pas change"
    else
        if test $running -eq 1
            $qs_bin -c $qs_name kill >/dev/null 2>&1
            for n in 1 2 3 4 5 6
                qs_running; or break
                sleep 0.5
            end
            qs_running; and pkill -u (id -u) -f -- (qs_pattern)
            sleep 0.5
        end
        nohup sh $qs_dst/tools/quickintosh-start >/dev/null 2>&1 &
        disown
        sleep 3
        if qs_running
            msg "    Quickshell lance"
        else
            msg "    Quickshell s'est arrete juste apres le lancement : lis $qs_bin -c $qs_name log" >&2
        end
    end
end
