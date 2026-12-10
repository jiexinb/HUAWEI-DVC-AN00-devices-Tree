# 云端从 0 构建真 TWRP（Huawei DVC-AN00）

本目录是**可直接推送到 GitHub、用 Actions 云端从源码构建真 TWRP** 的完整包。

## 为什么在云端编
本机（沙箱）编不了 TWRP：`android.googlesource.com` 的 git 被 TLS 拦、只有 22GB 磁盘/4GB 内存。云端 runner 能访问 googlesource、配合 free-disk-space 有足够空间，`twrp-10.0`（Android 10）recovery-only 构建可在时限内完成。

## 用法（5 步）
1. 新建一个 **GitHub 仓库**（public/private 均可）。
2. 把**本目录内容**作为仓库根提交并 push（目录结构应为）：
   ```
   .github/workflows/build-twrp.yml
   device/huawei/dvc_an00/...
   tools/make_recovery_ramdisk.py
   README.md
   ```
   也可直接解压提供的 `ci_twrp_dvc_an00.zip` 到仓库根。
3. 仓库页面 → **Actions** → 左侧 “Build TWRP for Huawei DVC-AN00” → **Run workflow**。
4. 等待（首次约 1–2 小时：repo sync → 编 recoveryimage → 切镜像）。
5. 运行完成后，在该次 run 页面下载 artifact **`recovery_ramdisk_twrp`** → 得到 `recovery_ramdisk_twrp.img`。

## 刷入（只刷 recovery_ramdisk）
```
fastboot flash recovery_ramdisk recovery_ramdisk_twrp.img
fastboot reboot        # 音量上+电源 进 recovery
```
**红线**：只刷 `recovery_ramdisk`；不要刷 `recovery` 分区（内核在那里）。

## 这个 workflow 做了什么
1. 释放磁盘、装依赖、JDK8、`repo`、python2（AOSP10 个别脚本要用 `python`）；
2. `repo init -b twrp-10.0-deprecated` + `repo sync -c --depth=1`；
3. 拷入 `device/huawei/dvc_an00`（含原厂内核 `prebuilt/Image.gz`、dtbo、dtb）；
4. `lunch omni_dvc_an00-userdebug && mka recoveryimage`；
5. 用 `tools/make_recovery_ramdisk.py` 取 TWRP `recovery.img` 的 ramdisk，按**原厂 recovery_ramdisk 头部**（page 2048 / hv0 / kernel_size=0 / ramdisk_addr=0x82000000 / 原厂 cmdline）重打包成 ≤32MiB 的可刷镜像；
6. 上传 artifact。

## 排错（首次运行可能需微调）
- **Java 版本报错**：把 `Set up JDK 8` 改成 `java-version: '9'` 或 `'11'` 再跑。
- **`python: not found` / 语法错**：确认 `python2` 装上了（workflow 已尝试），或在该步加 `export PATH=/usr/local/bin:$PATH`。
- **`repo sync` 失败**：多为网络/限流，重跑一次即可（支持 `-c --depth=1` 断点重来）。
- **黑屏/触摸不对**：改 `device/huawei/dvc_an00/BoardConfig.mk` 的 `TARGET_RECOVERY_PIXEL_FORMAT`（试 `RGBX_8888`/`BGRA_8888`）、`TW_INPUT_BLACKLIST`。
- **enforcing**：本机 cmdline 固定 enforcing（来自 recovery 分区，ramdisk 改不了）；若 TWRP 被 SELinux 拦，需 permissive 内核（另一件事）。

## 目录
- `device/huawei/dvc_an00/BoardConfig.mk`：架构/内核地址（base 0x40000000, kernel_offset 0x80000, ramdisk_offset 0x22000000, tags 0x0bc80000, page 2048, hv2）/TWRP 开关
- `device/huawei/dvc_an00/recovery.fstab`：真实分区表
- `device/huawei/dvc_an00/prebuilt/`：`Image.gz`、`recovery_dtbo`、`dtbs/dtb`
- `tools/make_recovery_ramdisk.py`：生成可刷 `recovery_ramdisk` 镜像
