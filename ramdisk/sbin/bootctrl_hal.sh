#!/system/bin/sh
i=0
while [ "$(getprop hwservicemanager.ready)" != "true" ]; do
  i=$((i+1))
  [ $i -ge 100 ] && break
  sleep 0.1
done
exec /sbin/bootctrl_hal
