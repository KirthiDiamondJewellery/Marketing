#!/usr/bin/env python3
"""Preview a library asset, optionally recoloured.
  python3 preview_asset.py <id> ['<recolor json>'] [out_name]
  e.g. python3 preview_asset.py sofa_02 '{"tint":"#efe7d8","sat":0.1,"val":1.5}' sofa_02_ivory   -> S/assets/thumbs/<out_name>.jpg (front | three-quarter | top)"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(S, 'mods'))
import bpy, common as C
from assetlib import instance
aid = sys.argv[1]; rc = json.loads(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].strip() else None; out = sys.argv[3] if len(sys.argv) > 3 else 'recolor_' + aid
C.reset_scene(); r = instance(aid, aid, recolor=rc); C.thumb([r], out)
