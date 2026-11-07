#!/bin/sh
set -eu
cd "$(dirname "$0")"
unset JAVA_TOOL_OPTIONS JDK_JAVA_OPTIONS _JAVA_OPTIONS
JAVA_HOME=/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home
export JAVA_HOME
SDK=/opt/homebrew/share/android-commandlinetools
TASK_SCRATCH=$(mktemp -d ./codex-tmp-recovery06-build-XXXXXX)
trap 'rm -rf "$TASK_SCRATCH"' EXIT HUP INT TERM
"$JAVA_HOME/bin/javac" --release 8 -cp "$SDK/platforms/android-37.0/android.jar" -d "$TASK_SCRATCH" RecoveryCore06.java AndroidRecovery06.java
"$SDK/build-tools/36.0.0/d8" --release --min-api 26 --lib "$SDK/platforms/android-37.0/android.jar" --output "$TASK_SCRATCH" "$TASK_SCRATCH"/*.class
"$JAVA_HOME/bin/jar" --create --file "$TASK_SCRATCH/recovery06.jar" --no-manifest --date=2020-01-01T00:00:00Z -C "$TASK_SCRATCH" classes.dex
[ ! -e recovery06.jar ]
mv "$TASK_SCRATCH/recovery06.jar" recovery06.jar
