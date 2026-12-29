#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
make_theme.py — build the pre-processed twres theme tarball from a TWRP source tree.

The TWRP theme in the source tree is a template: placeholders like
{themeversion}, {cpu_pos}, {clock_24_pos} are filled in at TWRP build time,
but this kernel/device pairing boots TWRP with a ramdisk that has no /twres,
so the theme has to be injected by tools/repack.py. The placeholders must be
resolved before injection or the status bar coordinates become 0 / invalid.

What this script does:
  * copies common/ + landscape_hdpi/ (1920x1200 design resolution — TWRP scales
    to the real 1920x1080 panel), plus extra-languages/{languages,fonts}
  * drops portrait.xml / watch.xml
  * replaces the placeholders:
        {themeversion} -> 5 (TW_THEME_VERSION)
        {statusicons_align} {cpu_pos} {clock_12_pos} {clock_24_pos} {battery_pos} -> 0
  * writes a tar.gz with a single top-level directory `twres7`

Usage:
  python3 tools/make_theme.py <twrp_tree> [out.tar.gz] [theme_dir]

  <twrp_tree>  path to the twrp-11 source tree
  [theme_dir]  default: bootable/recovery/gui/theme
  [out]        default: theme/twres7.tar.gz
"""
import os
import shutil
import sys
import tarfile
import tempfile

PROCESSED_DIR = "twres7"
PLACEHOLDERS = {
    "{themeversion}": "5",
    "{statusicons_align}": "0",
    "{cpu_pos}": "0",
    "{clock_12_pos}": "0",
    "{clock_24_pos}": "0",
    "{battery_pos}": "0",
}


def cope_into(src, dst):
    for name in os.listdir(src):
        s = os.path.join(src, name)
        d = os.path.join(dst, name)
        if os.path.isdir(s):
            shutil.copytree(s, d, dirs_exist_ok=True)
        else:
            shutil.copy2(s, d)


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: make_theme.py <twrp_tree> [out.tar.gz] [theme_dir]")
    tree = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join("theme", "twres7.tar.gz")
    theme_dir = sys.argv[3] if len(sys.argv) > 3 else os.path.join(
        tree, "bootable", "recovery", "gui", "theme")

    work = tempfile.mkdtemp(prefix="twres_build_")
    dst = os.path.join(work, PROCESSED_DIR)
    os.makedirs(dst)

    cope_into(os.path.join(theme_dir, "common"), dst)
    cope_into(os.path.join(theme_dir, "landscape_hdpi"), dst)
    cope_into(os.path.join(theme_dir, "extra-languages", "languages"),
              os.path.join(dst, "languages"))
    cope_into(os.path.join(theme_dir, "extra-languages", "fonts"),
              os.path.join(dst, "fonts"))

    for junk in ("portrait.xml", "watch.xml"):
        p = os.path.join(dst, junk)
        if os.path.exists(p):
            os.remove(p)

    for xml in ("ui.xml", "splash.xml"):
        p = os.path.join(dst, xml)
        if not os.path.exists(p):
            continue
        t = open(p, encoding="utf-8").read()
        for k, v in PLACEHOLDERS.items():
            t = t.replace(k, v)
        open(p, "w", encoding="utf-8").write(t)

    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    # deterministic-ish tar: sorted names, fixed mtime
    with tarfile.open(out, "w:gz", format=tarfile.GNU_FORMAT) as t:
        for root, dirs, files in os.walk(dst):
            dirs.sort()
            for fn in sorted(files):
                full = os.path.join(root, fn)
                arc = os.path.relpath(full, work)
                ti = t.gettarinfo(full, arcname=arc)
                ti.uid = ti.gid = 0
                ti.mtime = 0
                t.addfile(ti, open(full, "rb"))
    print("wrote", out, os.path.getsize(out))
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
