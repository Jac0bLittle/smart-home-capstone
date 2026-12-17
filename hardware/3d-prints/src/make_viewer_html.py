"""Wrap assembly/everything.glb in one self-contained HTML page (three.js inlined).

Opens by double-click in any browser, no install or internet needed: orbit, zoom,
jump to each assembly, click a part to see its name.
Build:  cd src/viewer && npm i three esbuild && \
        npx esbuild viewer.js --bundle --minify --format=iife --outfile=viewer.min.js
Then:   python3 src/make_viewer_html.py   (from hardware/3d-prints)
"""
import base64, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
GLB = os.path.join(HERE, "..", "assembly", "everything.glb")
JS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "viewer", "viewer.min.js")
OUT = os.path.join(HERE, "..", "assembly", "everything_viewer.html")

meta = {"views": {
    "all":     {"target": [170, 0, 20],  "eye": [170, -620, 420]},
    "tracker": {"target": [5, 0, 25],    "eye": [190, -260, 200]},
    "climate": {"target": [200, 40, 30], "eye": [330, -120, 150]},
    "sensors": {"target": [360, 0, 15],  "eye": [380, -190, 20]}}}
glb = base64.b64encode(open(GLB, "rb").read()).decode()
html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Smart home printed parts - assembly</title>
<style>body{{margin:0;overflow:hidden;font:14px system-ui,sans-serif}}#ui{{position:absolute;top:12px;left:12px;background:#fffd;
padding:10px 12px;border-radius:8px;box-shadow:0 1px 4px #0002;max-width:360px}}button{{margin:2px 4px 6px 0}}label{{display:block;margin-top:4px}}
#picked{{margin-top:8px;font-weight:600}}small{{color:#555}}</style></head><body>
<div id="ui"><b>Smart home printed parts</b><br><small>Drag to orbit, scroll to zoom, right-drag to pan.</small><br>
<button data-view="all">All</button><button data-view="tracker">Tracker</button><button data-view="climate">Fan + heater</button><button data-view="sensors">Sensor housings</button>
<div id="joints"><label>Pan <input id="pan" type="range" min="-90" max="90" value="0"> <span id="panv"></span></label>
<label>Tilt <input id="tilt" type="range" min="-65" max="65" value="0"> <span id="tiltv"></span></label></div>
<div id="picked">Click a part to see what it is</div>
<small>Servos, panel, fan, heater and boards are stand-in blocks that show where the real parts go.</small></div>
<script>window.ASSEMBLY_META={json.dumps(meta)};window.ASSEMBLY_GLB="{glb}";</script>
<script>{open(JS).read()}</script></body></html>"""
open(OUT, "w").write(html)
print("wrote", os.path.normpath(OUT), f"{len(html)/1e6:.1f} MB")
