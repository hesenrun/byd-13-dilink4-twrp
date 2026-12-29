# TWRP v26 — 槽位切换（Slot A/B）修复记录

> 日期：2026-12-17
> 设备：比亚迪 DiLink 4.0 / QCM6125 (trinket) / Android 10 / A/B
> 基线：v25（`recovery_twrp_v25.img`）

## 一、问题

TWRP 的 **Reboot → Slot A / Slot B** 按钮点击后不生效，日志（`/tmp/recovery.log`）：

```
I:operation_start: 'Set Boot Slot'
I:Setting active slot A
E:Error getting bootctrl module.
```

TWRP 打印 `Error getting bootctrl module.` 后直接返回，槽位不变。

## 二、根因

TWRP 的 `setbootslot` 动作走 `TWPartitionManager::Set_Active_Slot()`，它需要
**HIDL boot_control 服务**（`android.hardware.boot@1.0` 的 `IBootControl`）：

```
TWRP Set_Active_Slot
  ├─ 先尝试卸载 /vendor（TWRP 的已知行为）
  ├─ IBootControl::getService()  →  没有服务
  │      → 日志 "E:Error getting bootctrl module."，返回
  └─ 有服务时：service->setActiveBootSlot(slot)
```

TWRP 的 ramdisk 里有 `android.hardware.boot@1.0.so` 和同名 service 二进制，
但 **`/vendor` 未挂载**、ramdisk 里也没有 HAL 实现和依赖库，
所以服务从未启动 → `getService()` 永远为空。

设备上的真实 HAL 位于 vendor 分区（`dm-2` / `dm-5`）：

```
/vendor/lib64/hw/bootctrl.trinket.so                 27,952 B
/vendor/lib64/hw/android.hardware.boot@1.0-impl.so   20,760 B
/vendor/lib64/librecovery_updater_msm.so             40,616 B
/vendor/bin/hw/android.hardware.boot@1.0-service     11,632 B
```

依赖链（`readelf -d`）：

```
bootctrl.trinket.so            → librecovery_updater_msm.so, libcutils, liblog, libc++…
librecovery_updater_msm.so     → libion.so, libz.so, libcutils…
android.hardware.boot@1.0-service
                               → libhwbinder.so, libhidlbase, libhidltransport,
                                 libhardware, libutils, android.hardware.boot@1.0.so
```

TWRP ramdisk 原已有：`libhidlbase` `libhidltransport` `libhardware` `libutils`
`android.hardware.boot@1.0.so` `libz` `libcutils` `libc++` `liblog`
—— **只缺** `libhwbinder.so`、`libion.so`、`librecovery_updater_msm.so`、
`hw/bootctrl.*.so`、`hw/android.hardware.boot@1.0-impl.so`。

## 三、修复（v26）

v26 = v25 + 把上述 HAL 全部打进 ramdisk + init 自动启动 HIDL 服务。
**不修改任何分区**，全部在 ramdisk / tmpfs。

### ramdisk 新增文件

| 路径（ramdisk 内） | 大小 | sha256 |
|---|---|---|
| `system/lib64/hw/bootctrl.trinket.so` | 27,952 | `51e75e35…c068` |
| `system/lib64/hw/bootctrl.qcom.so` | 27,952 | 同上副本（按 `ro.hardware=qcom` 命名） |
| `system/lib64/hw/android.hardware.boot@1.0-impl.so` | 20,760 | `268842e3…f3a8` |
| `system/lib64/libhwbinder.so` | 14,896 | `df54e51e…4c83` |
| `system/lib64/libion.so` | 15,192 | `7288444f…57a9` |
| `system/lib64/librecovery_updater_msm.so` | 40,616 | `75dd590f…bd6f` |
| `sbin/bootctrl_hal`（服务本体） | 11,632 | `549739a6…706f` |
| `sbin/bootctrl_hal.sh`（等待 hwservicemanager 后 exec） | 161 | — |

### init 配置（追加到 `init.recovery.qcom.rc`）

```ini
service bootctrl_hal /system/bin/sh /sbin/bootctrl_hal.sh
    class late_start
    user root
    seclabel u:r:recovery:s0
    disabled

on property:hwservicemanager.ready=true
    start bootctrl_hal
```

`sbin/bootctrl_hal.sh`：

```sh
#!/system/bin/sh
i=0
while [ "$(getprop hwservicemanager.ready)" != "true" ]; do
    i=$((i+1)); [ $i -ge 100 ] && break; sleep 0.1
done
exec /sbin/bootctrl_hal
```

> TWRP 自带 `hwservicemanager`（`system/etc/init/hwservicemanager.rc`，`on init` 启动），
> 所以只要等它的 `ready` 属性，再拉起服务即可注册到 hwbinder。

## 四、验证

### 4.1 运行时验证（v25 会话内，重启即失效）

1. `mount -t ext4 -o ro /dev/block/dm-2 /vendor`
2. 把 6 个库拷到 `/system/lib64`（内存文件系统）
3. 手动启动服务：
   ```
   LD_LIBRARY_PATH=/vendor/lib64:/system/lib64 /vendor/bin/hw/android.hardware.boot@1.0-service &
   ```
   → 进程常驻（pid 1815），注册到 hwservicemanager（pid 407）
