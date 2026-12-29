# Build guide（从零复现）

> 目标：在干净的 twrp-11 源码树上，用你自己的设备提取的内核/HAL，重建出可用的
> `recovery_twrp_v26.img`。
>
> 适用设备：**BYD 车机 13 控制器**（DiLink 4.0 / QCM6125 / trinket）。其它控制器不适用。
> 构建来源固件：`13.1.22.2601230.1`；实机测试固件：`13.1.22.2511250.1` 的 recovery 槽。
>
> 说明：最终镜像**不可能字节级复现**（构建时间戳、gzip、cpio mtime 会变），
> 但功能一致。发行版镜像的 SHA256 见 `release-assets/SHA256SUMS`。

## 0. 环境

| 项 | 本仓库验证环境 |
|---|---|
| 系统 | Ubuntu 20.04 x86_64 |
| CPU / 内存 | 8 vCPU / 19 GB |
| 磁盘 | 源码 + out 约 100 GB（建议 200 GB+） |
| JDK | OpenJDK 8（`openjdk version "1.8.0_452"`） |
| Python | 3.8（需要 `python` 命令指向 python3：`apt install python-is-python3`） |
| 工具 | git、repo、make、gcc、flex、bison、zip、unzip、curl、rsync、bc、libssl-dev、libncurses5 |

```bash
sudo apt install -y git-core gnupg flex bison build-essential zip curl zlib1g-dev \
  gcc-multilib g++-multilib libc6-dev-i386 lib32ncurses5-dev x11proto-core-dev \
  libx11-dev lib32z1-dev libgl1-mesa-dev libxml2-utils xsltproc unzip fontconfig \
  python-is-python3 openjdk-8-jdk
```

## 1. 同步源码

```bash
# 脚本需要可执行位（Linux/macOS）
chmod +x <this-repo>/tools/*.sh <this-repo>/patches/*.sh

mkdir -p ~/twrp && cd ~/twrp
repo init -u https://github.com/minimal-manifest-twrp/platform_manifest_twrp_aosp.git -b twrp-11
```

把本仓库的 `local_manifests/*.xml` 放进 `.repo/local_manifests/`，然后同步：

```bash
cp -r <this-repo>/local_manifests/*.xml .repo/local_manifests/
repo sync -j8 --no-clone-bundle --no-tags
```

TWRP 的最小清单删掉了部分仓库，但树里仍有引用它们的 `Android.bp`。这五个
local manifest 把缺的补回来（AOSP `android-11.0.0_r29`）：

| 文件 | 补的仓库 | 为什么 |
|---|---|---|
| `av.xml` | `frameworks/av` | 部分 AOSP 模块引用 |
| `okhttp.xml` | `external/okhttp` | 同上 |
| `jpeg.xml` | `external/libjpeg-turbo` | 同上 |
| `extras.xml` | `external/junit,hamcrest,guava,mockito` | 测试依赖 |
| `vts.xml` | `test/vts`, `test/vts-testcase/hal` | soong 期望它们存在 |

## 2. 设备树与内核

设备树在 `device/byd/trinket/`。它引用三个**不随仓库分发**的文件：

```
device/byd/trinket/kernel
device/byd/trinket/recovery_dtbo.img
device/byd/trinket/dtb.img
```

从**你自己的**原厂 recovery 镜像里提取（BYD boot image 是 v2 + 24 字节偏移）：

```bash
# 拿原厂 recovery（能开机时）：
adb shell "su -c 'dd if=/dev/block/by-name/recovery_b of=/sdcard/stock_recovery.img bs=4M'"
adb pull /sdcard/stock_recovery.img

# 或者从已有备份（本机参考哈希）：
#   recovery_a  md5 27698cdd01cf5d0d86c8d7249dd0d41d
#   recovery_b  md5 0e84bb24f1fb401cc602d5e366d1e41c
```

```bash
cp -r <this-repo>/device/byd/trinket ~/twrp/device/byd/
python3 <this-repo>/tools/extract_stock.py stock_recovery.img ~/twrp/device/byd/trinket
# -> kernel / recovery_dtbo.img / dtb.img
```

## 3. 应用补丁

```bash
bash <this-repo>/patches/apply_patches.sh ~/twrp
```

补丁内容：

| 文件 | 改动 |
|---|---|
| `data.cpp` | 默认时区 `CST-8`（北京时间）；`tw_military_time=1`（24 小时制） |
| `etc/Android.mk` | vintf manifest 输出从 `vendor/etc/vintf/manifest` 改到 `system/etc/vintf/manifest`（否则 recovery/root 冲突） |
| `gui/theme/common/landscape.xml` | Advanced 页加两个按钮（USB 主机/设备模式），用主题的 `cmd` action，无需改 C++ |
| `build/make core/tasks/tools/compatibility.mk` | `host_shared_libs :=`（规避本环境构建时的只读目录报错） |

> 补丁 02 只影响构建环境，不影响设备功能。若你的环境不需要，可跳过。

## 4. 编译

```bash
cd ~/twrp
source build/envsetup.sh
lunch twrp_trinket-eng
export TARGET_PRODUCT=twrp_trinket TARGET_BUILD_VARIANT=eng
ALLOW_MISSING_DEPENDENCIES=true m recoveryimage
```

产物：`out/target/product/trinket/recovery.img`（约 26 MB，AOSP v0 格式）。
这个镜像**不能直接刷**，还要经过第 6 步重打包（BYD 的 v2 header 偏移）。

> `lunch` 不要用管道（`lunch ... | tail` 会跑在子 shell 里，环境丢失）。
> 如果 `m` 找不到产品，手动 `export TARGET_PRODUCT=... TARGET_BUILD_VARIANT=...`。

