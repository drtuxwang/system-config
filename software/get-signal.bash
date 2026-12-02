#!/usr/bin/env bash
#
# Signal Latest portable app
#

set -e


app_settings() {
    NAME="signal"
    VERSION="latest"
    PORT="linux64-x86"

    APP_DIRECTORY="${NAME}_$VERSION-$PORT"
    APP_FILES="
        https://updates.signal.org/desktop/signal-desktop.AppImage
    "
    APP_REMOVE="
        locales/
        signal-desktop.desktop
        signal-desktop.png
        usr/share/icons/
    "
    APP_START="signal-desktop"
    APP_LINK="signal"
}

app_start() {
    MYDIR=$(realpath "${0%/*}")
    "$MYDIR/$APP_START" "$@"
}


source "${0%/*}/setup-software.bash" "$@" app_settings
