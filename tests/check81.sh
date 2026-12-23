#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
dir=build/app/runtime
test -s "$dir/uz3.klm" && test -s "$dir/restore99.db" || { echo "Model va bazalar bilan arxiv kerak"; exit 1; }
shopt -s nullglob
files=(native/live.cc)
for f in native/ken/{lm,util,util/double-conversion}/*.cc; do
 case "$f" in *_test*|*_main*|*test_*) continue;; esac
 files+=("$f")
done
g++ -std=c++17 -DNDEBUG -DKENLM_MAX_ORDER=6 -Inative/ken -O2 -fPIC -shared "${files[@]}" -pthread -o "$dir/usk_ken.so"
for t in r82 golden82 autostart22 startup_panel22 session_window_retry office_retry spelling_defaults unlock812 space811 r81 windows_routes repair integration9 v8 morph6 live_check r8_core r8_health r8_space test_keyboard documents validate selection_test session_recovery ppt74 r73 idle71 send_r7 rapid fixes91 r72 office_v4 stress74;do python -B "tests/$t.py"; done
