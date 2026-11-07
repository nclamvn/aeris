#!/system/bin/sh
set -eu
test "$#" -eq 2
g3_dir=${0%/*}
export CLASSPATH="$g3_dir/native-g3.jar"
exec /system/bin/app_process /system/bin AndroidG3Native FENCE "$g3_dir/plan.json" "$2" "$g3_dir/native-g3.jar"
