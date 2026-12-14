# Only the disposable Debian guest can access this restricted archive forward.
set -euo pipefail
test "$(cat /sys/class/dmi/id/product_serial)" = qi-disposable
grep -Eq '^ID="?debian"?$' /etc/os-release
grep -q '^VERSION_CODENAME=trixie$' /etc/os-release
test -r /usr/share/keyrings/debian-archive-keyring.gpg
for device in /sys/class/net/*; do
    if [[ ${device##*/} != lo ]]; then iface=${device##*/}; break; fi
done
ip link set "$iface" up
ip address replace 10.0.2.15/24 dev "$iface"
cat >/run/qi-archive.list <<'SOURCES'
deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] http://10.0.2.100:8080/debian trixie main
deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] http://10.0.2.100:8080/debian-security trixie-security main
SOURCES
cat >/run/qi-apt.conf <<'CONF'
Dir::Etc::sourcelist "/run/qi-archive.list";
Dir::Etc::sourceparts "-";
Acquire::Languages "none";
Acquire::Retries "3";
Acquire::http::Pipeline-Depth "0";
CONF
export APT_CONFIG=/run/qi-apt.conf DEBIAN_FRONTEND=noninteractive
