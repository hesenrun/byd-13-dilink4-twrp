#
# Device makefile for BYD DiLink 4.0 (trinket)
#

DEVICE_PATH := device/byd/trinket

# 只把 recovery 的 init rc 放进 root（构建规则会再拷到 recovery/root）
# recovery.fstab 由 BOARD_RECOVERY_FSTAB 自动处理，不要手工拷到 recovery/root/etc
PRODUCT_COPY_FILES += \
    $(DEVICE_PATH)/init.recovery.qcom.rc:root/init.recovery.qcom.rc

# Device properties (minimal)
PRODUCT_DEFAULT_PROPERTY_OVERRIDES += \
    ro.hardware=qcom \
    ro.sf.lcd_density=240
