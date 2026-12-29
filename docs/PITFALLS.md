# 踩坑记录（设备侧）

这些是移植过程中实际踩到、且不做就会黑屏/不可用的点。

## 1. Boot image 是 BYD 的 v2 + 24 字节偏移

AOSP 格式（v0/v1）直接 `fastboot boot` 会返回 `BootImage is Incomplete` 或起来黑屏。
BYD 的 header 里 `recovery_dtbo_size@1632`、`recovery_dtbo_offset@1636`、`dtb_size@1648`，
比 AOSP v1 靠后 24 字节。重打包必须按这个布局（`tools/repack.py`）。

## 2. cpio 里必须显式有 `twres` 目录条目

TWRP 主题必须放在 `/twres`。cpio（newc）里如果没有 `twres` 这个目录条目，内核不会自动
创建父目录，整棵子树被静默跳过。表现：启动后
`E:Unable to load '/twres/languages/zh_CN.xml'` → `SIGSEGV` → 黑屏。
`repack.py` 会强制写入该条目。

## 3. 主题模板占位符 & 分辨率

源码树里的 theme XML 是模板：`{themeversion}`、`{cpu_pos}`、`{clock_12_pos}` 等必须替换，
否则坐标变 0、状态栏重叠，并打印 `Stock theme version does not match TWRP version`。
`<resolution>` 保持设计尺寸 1920×1200——TWRP 会按实际 1920×1080 自动缩放；若直接改成 1080，
靠底部的导航栏（y=1104）会被画到屏幕外。

## 4. USB：configfs + adbd seclabel

原厂 recovery 走的是 configfs（`/config/usb_gadget`）；TWRP 默认脚本走旧的
`/sys/class/android_usb`，这台设备不存在该路径 → adb 起不来。
需要：

```
setprop sys.usb.configfs 1
adbd --root_seclabel=u:r:recovery:s0   # user build 没有 su 域
```

## 5. 定制内核 300 秒必 panic

BYD 内核线程 `boot_time_out_restart` 开机起 300 秒计时，需用户态写标志位取消：

```
on init
    write /sys/module/qc_mcu_interact/parameters/boot_check_flag 1
```

不写 → 5 分钟后 `Kernel panic - not syncing: boot-time-out`，表现为 TWRP 自己黑屏重启。

## 6. `/system_root` 挂载：`fsflags=ro`

TWRP 的 fstab flag 表里没有 `readonly`。不设 ro 时 TWRP 用 rw 挂只读的 dm 设备 → EINVAL。
正确写法：

```
/system_root ext4 system flags=display="System";logical;fsflags=ro
```

逻辑分区要写短名（`system`），TWRP 自己拼当前槽；`slotselect` 只用于物理分区。

## 7. 物理分区要 `slotselect`；进备份列表要 `backup`

- `by-name` 下是 `boot_b`、`dtbo_b` 这种带后缀的名字 → fstab 不加 `slotselect` 找不到
- TWRP 只把带 `backup` flag 的条目放进备份列表（`data` 默认有）

## 8. super 里的分区拆不开

TWRP 对 super 里的 system/vendor/product 生成一条 `Super (system vendor product)` 备份。
无法拆成独立条目（设计如此）。

## 9. USB host 与 adb 互斥

`/sys/devices/platform/soc/4e00000.ssusb/mode`：
`peripheral`（adb 可用）↔ `host`（U 盘/读卡器）。切 host 后 adb 立刻断。
TWRP 界面里做了两个按钮（Advanced 页），走主题的 `cmd` action，不需要改 C++。

## 10. `by-name` 里有整盘节点

`sda`（100GB+）、`sde`（4GB）也在 `/dev/block/by-name/`。全分区备份若不限制大小，
会读整盘节点，备份被拖到极慢并撑爆存储。`backup_all.sh` 默认 2GB 护栏。

## 11. 槽位切换需要 boot_control HAL

`Reboot → Slot A/B` 报 `Error getting bootctrl module.`：ramdisk 有 `android.hardware.boot@1.0.so`
但没实现、没服务，`/vendor` 未挂载。修复：把 vendor 里的
`bootctrl.trinket.so`、`android.hardware.boot@1.0-impl.so`、`android.hardware.boot@1.0-service`、
`librecovery_updater_msm.so` 以及 `/system` 的 `libhwbinder.so`、`libion.so` 打进 ramdisk，
并等 `hwservicemanager.ready=true` 后启动 `bootctrl_hal`。详见 [SLOT_SWITCH.md](SLOT_SWITCH.md)。

注意：手动挂载 `/vendor` 后第一次切槽会失败（TWRP 先卸载 `/vendor`）；开机后等几秒再点槽位。

## 12. A/B 兜底实测

故意把 `boot_b` 写坏：bootloader 几次失败后自动回退到 A 槽，Android 正常启动
（A 槽原厂 boot，无 root）。修复：`fastboot flash boot_b` + `fastboot --set-active=b`，35 秒。
结论：只要还能进 fastboot / TWRP（按键），不会变砖；EDL 不需要。

## 13. 安全原则

- `fastboot boot` 先验证，再考虑 `fastboot flash`
- **不要同时刷两槽**，`recovery_a` 永远保留原厂
- 改动前备份 boot/recovery/dtbo/vbmeta/misc（已经踩过一次双槽刷坏的坑）