4. 点 **Slot B**、**Slot A** → 日志出现
   `I:Setting active slot B`、`I:Setting active slot A`，无 `Error getting bootctrl module`

### 4.2 重启进 v26 后（自带服务）

```
799:I:Setting active slot A
815:I:Setting active slot B
grep -c 'Error getting bootctrl module' /tmp/recovery.log  =  0
```

**直接点 Slot A / Slot B 均一次成功，不再报错。**

### 4.3 注意：检查服务要用对进程名

v26 的服务进程名是 `bootctrl_hal`（我们自己的包装脚本 exec 出来的），
**不是** `android.hardware.boot@1.0-service`。所以：

```sh
ps -A | grep bootctrl_hal        # 应该有
ps -A | grep android.hardware.boot   # 会看不到（v26_check.sh 里的写法就踩了这个坑）
```

### 4.4 槽位状态验证

- `getprop ro.boot.slot_suffix` → 当前启动槽（重启后生效）
- GPT 的 `boot_a` / `boot_b` 条目 attribute：active 槽 `0x3f`（bootable 位 0x4 置位），另一槽 `0x3b`
  ```
  boot_a  attrs=0x3b   bootable=0
  boot_b  attrs=0x3f   bootable=1   ← 活动槽 B
  ```
- TWRP 的 `Slot A / Slot B` 切换改的是 **GPT attribute**，不写 `misc`（misc 偏移 2048 仍为 0）

## 五、已知坑

### 5.1 手动挂载 /vendor 会让第一次切槽位失败

TWRP 在 `Set_Active_Slot` 里会先卸载 `/vendor`。若 `/vendor` 被手动挂载/占用：

```
I:operation_start: 'Set Boot Slot'
I:Unable to unmount '/vendor'
I:WARNING: vendor partition could not be unmounted normally!
```

→ 本次切换中止（不写 GPT）。**平时不要手动挂 /vendor**，或切槽位前先卸载。
（TWRP 自己懒卸载之后，后续点击就正常了。）

### 5.2 开机第一件事不要是切槽

重启进 TWRP 后等几秒（`hwservicemanager.ready=true` → `start bootctrl_hal`），
再点 Slot。服务起来后就能切。

### 5.3 切槽后不要直接重启去"另一槽"

- 槽位是**全局**的：切到 A 后重启会进 A 槽（原厂 boot，无 root，recovery_a 原厂）
- 日常使用应停在 **B 槽**（Magisk root + TWRP recovery_b）
- 测完记得切回 B 再重启

## 六、刷入与回滚

### 刷入（在 TWRP 内，写 recovery_b）

```sh
adb push recovery_twrp_v26.img /tmp/
adb shell "sha256sum /tmp/recovery_twrp_v26.img"
# 期望 fb5544c1f2d0f189840af8e4156e4fa3b13bec03f9e80cafe7b091f159a25f38

adb shell "dd if=/tmp/recovery_twrp_v26.img of=/dev/block/by-name/recovery_b bs=4M"
adb shell "sync"
adb shell "sha256sum /dev/block/by-name/recovery_b"     # 回读必须一致
```

### 回滚

```sh
adb push recovery_twrp_v25.img /tmp/
adb shell "dd if=/tmp/recovery_twrp_v25.img of=/dev/block/by-name/recovery_b bs=4M"
# 或者恢复原厂：recon/recovery_b.img (md5 0e84bb24…)
```

## 七、产物

```
byd-13-dilink4-twrp/
├── release-assets/recovery_twrp_v26.img     100,663,296 B
│     sha256 fb5544c1f2d0f189840af8e4156e4fa3b13bec03f9e80cafe7b091f159a25f38
│     md5    a703ad45a8c430523651989c41b8534e
├── hal/                                     HAL 提取说明 + 期望哈希（二进制不随仓库分发）
├── tools/repack.py                          HAL 注入 + init 服务 + 重打包
└── docs/SLOT_SWITCH.md                      本文档
```

## 八、附：诊断方法（可复现）

这份修复的定位过程本身也是可复现的：

1. TWRP 里点 `Reboot → Slot A/B`，记录 `/tmp/recovery.log` 报错
   `E:Error getting bootctrl module.`
2. 读 TWRP 源码 `bootable/recovery/partitionmanager.cpp` 的 `Set_Active_Slot()`：
   它调用 HIDL `IBootControl::getService()`
3. `adb shell "find /vendor /system -name 'bootctrl*' -o -name '*boot@1.0*'"`
   找到 vendor 里的 HAL 实现和服务
4. `readelf -d` 查 `NEEDED`，补上缺失的依赖库（`libhwbinder`、`libion`）
5. 依据 `docs/BUILD.md` 的 `repack.py` 把 HAL 打进 ramdisk，并加入 init 服务

> 不需要短接/EDL，也不需要临时 root：所有操作在 TWRP 的 root adb 里完成。
