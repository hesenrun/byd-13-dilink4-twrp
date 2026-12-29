#!/system/bin/sh
# 切回 USB 设备模式（恢复 adb）
echo peripheral > /sys/devices/platform/soc/4e00000.ssusb/mode
sleep 2
echo "mode=$(cat /sys/devices/platform/soc/4e00000.ssusb/mode)"
