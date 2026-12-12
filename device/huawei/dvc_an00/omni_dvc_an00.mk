# Inherit from the common TWRP/Omni product configuration.
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/languages_full.mk)
$(call inherit-product, vendor/omni/config/common.mk)

PRODUCT_DEVICE := dvc_an00
PRODUCT_NAME := omni_dvc_an00
PRODUCT_BRAND := HUAWEI
PRODUCT_MODEL := DVC-AN00
PRODUCT_MANUFACTURER := HUAWEI

PRODUCT_GMS_CLIENTID_BASE := android-huawei

# TWRP recovery binary -> TARGET_RECOVERY_ROOT_OUT/system/bin/recovery
PRODUCT_PACKAGES += \
    recovery

# adbd must be root and skip RSA auth from the very first boot
PRODUCT_DEFAULT_PROPERTY_OVERRIDES += \
    ro.adb.secure=0 \
    ro.debuggable=1 \
    ro.secure=0
ADDITIONAL_DEFAULT_PROPERTIES += \
    ro.adb.secure=0 \
    ro.debuggable=1 \
    ro.secure=0
