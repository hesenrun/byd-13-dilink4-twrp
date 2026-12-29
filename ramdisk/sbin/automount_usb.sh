#!/system/bin/sh
# 轮询 USB 存储（host 模式下才会出现），出现就挂载
mkdir -p /usb-otg /external_sd
while true; do
    if [ -b /dev/block/sdg1 ] && ! grep -q "^/dev/block/sdg1 " /proc/mounts 2>/dev/null; then
        mount -t vfat -o rw,utf8,shortname=mixed /dev/block/sdg1 /usb-otg 2>/dev/null && \
            echo "mounted sdg1 -> /usb-otg" >> /tmp/automount_usb.log
    fi
    if [ -b /dev/block/sdh1 ] && ! grep -q "^/dev/block/sdh1 " /proc/mounts 2>/dev/null; then
        mount -t vfat -o rw,utf8,shortname=mixed /dev/block/sdh1 /external_sd 2>/dev/null && \
            echo "mounted sdh1 -> /external_sd" >> /tmp/automount_usb.log
    fi
    sleep 3
done
