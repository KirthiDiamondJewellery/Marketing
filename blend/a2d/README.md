v8_a2d.blend = /root/w/out/v8.blend (sha 38cc567b...) + scene/mods/v8_master_walkin_a2d.py (walk-in option A2d).
Reassemble: cat v8_a2d.blend.zst.part-0? > v8_a2d.blend.zst && zstd -d v8_a2d.blend.zst  (or python3 -m zstandard / python zstandard.ZstdDecompressor().copy_stream)
sha256 of the decompressed .blend: see v8_a2d.blend.sha256
