# 进入 recovery / 恢复模式（实测记录）

> 设备：BYD DiLink 4.0 / trinket / QCM6125 / Android 10
> 当前默认槽 `_b`，内核 4.14.117-perf（2026-01-24）

## 按键

```
音量滚轮【按下】 + 方向盘【多媒体左键】  同时按住 → 上电
```

- 滚轮上/下是脉冲信号，按不住；方向盘左右键不能同时按
- 所以可长按的组合只有上面这一个
- 进入后的界面取决于 `recovery_b` 里是什么：
  - 原厂 recovery：`Android Recovery` 文字界面，只有"重试 / 恢复出厂"，**不启动 adbd**
  - 刷了 TWRP：直接进 TWRP，**有 adb**
- 原厂 recovery 里触屏可用（滚轮无效）；`Factory data reset` 会清数据，别点

## fastboot

```bash
adb reboot bootloader     # 有效
adb reboot recovery       # 无效（不会进入 recovery）
```

`fastboot boot <img>` 可用（只加载不写）。fastbootd（`is-userspace:yes`）是只读的
（`Fastboot HAL not found`），不能用来刷逻辑分区。

## 原厂 recovery 能做什么

- 从 U 盘升级：`/sdcard/BYDUpdatePackage/msm8953_64/UpdateFull.zip`
- 签名校验（`/system/etc/security/otacerts.zip`），只接受官方签名包
- 没有备份、没有 adb、没有文件管理

## 直接写分区（不用 recovery）

Android 有 root 时可直接 `dd`：

```bash
adb shell "su -c 'dd if=<img> of=/dev/block/by-name/boot_b bs=4M'"
```

或从 fastboot 写：

```bash
fastboot flash boot_b boot.img
fastboot flash recovery_b recovery.img
fastboot --set-active=b          # 切槽（写 GPT attribute）
```

## 备份关键分区

```bash
adb shell "su -c 'dd if=/dev/block/by-name/boot_b of=/sdcard/boot_b.img bs=4M'"
adb pull /sdcard/boot_b.img
```

同样适用于 `recovery_b`、`dtbo_b`、`vbmeta_b`、`misc`。必要时也可以从 TWRP `backup_all.sh` 拿。

## BCB / `misc`

本机 `misc` 偏移 2048 的 A/B 元数据为全零；进入 recovery 由 MCU 控制。
不要在 `misc` 里写日志或随意清空前 64KB 以外的区域（曾因此把双槽刷坏过一次）。

## 设备已知分区（89 个 `by-name` 条目，节选）

```
boot_a boot_b  recovery_a recovery_b  dtbo_a dtbo_b  vbmeta_a vbmeta_b
vbmeta_system_a vbmeta_system_b  xbl_a xbl_b  xbl_config_a xbl_config_b
abl_a abl_b  tz_a tz_b  modem_a modem_b  modemst1 modemst2  fsg
persist misc  metadata  userdata  super  splash  collect collect2 ...
```

`by-name` 里还有整盘节点（`sda` 约 123GB、`sde` 4GB）。备份脚本默认跳过 >2GB 的节点。
