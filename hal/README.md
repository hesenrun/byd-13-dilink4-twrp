# hal/ — boot_control HIDL binaries (NOT included)

These binaries are **taken from the device firmware** and are therefore not
redistributed in this repository:

| file | on-device source | used as |
|---|---|---|
| `bootctrl.trinket.so` | `/vendor/lib64/hw/` | `system/lib64/hw/bootctrl.trinket.so` + `bootctrl.qcom.so` |
| `android.hardware.boot@1.0-impl.so` | `/vendor/lib64/hw/` | `system/lib64/hw/` |
| `android.hardware.boot@1.0-service` | `/vendor/bin/hw/` | `sbin/bootctrl_hal` |
| `librecovery_updater_msm.so` | `/vendor/lib64/` | `system/lib64/` |
| `libhwbinder.so` | `/system/lib64/` | `system/lib64/` |
| `libion.so` | `/system/lib64/` | `system/lib64/` |

## Why they are needed

TWRP's slot switch (`Reboot -> Slot A/B`) uses the HIDL
`android.hardware.boot@1.0` service (`IBootControl`). The TWRP ramdisk has the
client stub but no implementation and no service, so `getService()` returns
null and TWRP logs `Error getting bootctrl module.`.

Bringing the vendor HAL into the ramdisk (plus the two missing libs,
`libhwbinder.so` and `libion.so`) and starting the service after
`hwservicemanager.ready=true` fixes slot switching. See `docs/SLOT_SWITCH.md`.

## Get them from your own device

```bash
adb root            # or boot TWRP (adb is root there)
tools/extract_hal.sh        # -> hal/
```

The script searches the usual paths and verifies the sha256 against
`hal/SHA256SUMS`. **Hash mismatch = different firmware build**: the files still
come from your device and will work, but this repo was developed against the
hashes listed here.

## Verify

```bash
cd hal && sha256sum -c SHA256SUMS
```

## Licence note

These are vendor/proprietary binaries. They stay on your device; do not commit
them to this repository.
