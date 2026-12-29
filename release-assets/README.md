# release-assets

Built images live here locally, but they are **git-ignored** (`*.img`, `*.img.gz`).
Upload them as **GitHub Release assets** instead of committing them.

| file | size | sha256 |
|---|---|---|
| `recovery_twrp_v26.img` | 100,663,296 | `fb5544c1f2d0f189840af8e4156e4fa3b13bec03f9e80cafe7b091f159a25f38` |
| `recovery_twrp_v26.img.gz` | 28,865,597 | `7fd5372d6d8ba970242be1b66135eb3efb305d95d1e9b10c38ae95cceaba6280` |

`SHA256SUMS` is tracked.

## How to publish a release

```bash
gh release create v1.0.0 \
  release-assets/recovery_twrp_v26.img.gz \
  release-assets/SHA256SUMS \
  --title "TWRP v26 for BYD DiLink 4.0 (trinket)" \
  --notes-file docs/CHANGELOG.md
```

The 100 MB `.img` is just the uncompressed form of the `.gz`; share the `.gz`
in the release and keep the `.img` sha256 for verification.

## Verify before flashing

```bash
sha256sum -c SHA256SUMS
```

## Flashing (after verifying with `fastboot boot`)

```bash
fastboot boot recovery_twrp_v26.img        # test first, no write
fastboot flash recovery_b recovery_twrp_v26.img
```

Never flash both slots; keep `recovery_a` stock.
