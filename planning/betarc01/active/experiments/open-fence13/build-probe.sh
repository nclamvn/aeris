#!/bin/sh
set -eu
cd "$(dirname "$0")"
unset JAVA_TOOL_OPTIONS JDK_JAVA_OPTIONS _JAVA_OPTIONS
JAVA_HOME=/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home
export JAVA_HOME
SDK=/opt/homebrew/share/android-commandlinetools
TMP=$(mktemp -d ./open13-build-XXXXXX)
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
"$JAVA_HOME/bin/javac" --release 8 -cp "$SDK/platforms/android-37.0/android.jar" -d "$TMP" LockProbe.java AndroidFence13.java
"$SDK/build-tools/36.0.0/d8" --release --min-api 26 --lib "$SDK/platforms/android-37.0/android.jar" \
    --output "$TMP" "$TMP"/LockProbe*.class "$TMP/AndroidFence13.class"
"$JAVA_HOME/bin/jar" --create --file "$TMP/fence13.jar" --no-manifest --date=2020-01-01T00:00:00Z -C "$TMP" classes.dex
mv "$TMP/fence13.jar" fence13.jar
