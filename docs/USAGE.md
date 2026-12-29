# 使用说明

> 适用设备：**BYD 车机 13 控制器**（DiLink 4.0 / QCM6125 / trinket）。
> 镜像由 `13.1.22.2601230.1` 构建，已在 `13.1.22.2511250.1` 的 recovery 槽验证。
> 其它控制器/未验证的固件版本，请先 `fastboot boot` 实测，不要直接写入。

## 一、进入 TWRP

```bash
# 从 Android（已 root）
adb reboot bootloader
fastboot boot recovery_twrp_v26.img        # 只加载，验证用

# 确认无误后可写入当前槽
fastboot flash recovery_b recovery_twrp_v26.img
```

**物理进入**：断电，按住【方向盘多媒体左键 + 音量滚轮按下】，然后上电。
`recovery_b` 是 TWRP 时，按键直接进 TWRP；`recovery_a` 保持原厂作为后路。

## 二、能力清单

| 功能 | 位置 |
|---|---|
| 备份 / 恢复 | `Backup` / `Restore`，可选内置存储或 USB-OTG |
| 挂载 | `Mount`：System / Vendor / Product / Data / Metadata |
| 文件管理 / 终端 | `Advanced` |
| USB 主机模式（读 U 盘/读卡器） | `Advanced → USB 主机模式（U盘/读卡器）` |
| 切回 adb 可用模式 | `Advanced → USB 设备模式（ADB）` |
| 切槽位 | `Reboot → Slot A / Slot B`（v26 起可用） |
| 全分区脚本备份 | `Advanced → Terminal`：`sh /sbin/backup_all.sh` |

可备份分区（TWRP 界面）：

```
Super (system vendor product)       整套逻辑分区
Data                                用户数据（不含内置存储）
Boot / Recovery / DTBO / VBMeta     当前槽（slotselect）
Boot (A) / Recovery (A) / DTBO (A) / VBMeta (A)   另一槽
Persist / ModemST1 / ModemST2 / FSG 校准数据
Misc                                BCB
```

> system/vendor/product 在 super 里，TWRP 只生成一条 `Super(...)`，这是设计不是配置问题。

## 三、备份

### 界面

```
Backup → 勾选分区 → Select Storage → Swipe to Back Up
```

### 脚本（全分区，含 manifest）

```sh
sh /sbin/backup_all.sh /data/media/0/TWRP/full-$(date +%m%d)
# 连 super 一起（12GB，慢）：
sh /sbin/backup_all.sh /data/media/0/TWRP/full-$(date +%m%d) --with-super
```

终端逐行显示 `[n/89] 分区名 (大小)`。默认跳过 `userdata` / `super` 和大于 2GB 的整盘节点。
产物：每个分区 `.img` + `manifest.txt`（SHA-256 + 字节数）。

## 四、恢复

### 界面

```
Restore → Select Storage → 选备份目录 → 勾分区 → Swipe to Restore
```

自动写回**当前槽**。

### 脚本（单分区）

```sh
sh /sbin/restore_one.sh /data/media/0/TWRP/full-1204 boot_b
# 先校验 sha256，再要求输入 YES
```

### fastboot（进不去 TWRP 时）

```bash
fastboot flash boot_b boot.img
```

## 五、USB 模式切换

USB 控制器只有一个：**主机（读 U 盘）与设备（adb）互斥**。

```
Advanced → USB 主机模式（U盘/读卡器）   # adb 立刻断
Advanced → USB 设备模式（ADB）          # adb 恢复
```

点击后是三步：确认页（滑动确认）→ 进度页 → 完成页。
切到主机模式后：`Mount → USB-OTG` 挂载；`Backup → Select Storage` 备份到 U 盘。

底层开关：`/sys/devices/platform/soc/4e00000.ssusb/mode`（`host` / `peripheral`）。

## 六、A/B 槽位

```
boot / recovery / dtbo / vbmeta   物理分区，各自 _a / _b
system / vendor / product         在 super 里，各有 _a / _b
```

- TWRP 通过 bootloader 传入的 `ro.boot.slot_suffix` 判断当前槽（本机为 `_b`）
- 物理分区备份/恢复只动当前槽；`Super` 备份包含两个槽
- 当前日常状态：**B 槽**（Magisk root + TWRP recovery_b）；A 槽为出厂原厂
- `Reboot → Slot A/B` 需要 boot_control HAL（v26 已内置）；切换后重启进入所选槽
- **不要随便切到 A 槽**：A 槽 boot 无 root、recovery_a 为原厂

## 七、救砖路径

0. 判断当前槽：`adb shell getprop ro.boot.slot_suffix`

1. **Magisk 模块导致 bootloop**
   ```
   TWRP → Terminal:
   for m in /data/adb/modules/*; do [ -d "$m" ] && touch "$m/disable"; done
   rm -rf /data/adb/modules_update/*
   reboot
   ```

2. **boot 分区刷坏**（实测：bootloader 会自动回退另一槽，系统仍可启动，但无 root）
   ```
   adb pull /sdcard/TWRP/mini/boot_b.img
   adb reboot bootloader
   fastboot flash boot_b boot_b.img
   fastboot --set-active=b
   fastboot reboot
   ```
   > 需要 fallback 时直接 `fastboot --set-active=b` 切回即可。

3. **卡 recovery 循环（BCB 没清）**
   ```
   TWRP → Terminal:
   dd if=/dev/zero of=/dev/block/by-name/misc bs=1M count=1
   reboot
   ```

4. **连 Android 都进不去**
   ```
   断电 → 按键 → TWRP（recovery_b 是 TWRP 时）
   → Restore 或 dd 恢复 boot_b
   ```

5. **什么时候才需要 EDL**
   只有 bootloader 本身损坏（什么按键都进不了 fastboot / TWRP）才需要。
   A/B 双槽 + fastboot + TWRP 常驻时基本不会发生；不要主动尝试 EDL 短接。

## 八、不要动的东西

| 分区 | 原因 |
|---|---|
| `persist` | 传感器校准；写错版本触摸/陀螺仪异常 |
| `modemst1` / `modemst2` / `fsg` | 基带校准；写错可能无信号/掉串号 |
| `devinfo` | 可能影响 bootloader 状态 |

这些可以备份（对照用），但不要随意回写。

## 九、恢复到出厂

```bash
fastboot flash recovery_a recovery_a_stock.img   # md5 27698cdd01cf5d0d86c8d7249dd0d41d
fastboot flash recovery_b recovery_b_stock.img   # md5 0e84bb24f1fb401cc602d5e366d1e41c
```

原厂镜像请用自己的备份。

## 十、限制

- 不支持 MTP（`twrp`/`libtwrpmtp` 未启用），用 adb push/pull
- 未做 FBE `/data` 解密（本机 data 未加密时正常挂载）
- 设备 `_b` 槽以外的固件版本未验证
