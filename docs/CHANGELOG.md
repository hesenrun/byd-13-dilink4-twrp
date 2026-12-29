# 变更记录

> 适用：BYD 车机 13 控制器（DiLink 4.0）。构建来源 `13.1.22.2601230.1`，
> 实机验证 `13.1.22.2511250.1` 的 recovery 槽。

## v26 — 槽位切换修复（当前）

- 修复 TWRP `Reboot → Slot A/B`：注入 vendor 的 boot_control HIDL 实现和服务
  （bootctrl.trinket.so / android.hardware.boot@1.0-impl.so / service / librecovery_updater_msm.so
  + libhwbinder.so + libion.so），`hwservicemanager.ready` 后自动启动
- init.rc 增加 `bootctrl_hal` 服务与 property 触发
- 镜像：`recovery_twrp_v26.img`
  - SHA256 `fb5544c1f2d0f189840af8e4156e4fa3b13bec03f9e80cafe7b091f159a25f38`
  - MD5 `a703ad45a8c430523651989c41b8534e`

## v25 — 进度展示 + 确认页

- USB 模式按钮改成「确认页 → 进度页 → 完成页」（主题 `confirm_action` 流程，不改源码）
- `backup_all.sh` 加计数进度（`[3/89] boot_b (64MB)`）
- 镜像 MD5 `9d9055afd4e4ad028f43a940faa18372`（已被 v26 取代）

## v23 — 全量备份护栏

- `backup_all.sh` 增加 2GB 体积护栏，跳过 `sda`/`sde` 整盘节点（此前备份 7.1GB、12 分钟）

## v22 — 全都要

- fstab 增加 A 槽条目（boot_a/recovery_a/dtbo_a/vbmeta_a）与校准分区（persist/modemst1/modemst2/fsg）
- 新增 `backup_all.sh`（枚举 by-name、逐分区 dd + sha256 + manifest）与 `restore_one.sh`

## v21 — 槽位动态识别

- 去掉 cmdline 硬编码 `androidboot.slot_suffix=_b`：实测 bootloader 自己会传
- 新增 `slot_report.sh`（记录 cmdline、属性、by-name 链接、misc 元数据）

## v20 — 分区拆分

- fstab 给 misc/boot/recovery/dtbo/vbmeta 加 `backup` flag，进备份列表
- 备份列表 7 项：Super / Data / Boot / Recovery / DTBO / VBMeta / Misc

## v17 — `/system_root` 挂载修复

- 根因：TWRP 没有 `readonly` flag，按 rw 挂只读 dm → EINVAL
- 改用 `fsflags=ro`；同时修复备份/恢复读取 system

## v14 — 挂载与 USB 挂载脚本

- `mount_system.sh`（扫 /dev/block/dm-* 找 system 挂 /system_root）
- `automount_usb.sh`、`usbhost.sh`、`usbperipheral.sh`

## v12–v13 — fstab v2、USB 主机模式、U 盘

- fstab 改 TWRP v2 格式；USB-OTG / SD Card 拆成两个存储条目
- 发现 USB host 与 adb 互斥（`4e00000.ssusb/mode`）

## v8–v11 — 主题与时间

- 主题改设计分辨率 1920×1200（TWRP 自动缩放）；版本号位置、24 小时制
- `/etc/localtime` + `data.cpp` 默认 `CST-8`（北京时间）
- 修 300 秒 panic（`boot_check_flag=1`）

## v5–v7 — 第一个可用版本

- 主题 + adb root + 中文可用（v5）
- `TW_NO_CPU_TEMP`（v6）
- 300 秒 panic 修复（v7）
