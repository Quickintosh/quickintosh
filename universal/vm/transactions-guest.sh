set -euo pipefail
# Only run in an explicitly marked disposable guest.
test "$(cat /sys/class/dmi/id/product_serial)" = qi-disposable
test "$(id -u)" = 0
test ! -e /opt/quickintosh
test ! -e /var/lib/quickintosh
test ! -e /opt/qi-rt
if ! grep -Eq '^ID="?nixos"?$' /etc/os-release; then test ! -e /nix/store; fi
cd /mnt/qi
accounts() {
    if ! grep -Eq '^ID="?nixos"?$' /etc/os-release; then
        /bin/bash /mnt/qi/accounts-guest.sh "$1"
    fi
}
echo QI_PREPARING_ACCOUNTS
accounts prepare
echo QI_STARTING_FEED
echo 1 >/run/qi-feed
./feed >/run/qi-log 2>&1 &
server=$!
for _ in {1..60}; do
    if (echo > /dev/tcp/127.0.0.1/18714) 2>/dev/null; then break; fi
    kill -0 "$server"
    sleep 1
done
echo QI_STARTING_INSTALL
if [[ -n ${APT_CONFIG:-} ]]; then
    ./installer install --yes >/run/qi-install.log
    command -v pkexec
    echo QI_PACKAGES_SUCCESS
else
    ./installer install --yes --skip-packages >/run/qi-install.log
fi
helper=/opt/quickintosh/bin/quickintosh-update
"$helper" diagnose
"$helper" status | grep -F '"installed":"2026.12.13.1"'
accounts pam
echo 2 >/run/qi-feed
"$helper" check | grep -F '"version":"2026.12.13.2"'
reject_update() {
    if "$helper" update --yes >/run/qi-out 2>/run/qi-error; then exit 1; fi
    cat /run/qi-error
    grep -Fq "$1" /run/qi-error
    "$helper" diagnose
    "$helper" status | grep -F '"installed":"2026.12.13.1"'
}
downloads=/var/lib/quickintosh/downloads
mount -t tmpfs -o size=8m tmpfs "$downloads"
reject_update "insufficient space: $downloads"
umount "$downloads"
echo QI_SPACE_SUCCESS
echo offline >/run/qi-fault
reject_update '503'
echo corrupt >/run/qi-fault
reject_update 'SHA-256 mismatch'
echo truncate >/run/qi-fault
reject_update 'unexpected EOF'
parts=("$downloads"/*.part)
test "${#parts[@]}" = 1
test "$(stat -c %s "${parts[0]}")" = 32
rm /run/qi-fault
if echo failed | "$helper" update-live; then exit 1; fi
"$helper" status | grep -F '"installed":"2026.12.13.1"'
grep -F 'runtime-9902.pack bytes=32-' /run/qi-log
test ! -e "${parts[0]}"
echo QI_RESUME_SUCCESS
echo ready | "$helper" update-live | grep -Fx '@try 2026.12.13.2'
"$helper" status | grep -F '"installed":"2026.12.13.2"'
probe=/opt/quickintosh/runtime/22222222222222222222222222222222-vm-probe/version
echo damage >"$probe"
echo damage >/opt/quickintosh/current/manifest.json
if "$helper" diagnose; then exit 1; fi
"$helper" repair
test "$(cat "$probe")" = 2
"$helper" diagnose
"$helper" rollback
"$helper" status | grep -F '"installed":"2026.12.13.1"'
"$helper" diagnose
"$helper" uninstall
for path in /opt/quickintosh /var/lib/quickintosh /opt/qi-rt; do
    test ! -e "$path" && test ! -L "$path" || exit 1
done
accounts verify
accounts removed
kill "$server"
cat /run/qi-log
echo QI_TRANSACTION_SUCCESS
