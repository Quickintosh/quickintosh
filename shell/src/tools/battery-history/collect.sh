#!/usr/bin/env bash
# Keep one rolling CSV for both battery charts. Never expose a partial rewrite.
set -eu
export LC_ALL=C

read_battery() {
    local device key value rest
    while IFS= read -r device; do
        [[ ${device,,} == *bat* ]] || continue
        state=unknown
        while read -r key value rest; do
            case ${key,,} in
                state:) state=${value:-unknown} ;;
                percentage:) [[ $value =~ ^([0-9]+) ]] && percent=${BASH_REMATCH[1]} ;;
            esac
        done < <(upower -i "$device" 2>/dev/null)
        [[ -z ${percent:-} ]] || return 0
    done < <(upower -e 2>/dev/null)
    return 1
}

percent=
read_battery || exit 0
screen=1
if hyprctl monitors -j 2>/dev/null | jq -e 'type == "array" and all(.[]; .dpmsStatus == false)' >/dev/null 2>&1; then
    screen=0
fi

file=${1:-"$HOME/.local/share/quickshell/battery-history.csv"}
directory=${file%/*}
[[ $directory != "$file" ]] || directory=.
mkdir -p -- "${directory:-/}"
if command -v flock >/dev/null; then
    exec 9>"$file.lock"
    flock 9
fi
draft=$(mktemp -- "$file.XXXXXXXX")
trap 'rm -f -- "$draft"' EXIT
now=$EPOCHSECONDS
{
    printf '%s\n' timestamp,percent,state,screen_on
    if [[ -s $file ]]; then
        # Samples predating display tracking count as screen-on.
        awk -F, -v oldest="$((now - 864000))" '
            NF >= 3 && $1 ~ /^[0-9]+$/ && $1 >= oldest {
                print $0 (NF == 3 ? ",1" : "")
            }' < "$file"
    fi
    printf '%s,%s,%s,%s\n' "$now" "$percent" "$state" "$screen"
} > "$draft"
mv -f -- "$draft" "$file"
