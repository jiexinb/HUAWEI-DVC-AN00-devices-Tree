#!/usr/bin/env bash
#
# Convert the TWRP-built recovery.img into a ramdisk-only image that is safe to
# flash to THIS device's "recovery_ramdisk" partition (32 MiB, header v0, kernel_size=0).
#
# The stock kernel + cmdline live in the separate "recovery" partition and must
# NOT be touched. Only the ramdisk is replaced.
#
# Usage:
#   bash split_ramdisk.sh <built_recovery.img> <stock_recovery_ramdisk.img> [out.img]
#
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
BOOT="$HERE/tools/bootimg.py"

REC="${1:?built recovery.img}"
STOCK="${2:?stock recovery_ramdisk.img (device dump)}"
OUT="${3:-recovery_ramdisk_twrp.img}"

W="$(mktemp -d)"
trap 'rm -rf "$W"' EXIT

echo "[*] unpacking built recovery.img"
python3 "$BOOT" unpack "$REC" "$W"

# We only keep the ramdisk. Drop kernel/second/dtbo/dtb so the template's
# kernel_size=0 and header stay unchanged.
rm -f "$W/kernel" "$W/second" "$W/recovery_dtbo" "$W/dtb"

RSZ=$(stat -c%s "$W/ramdisk.cpio.gz")
echo "[*] TWRP ramdisk (compressed): $RSZ bytes"
if [ "$RSZ" -gt 33554432 ]; then
  echo "ERROR: ramdisk exceeds 32 MiB recovery_ramdisk partition" >&2
  exit 1
fi

echo "[*] repacking into stock recovery_ramdisk template"
python3 "$BOOT" repack "$STOCK" "$W" "$OUT"

echo "[+] done: $OUT"
echo "    flash only this to recovery_ramdisk:"
echo "      fastboot flash recovery_ramdisk $OUT"
