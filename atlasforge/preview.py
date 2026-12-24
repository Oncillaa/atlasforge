"""Generate an offline atlas inspector, embedding the exact packed PNG."""
import base64
import re
from html import escape

_HTML = """<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; object-src 'none'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AtlasForge Lite · Atlas inspector</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#0d121b;color:#f1f5fb;font:15px/1.5 system-ui,sans-serif}
main{width:min(1200px,100%);margin:auto;padding:clamp(16px,5vw,58px)}
.eyebrow{color:#8edcf7;text-transform:uppercase;letter-spacing:.18em;font:700 12px/1.5 system-ui}
h1{font-size:clamp(32px,6vw,57px);line-height:1;margin:8px 0 15px;letter-spacing:-.05em}
header p,.hint{color:#a6b6cd}header{margin-bottom:28px}.metrics{display:flex;gap:8px;flex-wrap:wrap}
.metrics span{padding:5px 11px;background:#1a293c;border-radius:4px;color:#c9e8ff;font:13px/1.5 monospace}
.layout{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:22px;align-items:start}
section{min-width:0;background:#121d2b;padding:clamp(14px,3vw,26px);border:1px solid #293c53;border-radius:12px}
h2{font-size:18px;margin:0 0 12px}
.sheet{position:relative;max-width:100%;margin:auto;background:repeating-conic-gradient(#282f3a 0 25%,#343f4f 0 50%) 0 0/24px 24px}
.sheet img{display:block;width:100%;height:auto;image-rendering:pixelated}
.outline{position:absolute;border:1px solid #91e3ff70;background:transparent;padding:0;cursor:pointer}
.outline:hover,.outline:focus-visible,.outline[aria-pressed=true]{border:2px solid #98edff;background:#67d3ff2a;z-index:1}
input{width:100%;border:1px solid #3c5976;border-radius:5px;padding:8px;background:#0a131e;color:#f1f5fb;font:inherit}
ul{list-style:none;padding:0;margin:12px 0;max-height:54vh;overflow:auto}
li button{width:100%;text-align:left;background:none;border:0;border-bottom:1px solid #26384b;color:inherit;padding:9px;overflow-wrap:anywhere;cursor:pointer;font:inherit}
li button:hover,li button:focus-visible,li button[aria-pressed=true]{background:#263c52}
small{display:block;color:#a6bfd8;font:12px/1.5 monospace}
#info{min-height:1.6em;color:#bbf0fc;overflow-wrap:anywhere}
@media(max-width:700px){.layout{grid-template-columns:1fr}}
</style>
<main><header><div class="eyebrow">Oncilla / Asset tools</div><h1>Atlas inspector</h1>
<p>Inspect the packed pixels and click a frame to locate it on the sheet.</p>
<div class="metrics">@@METRICS@@</div></header>
<div class="layout"><section><h2>Texture</h2><div class="sheet" style="width:@@DISPLAY@@px">
<img alt="Transparent sprite atlas" width="@@WIDTH@@" height="@@HEIGHT@@" src="data:image/png;base64,@@PNG@@">@@BOXES@@
</div></section><section><h2>Frame index</h2>
<label><span class="hint">Filter by filename</span><input id="filter" type="search" placeholder="Search sprites…"></label>
<p id="info" role="status">No frame selected.</p><ul>@@ROWS@@</ul></section></div></main>
<script>
const rows = [...document.querySelectorAll('li')];
const picks = [...document.querySelectorAll('button[data-i]')];
const filter = document.getElementById('filter');
const outlines = [...document.querySelectorAll('.outline')];
function show(id) {
  for (const button of picks) {
    button.setAttribute('aria-pressed', String(button.dataset.i === id));
  }
  const row = id === '' ? null : rows[Number(id)];
  document.getElementById('info').textContent = row
    ? row.querySelector('strong').textContent + ' · ' + row.querySelector('small').textContent
    : 'No frame selected.';
}
for (const button of picks) {
  button.addEventListener('click', () => show(button.dataset.i));
}
filter.addEventListener('input', () => {
  const q = filter.value.trim().toLowerCase();
  rows.forEach((row, i) => {
    row.hidden = !row.querySelector('strong').textContent.toLowerCase().includes(q);
    outlines[i].hidden = row.hidden;
  });
  show('');
});
</script></html>
"""


def preview_html(manifest, atlas):
    meta, frames = manifest["meta"], manifest["frames"]
    width, height = meta["size"]["w"], meta["size"]["h"]
    fill = sum(r["w"] * r["h"] for r in frames.values()) / (width * height)
    boxes, rows = [], []
    for i, (name, r) in enumerate(frames.items()):
        title = escape(name, quote=True)
        x, y, w, h = (r[key] for key in ("x", "y", "w", "h"))
        label = f"{w}×{h} px · x {x}, y {y}"
        boxes.append(f'<button type="button" class="outline" aria-pressed="false" '
                     f'data-i="{i}" aria-label="{title}: {label}" '
                     f'style="left:{100*x/width:.8f}%;top:{100*y/height:.8f}%;'
                     f'width:{100*w/width:.8f}%;height:{100*h/height:.8f}%"></button>')
        rows.append(f'<li><button type="button" aria-pressed="false" data-i="{i}">'
                    f'<strong>{title}</strong><small>{label}</small></button></li>')
    values = {
        "METRICS": "".join(f"<span>{item}</span>" for item in
                           (f"{width} × {height} px", f"{len(frames)} frames",
                            f"{fill:.1%} frame coverage", f'{meta["padding"]} px padding')),
        "DISPLAY": str(min(720, max(width, min(width * 3, 560)))),
        "WIDTH": str(width),
        "HEIGHT": str(height),
        "PNG": base64.b64encode(atlas).decode("ascii"),
        "BOXES": "".join(boxes),
        "ROWS": "".join(rows),
    }
    # Substitute only source placeholders, never values that resemble a placeholder.
    return re.sub(r"@@([A-Z]+)@@", lambda match: values[match.group(1)], _HTML)
