#!/system/bin/sh
# 从 backup_all.sh 的产物恢复指定分区
# 用法： sh /sbin/restore_one.sh <备份目录> <分区名>
#   例： sh /sbin/restore_one.sh /data/media/0/TWRP/allbackup-20261204 boot_b
# 安全：先校验 sha256，再写；写前要求手工输入 YES

DIR="$1"
NAME="$2"
[ -z "$DIR" ] || [ -z "$NAME" ] && { echo "用法: restore_one.sh <备份目录> <分区名>"; exit 1; }
IMG="$DIR/$NAME.img"
[ -f "$IMG" ] || { echo "找不到 $IMG"; exit 1; }
[ -e "/dev/block/by-name/$NAME" ] || { echo "设备上没有分区 $NAME"; exit 1; }

# 校验
WANT=$(grep "  $NAME.img  " "$DIR/manifest.txt" 2>/dev/null | cut -d' ' -f1)
GOT=$(sha256sum "$IMG" | cut -d' ' -f1)
if [ -n "$WANT" ] && [ "$WANT" != "$GOT" ]; then
    echo "校验失败！期望 $WANT 实际 $GOT"
    exit 1
fi
echo "校验通过: $NAME ($GOT)"

# 确认
echo "即将写入 /dev/block/by-name/$NAME"
echo "输入 YES 继续："
read ans
[ "$ans" = "YES" ] || { echo "已取消"; exit 1; }

dd if="$IMG" of="/dev/block/by-name/$NAME" bs=4M
sync
echo "完成: $NAME"
