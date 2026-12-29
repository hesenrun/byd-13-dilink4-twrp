#!/system/bin/sh
# 找到 system 的 dm 设备，建 /dev/block/mapper 软链（满足 TWRP logical 解析），并挂到 /system_root
i=0
while [ $i -lt 20 ]; do
    for d in /dev/block/dm-*; do
        [ -b "$d" ] || continue
        grep -q "^$d " /proc/mounts 2>/dev/null && continue
        mkdir -p /system_root
        if mount -t ext4 -o ro "$d" /system_root 2>/dev/null; then
            if [ -f /system_root/system/build.prop ] || [ -f /system_root/build.prop ]; then
                mkdir -p /dev/block/mapper
                ln -sf "$d" /dev/block/mapper/system 2>/dev/null
                ln -sf "$d" /dev/block/mapper/system_a 2>/dev/null
                ln -sf "$d" /dev/block/mapper/system_b 2>/dev/null
                echo "mounted $d -> /system_root (mapper symlink created)" > /tmp/mount_system.log
                exit 0
            fi
            umount /system_root 2>/dev/null
        fi
    done
    i=$((i+1))
    sleep 3
done
echo "no system dm found" > /tmp/mount_system.log
exit 1
