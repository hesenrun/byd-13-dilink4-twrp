#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
extract_stock.py — extract kernel / recovery_dtbo / dtb from a stock BYD recovery image.

The stock recovery image is a BYD variant of the AOSP v2 boot image:
  header page (4096)
  kernel
  ramdisk (gzip cpio)
  second
  recovery_dtbo
  dtb
All parts are page-aligned. Offsets are taken from the header itself.

Usage:
  python3 tools/extract_stock.py <stock_recovery.img> [out_dir]

Default out_dir: device/byd/trinket
"""
import os
import struct
import sys


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: extract_stock.py <stock_recovery.img> [out_dir]")
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join("device", "byd", "trinket")
    d = open(src, "rb").read()

    ksize = struct.unpack_from("<I", d, 8)[0]
    rsize = struct.unpack_from("<I", d, 16)[0]
    ssize = struct.unpack_from("<I", d, 24)[0]
    pg = struct.unpack_from("<I", d, 36)[0] or 4096
    dtbo_sz = struct.unpack_from("<I", d, 1632)[0]
    dtb_sz = struct.unpack_from("<I", d, 1648)[0]

    def pad(n):
        return (n + pg - 1) // pg * pg

    k_off = pg
    r_off = k_off + pad(ksize)
    s_off = r_off + pad(rsize)
    dtbo_off = s_off + pad(ssize)
    dtb_off = dtbo_off + pad(dtbo_sz)

    kernel = d[k_off:k_off + ksize]
    dtbo = d[dtbo_off:dtbo_off + dtbo_sz]
    dtb = d[dtb_off:dtb_off + dtb_sz]

    os.makedirs(out, exist_ok=True)
    for name, blob in (("kernel", kernel), ("recovery_dtbo.img", dtbo), ("dtb.img", dtb)):
        with open(os.path.join(out, name), "wb") as f:
            f.write(blob)
        print("%-20s %10d bytes -> %s" % (name, len(blob), os.path.join(out, name)))

    print("page_size:", pg)
    print("cmdline  :", d[64:64 + 512].split(b"\0")[0].decode("ascii", "ignore"))


if __name__ == "__main__":
    main()
