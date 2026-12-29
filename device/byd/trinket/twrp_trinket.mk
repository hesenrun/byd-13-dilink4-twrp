#
# TWRP product makefile for BYD DiLink 4.0 (trinket / QCM6125)
#

$(call inherit-product, $(SRC_TARGET_DIR)/product/base.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/languages_full.mk)

$(call inherit-product, device/byd/trinket/device.mk)

PRODUCT_NAME := twrp_trinket
PRODUCT_DEVICE := trinket
PRODUCT_BRAND := BYD
PRODUCT_MODEL := DiLink 4.0
PRODUCT_MANUFACTURER := BYD

# dynamic partitions (super) — must live in product context
PRODUCT_USE_DYNAMIC_PARTITIONS := true
PRODUCT_BUILD_SUPER_PARTITION := false
