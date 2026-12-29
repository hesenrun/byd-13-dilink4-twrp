# device/byd/trinket

TWRP device tree for BYD DiLink 4.0 (Qualcomm QCM6125 / trinket).

## Not included (extract from your own stock recovery)

```
kernel
recovery_dtbo.img
dtb.img
```

```bash
python3 ../../../tools/extract_stock.py <stock_recovery.img> .
```

The three files are taken from the stock recovery image's BYD v2 header
(kernel at page 0, then ramdisk, second, recovery_dtbo, dtb; see
`tools/repack.py` `stock_parts()`).

## Notes

- `recovery.fstab` here is the **build-time** fstab used by TWRP's build.
  The final ramdisk fstab is `tools/fstab.final`, injected by `tools/repack.py`.
- `init.recovery.qcom.rc` here is the **build-time** minimal rc. The final
  ramdisk uses the **stock** init.recovery.qcom.rc plus this repo's
  boot_check_flag line and services (again: `tools/repack.py`).
- `cts_stub/` and `vts_stub/` define empty `cc_defaults` modules that the
  TWRP minimal manifest does not provide (`cts_defaults`,
  `qti_camera_device_defaults`, `vts_proto_fuzzer_default`). They are needed
  only to satisfy soong, they do not enter the recovery image.
- `TARGET_2ND_ARCH_VARIANT` must be `armv8-a` (not `armv7-a-neon`).
- `PRODUCT_USE_DYNAMIC_PARTITIONS` lives in `twrp_trinket.mk` (product scope).