## 5. 主题

TWRP 源码树里的 `gui/theme` 是模板（占位符 `{themeversion}` `{cpu_pos}` 等）。
本内核/设备启动的 TWRP ramdisk 里没有 `/twres`，主题必须由重打包脚本注入。
先用脚本生成预处理版（需先应用补丁，才会有两个 USB 按钮）：

```bash
python3 <this-repo>/tools/make_theme.py ~/twrp <this-repo>/theme/twres7.tar.gz
```

规则（脚本内实现）：

```
common/ + landscape_hdpi/ + extra-languages/{languages,fonts}
删除 portrait.xml / watch.xml
{themeversion}->5；{statusicons_align}{cpu_pos}{clock_12_pos}{clock_24_pos}{battery_pos}->0
<resolution> 保持 1920x1200（设计尺寸，TWRP 会缩放到 1080）
```

## 6. HAL 与重打包

HAL 二进制来自设备（不随仓库分发）：

```bash
# Android 有 root，或进 TWRP（adb 已是 root）
<this-repo>/tools/extract_hal.sh <this-repo>/hal
```

重打包（关键一步：把 TWRP ramdisk 塞进 BYD v2 boot image）：

```bash
python3 <this-repo>/tools/repack.py \
  --stock   stock_recovery.img \
  --twrp    ~/twrp/out/target/product/trinket/recovery.img \
  --theme   <this-repo>/theme/twres7.tar.gz \
  --scripts <this-repo>/ramdisk/sbin \
  --hal     <this-repo>/hal \
  --fstab   <this-repo>/tools/fstab.final \
  --localtime <this-repo>/tools/shanghai.tz \
  --out     recovery_twrp_custom.img
```

`repack.py` 做的事：

1. 从 `--stock` 取 kernel / recovery_dtbo / dtb / header（BYD v2 偏移，见下）
2. 从 `--twrp` 取 TWRP ramdisk
3. 注入主题（**必须显式加入 `twres` 目录条目**，否则整个子树被内核忽略）
4. 取原厂 `init.recovery.qcom.rc` + 加 `boot_check_flag=1` + 加服务（mount_system / slot_report / automount_usb / bootctrl_hal）
5. 补丁 `init.rc`：`sys.usb.configfs 1`、`--root_seclabel=u:r:recovery:s0`
6. 放脚本、`fstab.final`、`/etc/localtime`
7. 注入 HAL 并生成 `bootctrl_hal.sh`（等 `hwservicemanager.ready` 再 exec）
8. 打包 gzip ramdisk，写回 v2 header，补零到原厂镜像大小

> v2 偏移：`ramdisk_size@16`；`recovery_dtbo_size@1632`；`recovery_dtbo_offset@1636`；
> `dtb_size@1648`。BYD 的 header 比 AOSP v1 多 24 字节，这就是不能直接刷 AOSP 镜像的原因。

## 7. 验证

```bash
# 1) 先只 boot，不写入
fastboot boot recovery_twrp_custom.img

# 2) TWRP 里确认
getprop ro.twrp.version            # 3.7.0_11-0
ls /sbin/*.sh                      # 脚本在位
mount | grep system_root           # 需 FUSE/手动挂载 System
cat /proc/cmdline | tr ' ' '\n' | grep slot_suffix   # bootloader 传入 _b

# 3) 确认高级页两个 USB 按钮、备份列表齐全
```

### 可复现性说明（已验证）

用本仓库 `tools/repack.py`、以相同的输入（原厂 `recovery_b.img` + 由 twrp-11 源码构建的
`recovery.img`）重打包，得到的 ramdisk **637 个条目的 mode 与内容 SHA-256 与发布镜像
`recovery_twrp_v26.img` 完全一致**（`theme` 生成也与发布版 86 个文件一致）。

整包 MD5 不会相同：gzip 头 mtime、cpio 条目 mtime 取决于构建时间。这属于元数据差异，
不影响功能。发布镜像的哈希见 `release-assets/SHA256SUMS`。

参考输入哈希（构建环境验证用）：

```
twrp raw recovery.img  md5  ec4111e63a60d22160f0b9cc9b010662  (26,021,888 B)
原厂 recovery_b.img    md5  0e84bb24f1fb401cc602d5e366d1e41c  (100,663,296 B)
```

## 常见构建错误

| 现象 | 原因 | 处理 |
|---|---|---|
| `cannot assign to readonly variable: PRODUCT_USE_DYNAMIC_PARTITIONS` | 变量放在 BoardConfig | 移到 `twrp_trinket.mk` |
| `Incorrect TARGET_2ND_ARCH_VARIANT` | 用了 armv7-a-neon | 改 `armv8-a` |
| `/usr/bin/env: python: No such file` | 缺 python 别名 | `apt install python-is-python3` |
| `AB_OTA_PARTITIONS must be defined` | A/B 产品未声明分区 | BoardConfig 增加 |
| `writing to readonly directory /lib64/libc++.so` | compatibility.mk | 应用补丁 02 |
| `No such file: test/vts/tools/build/Android.host_config.mk` | 最小清单缺 VTS | local_manifests/vts.xml |
| 未定义模块 `vts_proto_fuzzer_default` 等 | 缺 defaults | `ALLOW_MISSING_DEPENDENCIES=true` + 设备树 `*_stub` |
| 刷了黑屏 / `BootImage is Incomplete` | 用了 AOSP 格式或漏 dtbo/dtb | 用 `repack.py` |

更多设备侧问题见 [PITFALLS.md](PITFALLS.md)。
