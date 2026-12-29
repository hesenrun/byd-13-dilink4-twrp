#!/system/bin/sh
# 切换到 USB 主机模式（可用 U 盘/读卡器；adb 会断）
echo host > /sys/devices/platform/soc/4e00000.ssusb/mode
sleep 2
echo "mode=$(cat /sys/devices/platform/soc/4e00000.ssusb/mode) blk=$(ls /dev/block/sd* 2>/dev/null | tr '\n' ' ')"
