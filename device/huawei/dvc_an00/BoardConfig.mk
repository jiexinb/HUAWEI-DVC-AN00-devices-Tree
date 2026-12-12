#
# TWRP device configuration for Huawei DVC-AN00 (MT6873 / k6873v1_64)
# HarmonyOS 2.0 / Android 10 (API 29), kernel 4.14.141
# Generated from the device's real fstab (fstab.mt6873) and stock recovery.img header.
#
DEVICE_PATH := device/huawei/dvc_an00

# ---------------- Architecture ----------------
TARGET_ARCH := arm64
TARGET_ARCH_VARIANT := armv8-2a
TARGET_CPU_ABI := arm64-v8a
TARGET_CPU_VARIANT := cortex-a55

TARGET_2ND_ARCH := arm
TARGET_2ND_ARCH_VARIANT := armv8-2a
TARGET_2ND_CPU_ABI := armeabi-v7a
TARGET_2ND_CPU_ABI2 := armeabi
TARGET_2ND_CPU_VARIANT := cortex-a55

TARGET_BOARD_PLATFORM := mt6873
TARGET_BOOTLOADER_BOARD_NAME := k6873v1_64
TARGET_BOARD_SUFFIX := _64
TARGET_USES_64_BIT_BINDER := true
TARGET_SUPPORTS_64_BIT_APPS := true
TARGET_IS_64_BIT := true

TARGET_NO_BOOTLOADER := true
TARGET_NO_RADIOIMAGE := true

# ---------------- Assert ----------------
TARGET_OTA_ASSERT_DEVICE := dvc_an00,DVC-AN00

# ---------------- Kernel (stock prebuilt) ----------------
# Stock recovery kernel parsed from recovery partition:
#   page=2048 hv=2 kernel_addr=0x40080000 ramdisk_addr=0x62000000 tags=0x4bc80000
BOARD_KERNEL_BASE := 0x40000000
BOARD_KERNEL_OFFSET := 0x00080000
BOARD_RAMDISK_OFFSET := 0x22000000
BOARD_TAGS_OFFSET := 0x0bc80000
BOARD_PAGESIZE := 2048
BOARD_BOOT_HEADER_VERSION := 2

BOARD_KERNEL_CMDLINE := bootopt=64S3,32N2,64N2 androidboot.hardware=mt6873 androidboot.selinux=permissive unmovable_isolate1=2:256M,3:312M,4:348M buildvariant=user
BOARD_KERNEL_IMAGE_NAME := Image.gz
TARGET_PREBUILT_KERNEL := $(DEVICE_PATH)/prebuilt/Image.gz

# ---------------- Recovery / filesystems ----------------
TARGET_RECOVERY_FSTAB := $(DEVICE_PATH)/recovery.fstab
TARGET_RECOVERY_DEVICE_DIRS := $(DEVICE_PATH)
TARGET_RECOVERY_PIXEL_FORMAT := "BGRA_8888"
TARGET_USERIMAGES_USE_EXT4 := true
TARGET_USERIMAGES_USE_F2FS := true
TARGET_USES_MKE2FS := true
BOARD_USES_RECOVERY_AS_BOOT := false
BOARD_MOVE_RECOVERY_RESOURCES_TO_VENDOR_BOOT := false

BOARD_RECOVERYIMAGE_PARTITION_SIZE := 47185920
BOARD_BOOTIMAGE_PARTITION_SIZE := 33554432

# This device keeps kernel in "recovery" and ramdisk in "recovery_ramdisk".
# We do NOT flash the built recovery.img; we only extract its ramdisk and
# repack it into the recovery_ramdisk partition (see split_ramdisk.sh).

# ---------------- AVB (disabled: bootloader is unlocked) ----------------
BOARD_AVB_ENABLE := false

# ---------------- TWRP flags ----------------
TW_THEME := portrait_hdpi
TW_DEVICE_VERSION := DVC-AN00
TW_DEFAULT_LANGUAGE := zh_CN
TW_EXTRA_LANGUAGES := true
TW_SCREEN_BLANK_ON_BOOT := false
TW_NO_SCREEN_BLANK := true
TW_USE_TOOLBOX := true
TW_INCLUDE_CRYPTO := false
TW_INCLUDE_FUSE_EXFAT := true
TW_INCLUDE_FUSE_NTFS := true
TW_INCLUDE_NTFS_3G := true
TW_MAX_BRIGHTNESS := 2047
TW_DEFAULT_BRIGHTNESS := 2047
TW_BRIGHTNESS_PATH := "/sys/class/leds/lcd-backlight/brightness"
RECOVERY_SDCARD_ON_DATA := true
TARGET_RECOVERY_APPLY_DELAY := 0

# Force permissive domains for recovery userspace even though the real kernel
# cmdline (from the stock "recovery" partition) is androidboot.selinux=enforcing.
BOARD_SEPOLICY_DIRS += $(DEVICE_PATH)/sepolicy

# Touch/input: MTK touchscreen usually exposes /dev/input/event*; if touch is
# wrong, set TW_INPUT_BLACKLIST to the offending device name (see dmesg).
