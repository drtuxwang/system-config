#!/usr/bin/env bash
#
# FreeCol 1.2.0 (Official) bubblewrap portable app
# - Requires: bwrap (Bubblewrap) and Java
#

set -e


app_settings() {
    NAME="freecol"
    VERSION="1.2.0"
    PORT="generic"

    APP_DIRECTORY="${NAME}_$VERSION-$PORT"
    APP_FILES="
        https://sourceforge.net/projects/freecol/files/freecol/freecol-$VERSION/freecol-$VERSION.zip/download
    "
    APP_SHELL="
        7z x download
        rm freecol/freecol
        mv freecol/* .
    "
    APP_REMOVE="
        download
        freecol/
        *.pdf
        freecol.*
    "
    APP_START="FreeCol.jar"
    APP_LINK="freecol"
}

app_start() {
    MYDIR=$(realpath "${0%/*}")
    [ "${_SANDBOX_PARENT:-}" ] && exec "$MYDIR/$APP_START" "$@"
    [ -d "$HOME/.config/freecol" ] && mkdir -p "$HOME/.config/freecol"
    [ -d "$HOME/.local/share/freecol" ] && mkdir -p "$HOME/.local/share/freecol"
    exec /usr/bin/bwrap \
        --ro-bind / / \
        --tmpfs /home \
        --tmpfs /media \
        --tmpfs /mnt \
        --tmpfs /tmp \
        --dev dev \
        --dev-bind-try /dev/dri /dev/dri \
        --bind-try /run/user/$(id -u)/pulse /run/user/$(id -u)/pulse \
        --bind-try "$HOME/.config/freecol" "$HOME/.config/freecol" \
        --bind-try "$HOME/.local/share/freecol" "$HOME/.local/share/freecol" \
        -- java "$MYDIR/$APP_START" net.sf.freecol.FreeCol --freecol-data "$MYDIR/data" "$@"
}


source "${0%/*}/setup-software.bash" "$@" app_settings
