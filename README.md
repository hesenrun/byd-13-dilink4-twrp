# BYD 13 控制器 DiLink 4.0 TWRP

Unofficial, reproducible TWRP 3.7 recovery port for the **BYD 13 控制器** head unit
running **DiLink 4.0** (Qualcomm QCM6125 / `trinket`, Android 10, A/B dynamic partitions).

**为什么做这个**：原厂 recovery 只能升级或恢复出厂，没有备份、没有 adb、不能回滚。
如果改坏了一个分区（比如 boot），你只能整机重置——但手机也没人愿意为了一个错误重装一遍。
这个 port 的意义是 **让错误可逆**：只回滚出问题的那一个分区，其它数据、设置、root 全部保留。

> ⚠️ 非官方项目，与比亚迪无关。刷机有风险，**先备份**、先 `fastboot boot` 验证再决定刷不刷。

---

## 适用硬件：BYD 13 控制器（重要）

**本仓库只针对比亚迪车机「13 控制器」这个硬件版本**，运行 DiLink 4.0 的机器：

```
控制器：BYD 车机 13 控制器（DiLink 4.0 主机）
SoC：Qualcomm QCM6125 / trinket
系统：Android 10，A/B 分区，super 动态分区
```

- 这里说的 **13 控制器**是车机主机控制器的硬件代号，**不是**指某个 DiLink 版本号。
- 比亚迪车机有不同控制器/硬件版本；**其它控制器不适用**，不要套用本仓库的
  recovery 镜像或设备树（分区布局、boot header、HAL 可能不同，刷了会直接变砖）。
- 不确定自己的控制器型号时，先不要刷；确认方式请参考你自己的车型资料或社区。
- 本项目的适用范围**仅限**上述硬件；其他 DiLink 4.0 车型是否一致未验证。

## 版本验证

| 项 | 版本 |
|---|---|
| **构建来源**（内核/dtbo/dtb 取自该版本的原厂 recovery） | DiLink 4.0 `13.1.22.2601230.1`（Android 10，`eng.build.20260124.012802`） |
| **实机验证** | 在 `13.1.22.2511250.1` 版本的 recovery 槽位中启动并正常使用 |
| 其它版本 | 未验证；固件升级后资源/偏移若变化，需要重新验证或重建 |

> 说明：镜像由 `13.1.22.2601230.1` 构建，已在 `13.1.22.2511250.1` 的
> recovery 槽上测试通过（跨一个小版本可用）。升级到更高版本后，建议先
> `fastboot boot` 实测再决定写入。

---

## English summary

A community TWRP port **for the BYD 13 controller** head unit running DiLink 4.0.
It is a derivative work of TWRP (GPLv3). The kernel, dtbo, dtb and vendor HAL
binaries are **not** included: they are extracted from your own device at build
time (`tools/extract_stock.py`, `tools/extract_hal.sh`).

Built from DiLink 4.0 `13.1.22.2601230.1`; verified on the recovery slot of
`13.1.22.2511250.1`. Other BYD head-unit controllers are **not** supported.

Capabilities: touch UI in Chinese, adb root, per-partition backup/restore
(Super, Boot, Recovery, DTBO, VBMeta, Misc, Persist, ModemST1/2, FSG), backup to
USB stick (host mode switch in Advanced), slot A/B switching, full-partition
script backup with SHA-256 manifest. Flash only after verifying with
`fastboot boot recovery_twrp_v26.img`.

---

## 已验证环境

| 项 | 值 |
|---|---|
| 设备 | BYD 车机 13 控制器（DiLink 4.0），QCM6125 / trinket |
| 构建固件 | Android 10，`13.1.22.2601230.1`（`eng.build.20260124.012802`） |
| 测试固件 | `13.1.22.2511250.1` 的 recovery 槽 |
| 内核 | 4.14.117-perf |
| 分区 | A/B；`super` 动态分区（system/vendor/product） |
| bootloader | 已解锁（`ro.boot.verifiedbootstate=orange`） |
| 当前槽 | `_b`（A 槽为出厂原厂） |
| TWRP | 3.7.0_11-0（twrp-11 分支） |

## 镜像

| 文件 | 大小 | SHA256 |
|---|---|---|
| `recovery_twrp_v26.img` | 100,663,296 B | `fb5544c1f2d0f189840af8e4156e4fa3b13bec03f9e80cafe7b091f159a25f38` |
| `recovery_twrp_v26.img.gz` | 28,865,597 B | `7fd5372d6d8ba970242be1b66135eb3efb305d95d1e9b10c38ae95cceaba6280` |

