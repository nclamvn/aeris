#!/system/bin/sh
# Fixed one-shot diagnostic. Guest scratch lives outside package evidence.
set -eu
[ "$#" = 7 ]
dir=${0%/*}
[ "$0" = "$dir/probe.sh" ]
case "$dir" in /data/local/tmp/aeris-fence13-*) ;; *) exit 70 ;; esac
boot=$1 dev=$2 ino=$3 holder_nonce=$4 contender_nonce=$5 after_nonce=$6 scope=$7
[ "$dir" = "/data/local/tmp/aeris-fence13-$scope" ]
package=vn.rtr.aeris.betasim09
root=/data/user/0/$package/files
uid=10141
[ "$(id -u)" = 0 ]
holder_pid=
other_pid=
reap() {
    if [ -n "$1" ]; then
        kill -KILL "$1" 2>/dev/null || :
        wait "$1" 2>/dev/null || :
    fi
}
trap 'reap "$holder_pid"; reap "$other_pid"' EXIT
trap 'exit 71' HUP INT TERM
launch() {
    exec /system/bin/run-as "$package" /system/bin/env "CLASSPATH=$dir/fence13.jar" \
        /system/bin/app_process /system/bin AndroidFence13 "$1" "$package" "$root" "$uid" "$boot" "$dev" "$ino" "$2"
}
emit() {
    printf 'BEGIN %s %s\n' "$1" "$2"
    printf 'O '
    base64 < "$dir/$1.out" | tr -d '\n'
    printf '\nE '
    base64 < "$dir/$1.err" | tr -d '\n'
    printf '\nEND %s\n' "$1"
}
wait_owned() {
    count=0
    while kill -0 "$1" 2>/dev/null; do
        if [ "$count" -ge 450 ]; then
            reap "$1"
            return 74
        fi
        count=$((count + 1))
        sleep 0.01
    done
    wait "$1"
}
(launch HOLD "$holder_nonce") > "$dir/holder.out" 2> "$dir/holder.err" &
holder_pid=$!
# Wait for the actual lock-acquired line, within one bounded readiness loop.
count=0
while ! grep -q "^FENCE13 $holder_nonce HOLD ACQUIRED " "$dir/holder.out"; do
    if ! kill -0 "$holder_pid" 2>/dev/null || [ "$count" -ge 120 ]; then
        reap "$holder_pid"
        holder_pid=
        emit holder 72
        exit 72
    fi
    count=$((count + 1))
    sleep 0.01
done
(launch CONTEND "$contender_nonce") > "$dir/contender.out" 2> "$dir/contender.err" &
other_pid=$!
wait_owned "$other_pid" && contender_rc=0 || contender_rc=$?
other_pid=
wait_owned "$holder_pid" && holder_rc=0 || holder_rc=$?
holder_pid=
if [ "$holder_rc" -ne 0 ] || [ "$contender_rc" -ne 3 ]; then
    emit holder "$holder_rc"
    emit contender "$contender_rc"
    exit 73
fi
(launch CONTEND "$after_nonce") > "$dir/after.out" 2> "$dir/after.err" &
other_pid=$!
wait_owned "$other_pid" && after_rc=0 || after_rc=$?
other_pid=
emit holder "$holder_rc"
emit contender "$contender_rc"
emit after "$after_rc"
