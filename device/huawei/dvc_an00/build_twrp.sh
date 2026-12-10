#!/usr/bin/env bash
#
# Build TWRP for Huawei DVC-AN00 on a machine with >=16 GB RAM and >=150 GB free disk.
# (This sandbox cannot run an AOSP/TWRP build: only 4 GB RAM / ~24 GB disk.)
#
# Usage:
#   1) put this folder at:  <twrp-tree>/device/huawei/dvc_an00
#      (or copy it there after repo sync, as shown below)
#   2) run:  bash build_twrp.sh
#
set -euo pipefail

TWRP_BRANCH="${TWRP_BRANCH:-twrp-10.0-deprecated}"
MANIFEST="${MANIFEST:-https://github.com/minimal-manifest-twrp/platform_manifest_twrp_omni}"
TREE="${TREE:-$HOME/twrp}"
JOBS="${JOBS:-$(nproc)}"
HERE="$(cd "$(dirname "$0")" && pwd)"

mkdir -p "$TREE"
cd "$TREE"

if [ ! -d .repo ]; then
  repo init --depth=1 -u "$MANIFEST" -b "$TWRP_BRANCH"
  repo sync -j"$JOBS" --force-sync --no-clone-bundle --no-tags
fi

mkdir -p device/huawei
if [ "$HERE" != "$TREE/device/huawei/dvc_an00" ]; then
  rm -rf device/huawei/dvc_an00
  cp -a "$HERE" device/huawei/dvc_an00
fi

source build/envsetup.sh
lunch omni_dvc_an00-userdebug
mka recoveryimage -j"$JOBS"

echo
echo "Built: $TREE/out/target/product/dvc_an00/recovery.img"
echo "Next, produce the flashable ramdisk-only image:"
echo "  bash $HERE/split_ramdisk.sh \\"
echo "     $TREE/out/target/product/dvc_an00/recovery.img \\"
echo "     /path/to/stock_recovery_ramdisk.img \\"
echo "     recovery_ramdisk_twrp.img"
echo
echo "Flash ONLY recovery_ramdisk (never the 'recovery' partition):"
echo "  fastboot flash recovery_ramdisk recovery_ramdisk_twrp.img"
