#!/system/bin/sh
# 开机自检：把 A/B 槽位相关证据写到 /tmp/slot_report.txt
OUT=/tmp/slot_report.txt
: > $OUT

echo "=== 1 /proc/cmdline (slot 相关) ===" >> $OUT
cat /proc/cmdline | tr ' ' '\n' | grep -i 'slot' >> $OUT 2>&1
echo "--- cmdline 全文 ---" >> $OUT
cat /proc/cmdline >> $OUT 2>&1

echo "" >> $OUT
echo "=== 2 属性 ===" >> $OUT
echo "ro.boot.slot_suffix = $(getprop ro.boot.slot_suffix)" >> $OUT
echo "ro.boot.slot        = $(getprop ro.boot.slot)" >> $OUT
echo "ro.boot.verifiedbootstate = $(getprop ro.boot.verifiedbootstate)" >> $OUT

echo "" >> $OUT
echo "=== 3 by-name 槽位分区 ===" >> $OUT
ls -l /dev/block/by-name/ | grep -E 'boot|recovery|dtbo|vbmeta' >> $OUT 2>&1

echo "" >> $OUT
echo "=== 4 misc 偏移 2048 起 64 字节 ===" >> $OUT
dd if=/dev/block/by-name/misc bs=1 skip=2048 count=64 2>/dev/null | od -A d -t x1 >> $OUT 2>&1

echo "" >> $OUT
echo "=== 5 misc 偏移 0 起 32 字节（BCB command）===" >> $OUT
dd if=/dev/block/by-name/misc bs=1 count=32 2>/dev/null | od -A d -t x1 >> $OUT 2>&1

echo "" >> $OUT
echo "=== 6 dm 映射 ===" >> $OUT
cat /proc/mounts | grep dm- >> $OUT 2>&1
ls -l /dev/block/mapper/ >> $OUT 2>&1

echo "" >> $OUT
echo "=== 7 super 逻辑分区内容指纹 ===" >> $OUT
for d in /dev/block/dm-*; do
    [ -b "$d" ] || continue
    echo -n "$d : " >> $OUT
    dd if=$d bs=1 skip=1080 count=2 2>/dev/null | od -An -t x1 | tr -d '\n' >> $OUT
    echo "" >> $OUT
done

echo "" >> $OUT
echo "=== done $(date) ===" >> $OUT
