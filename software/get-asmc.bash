#!/usr/bin/env bash
#
# Asmc 2.40.13 (Official) portable app
#

set -e


app_settings() {
    NAME="asmc"
    VERSION="2.40.13"
    PORT="linux64-x86"
    COMMIT="00493a9ec3c1004fe290d98f1f0496e4bce5dd96"

    APP_DIRECTORY="${NAME}_$VERSION-$PORT"
    APP_FILES="
        https://github.com/nidud/asmc/raw/$COMMIT/bin/asmc64
    "
    APP_SHELL="
        touch -d `curl -s https://api.github.com/repos/nidud/asmc/commits/$COMMIT | \
            grep -m1 date | cut -f4 -d'"'` asmc64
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
