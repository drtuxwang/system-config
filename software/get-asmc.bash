#!/usr/bin/env bash
#
# Asmc 2.40.13 (Official) portable app
#

set -e


app_settings() {
    NAME="asmc"
    VERSION="2.40.13"
    PORT="linux64-x86"

    APP_DIRECTORY="${NAME}_$VERSION-$PORT"
    APP_FILES="
        https://github.com/nidud/asmc/raw/00493a9ec3c1004fe290d98f1f0496e4bce5dd96/bin/asmc64
    "
    APP_SHELL="
        chmod 755 asmc64
    "
    APP_START="asmc64"
    APP_LINK="asmc"
}

app_start() {
    MYDIR=$(realpath "${0%/*}")
    exec "$MYDIR/$APP_START" "$@"
}


source "${0%/*}/setup-software.bash" "$@" app_settings
