#!/system/bin/sh
# 全分区备份：运行时枚举 by-name，逐个 dd + sha256
# 用法： sh /sbin/backup_all.sh [目标目录] [--with-super] [--with-data] [--max-mb N]
# 默认跳过 super / userdata，并跳过大于 2GB 的节点（防止整盘节点）

DEST="/data/media/0/TWRP/allbackup-$(date +%Y%m%d-%H%M)"
WITH_SUPER=0
WITH_DATA=0
MAXMB=2048

while [ $# -gt 0 ]; do
    case "$1" in
        --with-super) WITH_SUPER=1 ;;
        --with-data)  WITH_DATA=1 ;;
        --max-mb)     shift; MAXMB="$1" ;;
        /*)           DEST="$1" ;;
    esac
    shift
done

mkdir -p "$DEST" || { echo "无法创建 $DEST"; exit 1; }
LOG="$DEST/manifest.txt"
: > "$LOG"
echo "# 全分区备份 $(date)" >> "$LOG"
echo "# 槽位: $(getprop ro.boot.slot_suffix)  单分区上限: ${MAXMB}MB" >> "$LOG"

# 先收集待备份列表
LIST=/tmp/backup_list.txt
: > "$LIST"
TOTAL=0
for e in /dev/block/by-name/*; do
    n=$(basename "$e")
    if [ "$n" = "userdata" ] && [ $WITH_DATA -eq 0 ]; then continue; fi
    if [ "$n" = "super" ]    && [ $WITH_SUPER -eq 0 ]; then continue; fi
    [ -b "$e" ] || continue
    bytes=$(blockdev --getsize64 "$e" 2>/dev/null)
    [ -z "$bytes" ] && continue
    mb=$((bytes / 1048576))
    if [ "$n" != "super" ] && [ "$n" != "userdata" ] && [ "$mb" -gt "$MAXMB" ]; then
        echo "SKIP $n (${mb}MB > ${MAXMB}MB)" >> "$LOG"
        continue
    fi
    echo "$n $e $bytes" >> "$LIST"
    TOTAL=$((TOTAL + 1))
done

echo "==================== 全分区备份 ===================="
echo "目标目录: $DEST"
echo "待备份:   $TOTAL 个分区"
echo "==================================================="

IDX=0
OK=0
FAIL=0
while read -r n e bytes; do
    IDX=$((IDX + 1))
    mb=$((bytes / 1048576))
    echo ""
    echo "[$IDX/$TOTAL] $n  (${mb}MB)"
    if dd if="$e" of="$DEST/$n.img" bs=4M 2>/dev/null; then
        sum=$(sha256sum "$DEST/$n.img" | cut -d' ' -f1)
        echo "$sum  $n.img  $bytes" >> "$LOG"
        echo "    ok  $(echo "$sum" | cut -c1-8)…"
        OK=$((OK + 1))
    else
        echo "FAIL $n" >> "$LOG"
        echo "    FAIL"
        rm -f "$DEST/$n.img"
        FAIL=$((FAIL + 1))
    fi
done < "$LIST"

echo ""
echo "==================== 完成 ===================="
echo "成功: $OK   失败: $FAIL   总计: $TOTAL"
echo "清单: $LOG"
echo "============================================="
echo "# 完成 $(date) 成功 $OK 失败 $FAIL" >> "$LOG"
