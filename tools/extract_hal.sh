#!/usr/bin/env bash
# extract_hal.sh — pull the boot_control HAL binaries from YOUR OWN device.
#
# These files are part of the vendor/system firmware shipped with the device.
# They are NOT redistributed in this repository; you have to take them from
# the unit you are working on (root adb, or TWRP — both work).
#
# Usage:
#   tools/extract_hal.sh [output_dir]
#   default output_dir: hal/
#
# Requires: adb on PATH, device connected (Android with root, or TWRP).

set -u
OUT="${1:-hal}"
ADB="${ADB:-adb}"
mkdir -p "$OUT"

DEST=$(dirname "$0")/..
# expected sha256 of the files this repo was developed against
HASHFILE="$DEST/hal/SHA256SUMS"

pull_first() {
  local name="$1"; shift
  for p in "$@"; do
    if "$ADB" shell "ls $p" >/dev/null 2>&1; then
      echo "[+] $name  <-  $p"
      "$ADB" pull "$p" "$OUT/$name" >/dev/null 2>&1 && return 0
    fi
  done
  echo "[!] $name not found. tried: $*" >&2
  return 1
}

echo "== devices =="
"$ADB" devices -l

echo "== try root adb (TWRP is already root; Android needs su/magisk) =="
"$ADB" shell "su -c id" 2>/dev/null | head -1 || true

pull_first "bootctrl.trinket.so" \
  /vendor/lib64/hw/bootctrl.trinket.so \
  /system/lib64/hw/bootctrl.trinket.so \
  /vendor/lib64/hw/bootctrl.qcom.so \
  /system/lib64/hw/bootctrl.qcom.so || true

pull_first "android.hardware.boot@1.0-impl.so" \
  /vendor/lib64/hw/android.hardware.boot@1.0-impl.so \
  /system/lib64/hw/android.hardware.boot@1.0-impl.so || true

pull_first "android.hardware.boot@1.0-service" \
  /vendor/bin/hw/android.hardware.boot@1.0-service \
  /system/bin/hw/android.hardware.boot@1.0-service || true

pull_first "librecovery_updater_msm.so" \
  /vendor/lib64/librecovery_updater_msm.so \
  /system/lib64/librecovery_updater_msm.so || true

pull_first "libhwbinder.so" \
  /system/lib64/libhwbinder.so \
  /vendor/lib64/libhwbinder.so || true

pull_first "libion.so" \
  /system/lib64/libion.so \
  /vendor/lib64/libion.so || true

echo
echo "== result =="
ls -l "$OUT" 2>/dev/null

if [ -f "$HASHFILE" ] && command -v sha256sum >/dev/null 2>&1; then
  echo
  echo "== sha256 check against $HASHFILE =="
  ( cd "$OUT" && sha256sum -c "$HASHFILE" 2>/dev/null || true )
else
  echo "(no sha256sum / no expected hash list — verify manually)"
fi

echo
echo "Done. If files are missing, the device firmware layout differs;"
echo "search the device manually:"
echo "  adb shell 'find /vendor /system -name \"bootctrl*\" -o -name \"*boot@1.0*\"'"
