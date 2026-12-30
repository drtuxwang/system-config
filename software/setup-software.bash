#!/usr/bin/env bash
#
# Setup software directories
# - Download and setup Linux portable apps
# - Download and setup Windows portable apps
# - Download and setup source code
#
# Copyright GPL v2: 2026 By Dr Colin Kong
#

set -u


defaults_settings() {
    APP_DIRECTORY=/unknown
    APP_FILES=
    APP_UNPACK=
    APP_REMOVE=
    APP_SHELL=
    APP_START=
    APP_LINK=
}

check_files () {
    for FILE in $APP_FILES
    do
        case $FILE in
        *://*)
            timeout 5 wget --spider --quiet "$FILE" || echo "ERROR: $FILE"
            ;;
        */*)
            [ -f "$FILE" ] || echo "ERROR: $FILE"
            ;;
        *)
            echo "Missing: Downloads/${0##*/}/$FILE"
            exit 1
            ;;
        esac
    done
}

get_files() {
    for FILE in $APP_FILES
    do
        echo -e "\033[33m=> $FILE\033[0m"
        [ -f "${FILE##*/}" ] && continue
        case $FILE in
        *://*)
            wget --timestamping "$FILE" || exit 1
            ;;
        */*)
            cp -p "$FILE" .
            ;;
        *)
            echo "Missing: Downloads/${0##*/}/$FILE"
            exit 1
            ;;
        esac
    done
}

unpack_file() {
    echo -e "\033[33m=> $1\033[0m"
    case $1 in
    *.deb)
        rm -f control.tar.* data.tar.* debian-binary
        ar x $1 || exit 1
        tar xf data.tar.* || exit 1
        rm -f control.tar.* data.tar.* debian-binary
        ;;
    *.tar*)
        tar xf $1 || exit 1
        ;;
    *.AppImage|*.zip)
        7z x -y -snld $1 || exit 1
        ;;
    *)
        cp -p "$1" .
        ;;
    esac
}

remove_file() {
    if [ -d "$1" ]
    then
        echo -e "\033[33m=> rm -r $1/\033[0m"
        rm -r $1 || exit 1
    elif [ -f "$1" ]
    then
        echo -e "\033[33m=> rm -r $1\033[0m"
        rm -r $1 || exit 1
    fi
}

prepare_files() {
    for FILE in $APP_FILES
    do
        unpack_file "../Downloads/${0##*/}/${FILE##*/}"
    done
    for FILE in $APP_UNPACK
    do
        unpack_file $FILE
    done
    if [ "$APP_SHELL" ]
    then
        echo -e "\033[33m=> #!/usr/bin/env bash\033[0m"
        echo "$APP_SHELL" | bash -ex || exit 1
    fi
    for FILE in $APP_REMOVE
    do
        remove_file "${FILE%/}"
    done
}

prepare_start() {
    echo -e "\033[33m=> du -k $APP_DIRECTORY\033[0m"
    du -k $APP_DIRECTORY | sort -k 2

    if [ "$APP_START" ]
    then
        echo -e "\033[33m=> $APP_DIRECTORY/$APP_START\033[0m"
        for LINK in $APP_LINK
        do
            if [ "${APP_START##*/}" = "$APP_START" ]
            then
                echo -e "\033[33m=> $APP_DIRECTORY/${LINK##*/}\033[0m"
                sed -e "s/^source/##source/" "$0" > "$APP_DIRECTORY/${LINK##*/}"
                echo "$APP_SETTINGS && app_start \"\$@\"" >> "$APP_DIRECTORY/${LINK##*/}"
                chmod ugo+x "$APP_DIRECTORY/${LINK##*/}"
                touch -r "$APP_DIRECTORY/$APP_START" "$APP_DIRECTORY/${LINK##*/}"
            else
                echo -e "\033[33m=> $APP_DIRECTORY/${APP_START##*/}\033[0m"
                sed -e "s/^source/##source/" "$0" > "$APP_DIRECTORY/${APP_START##*/}"
                echo "$APP_SETTINGS && app_start \"\$@\"" >> "$APP_DIRECTORY/${APP_START##*/}"
                chmod ugo+x "$APP_DIRECTORY/${APP_START##*/}"
                touch -r "$APP_DIRECTORY/$APP_START" "$APP_DIRECTORY/${APP_START##*/}"
                if [ "$LINK" != "${APP_START##*/}" ]
                then
                    echo -e "\033[33m=> $APP_DIRECTORY/$LINK\033[0m"
                    ln -sf "${APP_START##*/}" "$APP_DIRECTORY/$LINK"
                    touch -h -r "$APP_DIRECTORY/$APP_START" "$APP_DIRECTORY/$LINK"
                fi
            fi
        done
    fi

    PATH=../bin:$PATH fmod -R "$APP_DIRECTORY" > /dev/null 2>&1
    EMPTY=$(find "$APP_DIRECTORY" -type d -empty)
    [ "$EMPTY" ] && du -sk $EMPTY && exit 1
    echo -e "\033[33m=> DONE!\033[0m"
}

create_app() {
    umask 022

    mkdir -p "Downloads/${0##*/}"
    pushd "Downloads/${0##*/}"
    get_files
    popd

    rm -rf "$APP_DIRECTORY.part"
    mkdir "$APP_DIRECTORY.part" || exit 1
    pushd "$APP_DIRECTORY.part"
    prepare_files
    popd

    rm -rf "$APP_DIRECTORY"
    mv "$APP_DIRECTORY.part" "$APP_DIRECTORY"
    prepare_start
}


case ${1:-} in
-c|-check|--check)
    shift
    for APP_SETTINGS in $*
    do
        defaults_settings
        $APP_SETTINGS
        check_files
    done
    ;;
*)
    for APP_SETTINGS in $*
    do
        defaults_settings
        $APP_SETTINGS
        create_app
    done
    ;;
esac
