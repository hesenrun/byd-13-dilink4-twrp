#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
repack.py — build the final TWRP image for the BYD 13 controller (DiLink 4.0).

Inputs:
  --stock     stock recovery image of the device (recovery_a/b dump)
  --twrp      recovery.img built by TWRP (AOSP boot-image format, v0)
  --theme     TWRP theme tarball (made by tools/make_theme.py) or directory
  --scripts   directory with ramdisk sbin/*.sh
  --hal       directory with HAL binaries extracted from the device
  --fstab     final recovery.fstab
  --localtime TZif file (e.g. Asia/Shanghai), optional
  --out       output image path

What it does:
  1. takes kernel / recovery_dtbo / dtb and the v2+vendor header from --stock
  2. takes the TWRP ramdisk from --twrp
  3. injects theme, scripts, fstab, localtime
  4. replays stock init.recovery.qcom.rc + boot_check_flag + services
  5. patches init.rc (configfs=1, adbd seclabel recovery)
  6. injects HAL files for boot_control HIDL (slot switching)
  7. writes a BYD v2-format boot image padded to the stock image size

Compatible: Python 3.6+  (standard library only)
"""
import argparse
import gzip
import io
import os
import struct
import sys
import tarfile
import tempfile

# ---------------------------------------------------------------- helpers

def hdr_v2(d):
    return dict(
        k=struct.unpack_from("<I", d, 8)[0],
        r=struct.unpack_from("<I", d, 16)[0],
        s=struct.unpack_from("<I", d, 24)[0],
        pg=struct.unpack_from("<I", d, 36)[0] or 4096,
    )

def pad(n, pg):
    return (n + pg - 1) // pg * pg

def stock_parts(d):
    """Split a BYD v2 stock recovery image into header/kernel/ramdisk/second/dtbo/dtb."""
    h = hdr_v2(d)
    pg = h["pg"]
    rdtbo_sz = struct.unpack_from("<I", d, 1632)[0]
    dtb_sz = struct.unpack_from("<I", d, 1648)[0]
    k_off = pg
    r_off = k_off + pad(h["k"], pg)
    s_off = r_off + pad(h["r"], pg)
    dtbo_off = s_off + pad(h["s"], pg)
    dtb_off = dtbo_off + pad(rdtbo_sz, pg)
    return dict(
        hdr=d[:pg], page=pg,
        kernel=d[k_off:k_off + h["k"]],
        ramdisk=d[r_off:r_off + h["r"]],
        second=d[s_off:s_off + h["s"]],
        dtbo=d[dtbo_off:dtbo_off + rdtbo_sz],
        dtb=d[dtb_off:dtb_off + dtb_sz],
    )

def raw_ramdisk(d):
    """Extract the ramdisk from an AOSP-format recovery.img (v0/v1)."""
    k = struct.unpack_from("<I", d, 8)[0]
    r = struct.unpack_from("<I", d, 16)[0]
    pg = struct.unpack_from("<I", d, 36)[0] or 4096
    off = pg + pad(k, pg)
    rd = d[off:off + r]
    return gzip.decompress(rd) if rd[:2] == b"\x1f\x8b" else rd

def cpio_parse(data):
    out = []
    pos = 0
    while pos + 110 <= len(data):
        if data[pos:pos + 6] != b"070701":
            break
        f = lambda i: int(data[pos + 6 + i * 8:pos + 6 + i * 8 + 8], 16)
        ino, mode, uid, gid, nlink, mtime, size = (f(0), f(1), f(2), f(3), f(4), f(5), f(6))
        dmaj, dmin, rmaj, rmin, nsz, chk = f(7), f(8), f(9), f(10), f(11), f(12)
        name = data[pos + 110:pos + 110 + nsz - 1].decode("utf-8", "ignore")
        hl = 110 + nsz
        do = pos + hl + ((4 - hl % 4) % 4)
        body = data[do:do + size]
        nxt = do + size
        nxt += (4 - nxt % 4) % 4
        out.append(dict(mode=mode, uid=uid, gid=gid, nlink=nlink, mtime=mtime,
                        data=body, dmaj=dmaj, dmin=dmin, rmaj=rmaj, rmin=rmin, name=name))
        pos = nxt
        if name == "TRAILER!!!":
            break
    return out

def cpio_emit(entries):
    out = bytearray()
    ino = 900000
    for e in entries:
        nm = e["name"].encode() + b"\0"
        ino += 1
        out += b"070701" + b"".join(("%08X" % v).encode() for v in (
            ino, e["mode"], e["uid"], e["gid"], e["nlink"], e["mtime"], len(e["data"]),
            e["dmaj"], e["dmin"], e["rmaj"], e["rmin"], len(nm), 0))
        out += nm
        while len(out) % 4:
            out += b"\0"
        out += e["data"]
        while len(out) % 4:
            out += b"\0"
    return bytes(out)

def find(entries, name):
    for e in entries:
        if e["name"] == name:
            return e
    return None

def ensure_dir(entries, names, path, mtime=0):
    if path in names:
        return
    entries.append(dict(mode=0o40755, uid=0, gid=0, nlink=2, mtime=mtime, data=b"",
                        dmaj=0, dmin=0, rmaj=0, rmin=0, name=path))
    names.add(path)

def put(entries, names, name, body, mode=0o100755, mtime=0):
    e = find(entries, name)
    if e:
        e["data"] = body
        e["mode"] = mode
    else:
        entries.append(dict(mode=mode, uid=0, gid=0, nlink=1, mtime=mtime, data=body,
                            dmaj=0, dmin=0, rmaj=0, rmin=0, name=name))
        names.add(name)

def ensure_parents(entries, names, fullpath):
    parts = fullpath.split("/")[:-1]
    cur = ""
    for p in parts:
        cur = p if not cur else cur + "/" + p
        ensure_dir(entries, names, cur)

# ---------------------------------------------------------------- init data

INIT_EXTRA = b"""
service mount_system /system/bin/sh /sbin/mount_system.sh
    class late_start
    user root
    seclabel u:r:recovery:s0
    oneshot

service slot_report /system/bin/sh /sbin/slot_report.sh
    class late_start
    user root
    seclabel u:r:recovery:s0
    oneshot

service automount_usb /system/bin/sh /sbin/automount_usb.sh
    class late_start
    user root
    seclabel u:r:recovery:s0
    oneshot

service bootctrl_hal /system/bin/sh /sbin/bootctrl_hal.sh
    class late_start
    user root
    seclabel u:r:recovery:s0
    disabled

on property:hwservicemanager.ready=true
    start bootctrl_hal

on fs
    start mount_system
    start automount_usb
    start slot_report
"""

# HAL binaries: (source name in --hal dir, destination inside ramdisk, mode)
HAL_FILES = [
    ("bootctrl.trinket.so",               "system/lib64/hw/bootctrl.trinket.so",                 0o100644),
    ("bootctrl.trinket.so",               "system/lib64/hw/bootctrl.qcom.so",                    0o100644),
    ("android.hardware.boot@1.0-impl.so", "system/lib64/hw/android.hardware.boot@1.0-impl.so",   0o100644),
    ("libhwbinder.so",                    "system/lib64/libhwbinder.so",                         0o100644),
    ("libion.so",                         "system/lib64/libion.so",                              0o100644),
    ("librecovery_updater_msm.so",        "system/lib64/librecovery_updater_msm.so",             0o100644),
    ("android.hardware.boot@1.0-service", "sbin/bootctrl_hal",                                   0o100755),
]

# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stock", required=True, help="stock recovery image")
    ap.add_argument("--twrp", required=True, help="recovery.img built by TWRP")
    ap.add_argument("--theme", required=True, help="theme tar.gz or directory")
    ap.add_argument("--scripts", required=True, help="ramdisk sbin scripts directory")
    ap.add_argument("--hal", required=True, help="HAL binaries directory")
    ap.add_argument("--fstab", required=True, help="final recovery.fstab")
    ap.add_argument("--localtime", default=None, help="TZif file for /etc/localtime")
    ap.add_argument("--out", required=True, help="output image")
    args = ap.parse_args()

    stock = open(args.stock, "rb").read()
    sp = stock_parts(stock)
    pg = sp["page"]

    # ----- stock ramdisk bits (init.recovery.qcom.rc, ueventd.rc)
    s_rd = sp["ramdisk"]
    if s_rd[:2] == b"\x1f\x8b":
        s_rd = gzip.decompress(s_rd)
    s_entries = cpio_parse(s_rd)
    sq = find(s_entries, "init.recovery.qcom.rc")
    su = find(s_entries, "ueventd.rc")
    if sq is None:
        sys.exit("error: init.recovery.qcom.rc not found in stock ramdisk")
    if su is None:
        sys.exit("error: ueventd.rc not found in stock ramdisk")

    # ----- TWRP ramdisk
    entries = cpio_parse(raw_ramdisk(open(args.twrp, "rb").read()))
    names = {e["name"] for e in entries}
    print("twrp ramdisk entries:", len(entries))

    # ----- theme
    tmpdir = tempfile.mkdtemp(prefix="twres_")
    if os.path.isdir(args.theme):
        theme_root = args.theme
    else:
        with tarfile.open(args.theme, "r:gz") as t:
            t.extractall(tmpdir)
        roots = [os.path.join(tmpdir, d) for d in os.listdir(tmpdir)
                 if os.path.isdir(os.path.join(tmpdir, d))]
        theme_root = roots[0] if roots else tmpdir
    # locate the directory that contains ui.xml
    while not os.path.exists(os.path.join(theme_root, "ui.xml")):
        subs = [os.path.join(theme_root, d) for d in os.listdir(theme_root)
                if os.path.isdir(os.path.join(theme_root, d))]
        if not subs:
            sys.exit("error: ui.xml not found in theme")
        theme_root = subs[0]

    # cpio requires an explicit entry for the twres directory itself
    ensure_dir(entries, names, "twres")

    for dirpath, dirnames, filenames in os.walk(theme_root):
        rel = os.path.relpath(dirpath, theme_root).replace("\\", "/")
        prefix = "twres" if rel == "." else "twres/" + rel
        for d in dirnames:
            ensure_dir(entries, names, prefix + "/" + d)
    for dirpath, dirnames, filenames in os.walk(theme_root):
        rel = os.path.relpath(dirpath, theme_root).replace("\\", "/")
        prefix = "twres" if rel == "." else "twres/" + rel
        for fn in filenames:
            p = prefix + "/" + fn
            body = open(os.path.join(dirpath, fn), "rb").read()
            put(entries, names, p, body, 0o100644)

    # ----- stock init.recovery.qcom.rc + boot_check_flag + services
    qc = bytearray(sq["data"])
    if b"boot_check_flag" not in qc:
        add = (b"on init\n"
               b"    write /sys/module/qc_mcu_interact/parameters/boot_check_flag 1\n")
        qc = qc.replace(b"on init\n", add, 1) if b"on init\n" in qc else qc + b"\n" + add
    if b"mount_system" not in qc:
        qc += b"\n" + INIT_EXTRA
    put(entries, names, "init.recovery.qcom.rc", bytes(qc), 0o100644)

    # ----- init.rc patches (USB configfs + adbd domain)
    ir = find(entries, "system/etc/init/hw/init.rc")
    if ir is None:
        print("warning: init.rc not found, skipping USB patches")
    else:
        t = ir["data"]
        t = t.replace(b"setprop sys.usb.configfs 0", b"setprop sys.usb.configfs 1")
        t = t.replace(b"--root_seclabel=u:r:su:s0", b"--root_seclabel=u:r:recovery:s0")
        ir["data"] = t

    # ----- ueventd.rc from stock
    put(entries, names, "ueventd.rc", su["data"], 0o100644)

    # ----- ramdisk scripts
    for fn in sorted(os.listdir(args.scripts)):
        if not fn.endswith(".sh"):
            continue
        p = os.path.join(args.scripts, fn)
        put(entries, names, "sbin/" + fn, open(p, "rb").read(), 0o100755)
        print("script:", fn)

    # ----- fstab
    fstab = open(args.fstab, "rb").read()
    replaced = False
    for cand in ("system/etc/recovery.fstab", "etc/recovery.fstab", "etc/twrp.fstab"):
        if find(entries, cand) is not None:
            put(entries, names, cand, fstab, 0o100644)
            replaced = True
            break
    if not replaced:
        ensure_parents(entries, names, "system/etc/recovery.fstab")
        put(entries, names, "system/etc/recovery.fstab", fstab, 0o100644)

    # ----- localtime
    if args.localtime:
        put(entries, names, "etc/localtime", open(args.localtime, "rb").read(), 0o100644)

    # ----- HAL (boot_control HIDL)
    for src, dst, mode in HAL_FILES:
        p = os.path.join(args.hal, src)
        if not os.path.exists(p):
            sys.exit("error: missing HAL file %s — run tools/extract_hal.sh first" % p)
        ensure_parents(entries, names, dst)
        put(entries, names, dst, open(p, "rb").read(), mode)
        print("hal:", src, "->", dst)

    # ----- bootctrl wrapper
    wrapper = (b"#!/system/bin/sh\n"
               b"i=0\n"
               b"while [ \"$(getprop hwservicemanager.ready)\" != \"true\" ]; do\n"
               b"  i=$((i+1))\n"
               b"  [ $i -ge 100 ] && break\n"
               b"  sleep 0.1\n"
               b"done\n"
               b"exec /sbin/bootctrl_hal\n")
    put(entries, names, "sbin/bootctrl_hal.sh", wrapper, 0o100755)

    # ----- emit ramdisk
    entries = [x for x in entries if x["name"] != "TRAILER!!!"]
    entries.append(dict(mode=0, uid=0, gid=0, nlink=1, mtime=0, data=b"",
                        dmaj=0, dmin=0, rmaj=0, rmin=0, name="TRAILER!!!"))
    cpio = cpio_emit(entries)
    # deterministic gzip header (mtime=0)
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", compresslevel=6, mtime=0) as gz:
        gz.write(cpio)
    gz_bytes = buf.getvalue()
    print("entries:", len(entries), "ramdisk:", len(cpio), "->", len(gz_bytes))

    # ----- assemble BYD v2 image using stock header
    header = bytearray(sp["hdr"])
    struct.pack_into("<I", header, 16, len(gz_bytes))
    nd = pg + pad(len(sp["kernel"]), pg) + pad(len(gz_bytes), pg)
    struct.pack_into("<Q", header, 1636, nd)
    img = bytearray()
    img += header
    for blob in (sp["kernel"], gz_bytes, sp["dtbo"], sp["dtb"]):
        img += blob
        img += b"\0" * (pad(len(blob), pg) - len(blob))
    if len(img) < len(stock):
        img += b"\0" * (len(stock) - len(img))
    open(args.out, "wb").write(img)
    print("wrote", args.out, len(img))

if __name__ == "__main__":
    main()
