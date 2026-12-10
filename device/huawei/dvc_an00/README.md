# TWRP device tree — Huawei DVC-AN00（MT6873 / k6873v1_64，Android 10 / API 29）

本目录是根据**你提供的 Huawei 内核源码**（`huawei_mt6873_dvc_an00_va.dts`、`k6873v1_64_defconfig`）、
设备真实 `fstab.mt6873`、以及原厂 `recovery.img` 头部（page=2048, hv=2, kernel_addr=0x40080000,
ramdisk_addr=0x62000000, tags=0x4bc80000, dtb 183976B）生成的完整 TWRP(twrp-10.0) 设备树。

## 这台机的关键特殊性（务必先看）
- **内核在 `recovery` 分区**（hv2，`Image.gz` ≈19MB）；**ramdisk 在 `recovery_ramdisk`**（32MiB，hv0，`kernel_size=0`）。
- 因此 TWRP 编出的 `recovery.img`（内核+ramdisk）**不能直接刷**。只能取它里面的 **ramdisk**，
  重新打包成 `recovery_ramdisk` 分区格式再刷。`split_ramdisk.sh` 就是干这个的。
- cmdline 固定为 `androidboot.selinux=enforcing`（来自 `recovery` 分区，ramdisk 改不了）。

## 构建机要求（本沙箱做不到）
- Linux x86_64，**≥16GB 内存、≥150GB 空闲磁盘**、可联网。
- 依赖示例（Ubuntu）：
  ```
  sudo apt install git-core gnupg flex bison build-essential zip curl zlib1g-dev \
    gcc-multilib g++-multilib libc6-dev-i386 lib32ncurses5-dev x11proto-core-dev \
    libx11-dev lib32z1-dev libgl1-mesa-dev libxml2-utils xsltproc unicode-* \
    fontconfig python3 openjdk-8-jdk
  # 再按 https://source.android.com/setup/develop 安装 repo
  ```

## 一键构建
```bash
bash build_twrp.sh
```
等价手动步骤：
```bash
repo init --depth=1 -u https://github.com/minimal-manifest-twrp/platform_manifest_twrp_omni -b twrp-10.0
repo sync -j8
mkdir -p device/huawei
cp -a /path/to/twrp_dvc_an00 device/huawei/dvc_an00
source build/envsetup.sh
lunch omni_dvc_an00-userdebug
mka recoveryimage -j$(nproc)
```

## 生成可刷镜像（只动 recovery_ramdisk）
```bash
bash split_ramdisk.sh \
  out/target/product/dvc_an00/recovery.img \
  /path/to/stock_recovery_ramdisk.img \
  recovery_ramdisk_twrp.img

fastboot flash recovery_ramdisk recovery_ramdisk_twrp.img
```
`stock_recovery_ramdisk.img` 用你机器原厂回读文件（即上传的 `18a42959…_recovery_ramdisk.img`）。

> 可选：若 fastboot 支持 `fastboot boot`，可先 `fastboot boot out/target/product/dvc_an00/recovery.img`
> 直接内存启动验证（此镜像 cmdline 带 permissive），不写入任何分区。

## 现场通常要微调的点
1. **黑屏**：依次尝试 `TARGET_RECOVERY_PIXEL_FORMAT` = `RGBA_8888` / `BGRA_8888` / `ABGR_8888`；
   检查 `TW_BRIGHTNESS_PATH`（MTK 常见 `/sys/class/leds/lcd-backlight/brightness`）；`TW_SCREEN_BLANK_ON_BOOT := true`。
2. **触摸错乱/无触摸**：`dmesg | grep -i input` 看触摸设备名，加入 `TW_INPUT_BLACKLIST := "xxx"`。
3. **enforcing 被拒**：TWRP 自带 recovery sepolicy 一般足够；若关键服务被拒，需要 permissive 内核
   （须刷 `recovery` 分区，属另一件事，绝不动本流程）。
4. **ro.hardware**：应等于 `mt6873`（对应 `recovery/root/init.recovery.mt6873.rc`）；若日志显示不是，
   需在 cmdline 或 `prop.default` 强制。
5. **解密**：默认 `TW_INCLUDE_CRYPTO := false`，先保证能进系统；解密后面单独开。

## 目录结构
```
twrp_dvc_an00/
├── AndroidProducts.mk
├── BoardConfig.mk            # 架构/内核地址/cmdline/TWRP 开关/分区大小
├── omni_dvc_an00.mk          # product
├── recovery.fstab            # 依据 fstab.mt6873 的真实分区表
├── recovery/root/init.recovery.mt6873.rc
├── prebuilt/Image.gz         # 原厂内核（从 recovery 分区提取）
├── prebuilt/dtbs/dtb         # 原厂 dtb
├── prebuilt/recovery_dtbo    # 原厂 dtbo（备用）
├── build_twrp.sh             # 构建脚本
├── split_ramdisk.sh          # recovery.img -> recovery_ramdisk 重打包
└── tools/{bootimg.py,cpio_tool.py}
```
