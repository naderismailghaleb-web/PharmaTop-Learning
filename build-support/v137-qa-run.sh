#!/usr/bin/env bash
set -u
set +e
QA="$RUNNER_TEMP/pt-qa"
mkdir -p "$QA"
adb shell getprop ro.build.version.release > "$QA/android.txt"
adb shell wm size >> "$QA/android.txt"
adb shell wm density >> "$QA/android.txt"
adb shell dumpsys webviewupdate >> "$QA/android.txt"
adb wait-for-device || exit 1
adb shell wm size 720x1600 || true
adb shell wm density 280 || true
adb shell input keyevent 82 || true
free -m > "$QA/host-memory-start.txt"
adb shell svc wifi disable || true
adb shell svc data disable || true
adb logcat -v threadtime > "$QA/continuous-logcat.txt" 2>&1 &
LOGPID=$!
trap 'kill "$LOGPID" 2>/dev/null || true' EXIT
adb install --no-incremental -r PharmaTop-Learning.apk > "$QA/install-release.log" 2>&1 || exit 1
if [ "${PT_QA_LEGACY:-0}" = 1 ]; then
 maestro test --format junit --output "$QA/legacy.xml" --debug-output "$QA/legacy-debug" source/PharmaTop-Learning/tests/maestro/00-legacy-webview.yaml > "$QA/legacy.log" 2>&1
 LEGACY=$?
 printf 'Legacy WebView gate=%s\n' "$LEGACY" | tee "$QA/status.txt"
 exit "$LEGACY"
fi
python3 source/PharmaTop-Learning/tests/maestro/adb_probe.py > "$QA/adb-probe.log" 2>&1
ADBPROBE=$?
printf 'ADB probe=%s\n' "$ADBPROBE" | tee "$QA/adb-status.txt"
adb shell am force-stop co.pharmatop.learning || true
maestro test --format junit --output "$QA/release.xml" --debug-output "$QA/release-debug" source/PharmaTop-Learning/tests/maestro/01-release.yaml > "$QA/release.log" 2>&1
RELEASE=$?
adb get-state > "$QA/device-after-release.txt" 2>&1 || true
free -m > "$QA/host-memory-after-release.txt"
adb uninstall co.pharmatop.learning > "$QA/uninstall.log" 2>&1 || exit 1
adb install --no-incremental source/PharmaTop-Learning/app/build/outputs/apk/debug/app-debug.apk > "$QA/install-fixture.log" 2>&1 || exit 1
maestro test --format junit --output "$QA/student.xml" --debug-output "$QA/student-debug" source/PharmaTop-Learning/tests/maestro/02-student.yaml > "$QA/student.log" 2>&1
STUDENT=$?
free -m > "$QA/host-memory-end.txt"
adb logcat -d -s AndroidRuntime:E > "$QA/android-crashes.txt" 2>&1 || true
printf 'Release navigation=%s\nSynthetic student=%s\n' "$RELEASE" "$STUDENT" | tee "$QA/status.txt"
test "$RELEASE" -eq 0 && test "$STUDENT" -eq 0
