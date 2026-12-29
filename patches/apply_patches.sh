#!/usr/bin/env bash
# apply_patches.sh — apply this repo's source patches to a clean twrp-11 tree.
#
# Usage:
#   patches/apply_patches.sh <path/to/twrp-tree>
#
# Patches:
#   01-bootable-recovery.patch   data.cpp (CST-8 timezone, 24h default)
#                                etc/Android.mk (vintf manifest path)
#                                gui/theme/common/landscape.xml (USB mode buttons)
#   02-build-compat.patch        build/make compatibility.mk (skip host shared libs;
#                                works around a build-time failure in this environment)
#
# The repository's device tree + local manifests + build steps are documented
# in docs/BUILD.md.

set -e
TREE="${1:?usage: apply_patches.sh <twrp-tree>}"
HERE="$(cd "$(dirname "$0")" && pwd)"

apply() {
  local rel="$1" patch="$2"
  echo "== $rel =="
  git -C "$TREE/$rel" apply --check "$patch" 2>/dev/null \
    && git -C "$TREE/$rel" apply "$patch" \
    && echo "   applied" \
    || echo "   skip (already applied or tree differs)"
}

apply bootable/recovery "$HERE/01-bootable-recovery.patch"
apply build/make        "$HERE/02-build-compat.patch"
