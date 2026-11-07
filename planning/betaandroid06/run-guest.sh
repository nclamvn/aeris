#!/system/bin/sh
set -eu
[ "$#" = 4 ]
dir=${0%/*}
[ "$0" = "$dir/run.sh" ]
case "$dir" in /data/local/tmp/aeris-recovery06-????????????????????????????????) ;; *) exit 70 ;; esac
[ "$(id -u)" = 0 ]
exec /system/bin/run-as vn.rtr.aeris.betasim09 /system/bin/env "CLASSPATH=$dir/recovery06.jar" \
    /system/bin/app_process /system/bin AndroidRecovery06 RECOVER "$dir/plan.record" \
    "$1" "$2" "$3" "$dir/recovery06.jar" "$4"