> 镜像放在 GitHub **Releases**（`release-assets/` 里的文件已在 `.gitignore` 中，不进 git 历史）。
> 自己构建：见 [docs/BUILD.md](docs/BUILD.md)。

## 功能

| 能力 | 说明 |
|---|---|
| 触摸 UI / 中文 / 24 小时制 / 北京时间 | 1920×1080，`TW_DEFAULT_LANGUAGE=zh_CN`，`CST-8` |
| adb root | `uid=0(root) context=u:r:recovery:s0` |
| `/data` 读写 | f2fs（TWRP 解密未做，见限制） |
| `/system_root` 可挂载 | 通过 `fsflags=ro`（TWRP 没有 `readonly` flag） |
| 备份 / 恢复 | Super(system vendor product)、Boot、Recovery、DTBO、VBMeta、Misc、Persist、ModemST1/2、FSG，双槽 |
| U 盘 / SD 卡备份 | Advanced 页两个按钮切换 USB 主机/设备模式（互斥） |
| 全分区脚本备份 | `backup_all.sh`：逐个 dd + SHA-256 + manifest；`restore_one.sh` 校验后写回 |
| 槽位切换 | **v26**：把 vendor 的 boot_control HAL 打进 ramdisk，`Reboot → Slot A/B` 可用 |
| 300 秒 panic | 修复：`qc_mcu_interact/boot_check_flag=1` |

详细使用见 [docs/USAGE.md](docs/USAGE.md)，坑与限制见 [docs/PITFALLS.md](docs/PITFALLS.md)。

## 快速开始

```bash
# 1) 先只加载，不写入（安全）
adb reboot bootloader
fastboot boot recovery_twrp_v26.img

# 2) 确认能进 TWRP、能挂载、能备份后，再决定写入当前槽
fastboot flash recovery_b recovery_twrp_v26.img
# ⚠️ 不要动 recovery_a，保留原厂作为后路
```

**物理进入 recovery**：断电 → 按住【方向盘多媒体左键 + 音量滚轮按下】→ 上电。
若 `recovery_b` 已刷成 TWRP，按键会直接进 TWRP。

**回滚到原厂 recovery**：`fastboot flash recovery_b <stock recovery_b.img>`（原厂镜像自己备份一份）。

## 仓库结构

```
byd-13-dilink4-twrp/
├── device/byd/trinket/   TWRP 设备树（kernel/dtbo/dtb 不包含，需自行提取）
├── patches/              对 twrp-11 源码的补丁（3 个文件 + 1 个构建兼容补丁）
├── local_manifests/      补齐 TWRP 精简清单缺的仓库（AOSP android-11.0.0_r29）
├── theme/twres7.tar.gz   预处理好的主题（含 USB 按钮、中文）
├── ramdisk/sbin/         ramdisk 脚本（备份/恢复/USB/槽位等）
├── tools/                提取、主题生成、重打包脚本
├── hal/                  HAL 提取说明 + 期望哈希（二进制不包含）
├── docs/                 构建 / 使用 / 槽位 / 踩坑 / 变更记录
└── release-assets/       镜像（gitignore）+ SHA256SUMS
```

## 构建（可复现）

全流程见 [docs/BUILD.md](docs/BUILD.md)。概要：

```
1. repo init/sync twrp-11  +  local_manifests
2. 放设备树 + 提取原厂 kernel/dtbo/dtb
3. 应用 patches/（源码修改）
4. m recoveryimage  → out/.../recovery.img（AOSP 格式）
5. 生成主题：python3 tools/make_theme.py ~/twrp
6. 提取 HAL：tools/extract_hal.sh
7. 重打包：python3 tools/repack.py --stock ... --twrp ... --theme ... --scripts ... --hal ... --fstab ... --localtime ... --out ...`
```

## 已知限制

- `system/vendor/product` 在 super 里，TWRP 只提供一条 `Super(system vendor product)` 备份，无法拆成独立条目
- USB 主机模式（U 盘）与 adb 互斥（同一个 USB 控制器）
- 未启用 MTP、未做 FBE `/data` 解密
- 只在上述固件版本验证；其它版本可能资源定位不同
- 镜像里的内核/dtbo/dtb 来自原厂 recovery；不含 BYD 源码

## 许可

GPL-3.0（见 [LICENSE](LICENSE)、[NOTICE](NOTICE)）。TWRP 是 Team Win Recovery Project 的作品；AOSP 部分为 Apache-2.0。
本仓库不包含任何比亚迪固件/内核二进制/OTA 包。

## 免责声明

刷机、改分区、写 raw 镜像都有变砖风险。作者不对任何数据丢失或硬件损坏负责。
请在能接受"设备可能无法开机"的前提下使用；务必先备份、保留原厂 recovery。
