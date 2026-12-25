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
:root{color-scheme:dark;--base:#0a0e16;--panel:#121c2d;--line:#29384e;--accent:#59a5fa;--text:#e9f1fb;--muted:#a9bbce;--mono:ui-monospace,SFMono-Regular,Consolas,"Liberation Mono",monospace}
*{box-sizing:border-box}body{margin:0;background:var(--base);color:var(--text);font:15px/1.5 system-ui,sans-serif}
.top{background:#0d1420;border-bottom:1px solid var(--line)}.top-inner,main{max-width:1260px;margin:auto;padding-inline:32px}.top-inner{height:64px;display:flex;align-items:center;gap:12px}.brand{display:flex;align-items:center;gap:9px;font-size:19px;font-weight:760;letter-spacing:-.7px}.logo{background:var(--accent);color:#091422;width:31px;height:31px;display:grid;place-items:center;border-radius:6px}.sep{height:18px;border-right:1px solid var(--line)}.top-label{color:var(--muted);font-size:13px}.local{margin-left:auto;font:11px var(--mono);color:#b4dfcf;white-space:nowrap}.local:before{content:"";display:inline-block;width:7px;height:7px;background:#83bfaa;border-radius:50%;margin-right:7px}
main{padding-top:29px;padding-bottom:30px}.eyebrow{color:var(--accent);text-transform:uppercase;letter-spacing:.13em;font:11px var(--mono);margin:0 0 8px}h1{font-size:clamp(34px,5vw,53px);line-height:1.04;margin:0;letter-spacing:-.065em;font-weight:650}h1 span{color:var(--accent)}header p,.hint{color:var(--muted)}header p{margin:10px 0 18px;font-size:14px}.metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border:1px solid var(--line);border-radius:7px;background:#101827;margin-bottom:16px}.metric{padding:12px 16px;border-right:1px solid var(--line)}.metric:last-child{border:0}.metric small{font:10px var(--mono);letter-spacing:.09em;color:var(--muted)}.metric strong{display:block;font:600 clamp(17px,2.4vw,27px)/1.5 var(--mono);letter-spacing:-.07em;margin-top:3px;color:var(--text)}.metric:nth-child(3) strong{color:var(--accent)}
.layout{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:16px;align-items:start}section{min-width:0;background:var(--panel);border:1px solid var(--line);border-radius:7px;overflow:hidden}.canvas{border-top:2px solid #31547c}.panel-head{padding:15px 18px;border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}h2{font-size:18px;margin:0;letter-spacing:-.4px}.panel-body{padding:17px 18px}.tag{font:10px var(--mono);color:#b7cde5;border:1px solid #344760;padding:3px 6px;border-radius:3px}.sheet-host{background:#0d1523;border:1px solid #29384e;padding:15px;border-radius:5px;display:flex;justify-content:center;align-items:center}.sheet{position:relative;max-width:100%;margin:auto;background:repeating-conic-gradient(#2b3544 0 25%,#3a485b 0 50%) 0 0/24px 24px;box-shadow:0 0 0 1px #48607b}.sheet[data-background=dark]{background:#090d15}.sheet[data-background=light]{background:#dce7f1}.sheet img{display:block;width:100%;height:auto;image-rendering:pixelated}.outline{position:absolute;border:1px solid #92caff88;background:transparent;padding:0;cursor:pointer}.outline:hover,.outline:focus-visible,.outline[aria-pressed=true]{border:2px solid #a7dbff;background:#59a5fa35;z-index:1}.sheet.no-outlines .outline:not([aria-pressed=true]){border-color:transparent}.toolbar{display:flex;align-items:center;gap:10px;margin-bottom:12px;flex-wrap:wrap;font-size:12px;color:var(--muted)}.toolbar label{display:flex;gap:6px;align-items:center}.toolbar label:last-child{margin-left:auto}input,select{border:1px solid #344760;border-radius:5px;padding:8px;background:#0b1422;color:var(--text);font:inherit}input[type=checkbox]{accent-color:var(--accent);cursor:pointer}select{font-size:12px;padding:6px 8px}input:focus-visible,select:focus-visible,button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.legend{display:flex;justify-content:space-between;flex-wrap:wrap;gap:3px;margin-top:10px;font:11px var(--mono);color:var(--muted)}.legend em{font-style:normal;color:var(--accent)}
.frame-search{display:block;width:100%;font-size:13px;margin:4px 0 0}.frame-search input{width:100%;margin-top:5px}.frame-list{list-style:none;padding:0;margin:6px 0 0;max-height:430px;overflow:auto;scrollbar-color:#405b73 #121c2d}.frame-list li button{width:100%;text-align:left;background:none;border:0;border-bottom:1px solid #29384e;color:inherit;padding:9px 10px;overflow-wrap:anywhere;cursor:pointer;font:13px/1.35 var(--mono)}.frame-list li button:hover,.frame-list li button:focus-visible,.frame-list li button[aria-pressed=true]{background:#20334c}.frame-list li button[aria-pressed=true]{box-shadow:inset 2px 0 var(--accent)}small{display:block;color:#a6bfd8;font:11px/1.45 var(--mono)}.selection{min-height:84px;border:1px solid #304762;background:#0d192a;border-radius:5px;padding:10px 12px;margin:12px 0}.selection-title{margin:0 0 5px;color:var(--accent);font:10px var(--mono);letter-spacing:.1em}#info{margin:0;color:var(--text);overflow-wrap:anywhere;font:13px/1.5 var(--mono)}.empty{color:var(--muted);font-size:13px;margin:14px 0 0}footer{margin-top:21px;display:flex;gap:12px;justify-content:space-between;flex-wrap:wrap;font:10px/1.5 var(--mono);color:var(--muted);letter-spacing:.04em}[hidden]{display:none!important}
@media(max-width:850px){.top-inner,main{padding-inline:19px}.metric{padding-inline:12px}.layout{grid-template-columns:minmax(0,1.1fr) minmax(0,1fr)}}
@media(max-width:680px){.top-inner,main{padding-inline:14px}.top-inner{height:54px;gap:8px}.brand{font-size:18px}.top-label{font-size:11px}.local{font-size:10px}main{padding-top:21px}.layout{grid-template-columns:1fr;gap:14px}.metric{padding:9px 12px}.metrics{grid-template-columns:repeat(2,minmax(0,1fr))}.metric:nth-child(2){border-right:0}.metric:nth-child(-n+2){border-bottom:1px solid var(--line)}.metric strong{font-size:23px}.panel-head,.panel-body{padding-inline:12px}.sheet-host{padding:10px}.frame-list{max-height:330px}.toolbar label:last-child{margin-left:0}.toolbar select{min-height:33px}}
</style>
<body><div class="top"><div class="top-inner"><div class="brand"><div class="logo" aria-hidden="true"><svg width="23" height="23" viewBox="0 0 24 24" fill="none"><rect x="3" y="3" width="10" height="10" rx="1" stroke="currentColor" stroke-width="2"/><rect x="15" y="3" width="6" height="6" rx="1" stroke="currentColor" stroke-width="2"/><rect x="3" y="15" width="6" height="6" rx="1" stroke="currentColor" stroke-width="2"/><rect x="11" y="11" width="10" height="10" rx="1" stroke="currentColor" stroke-width="2"/></svg></div>AtlasForge</div><span class="sep"></span><span class="top-label">Oncilla / Tools</span><span class="local">Offline inspector</span></div></div>
<main><header><div class="eyebrow">02 / TEXTURE WORKSPACE</div><h1>Atlas inspector<span>.</span></h1><p>Inspect packed pixels and click a frame to locate it on the sheet.</p></header>
<div class="metrics" aria-label="Atlas summary">@@METRICS@@</div>
<div class="layout"><section class="canvas"><div class="panel-head"><h2>Texture</h2><span class="tag">RGBA / PIXEL VIEW</span></div><div class="panel-body"><div class="toolbar"><label>Background <select id="background"><option value="checker">Checkerboard</option><option value="dark">Dark</option><option value="light">Light</option></select></label><label><input id="outlines" type="checkbox" checked> Frame outlines</label></div><div class="sheet-host"><div class="sheet" style="width:@@DISPLAY@@px" data-background="checker">
<img alt="Transparent sprite atlas" width="@@WIDTH@@" height="@@HEIGHT@@" src="data:image/png;base64,@@PNG@@">@@BOXES@@
</div></div><div class="legend"><span>Origin: top-left · No rotation</span><span><em>□</em> Select a rectangle</span></div></div></section><section><div class="panel-head"><h2>Frame index</h2><span id="visible-count" class="tag" role="status">@@COUNT@@ / @@COUNT@@</span></div><div class="panel-body">
<label class="frame-search"><span class="hint">Filter by filename</span><input id="filter" type="search" placeholder="Search sprites…"></label>
<div class="selection"><div class="selection-title">SELECTED FRAME</div><p id="info" role="status">No frame selected.</p></div><ul class="frame-list">@@ROWS@@</ul><p class="empty" id="empty" hidden>No matching frame. Try another filename.</p></div></section></div><footer><span>ATLASFORGE / LOCAL TEXTURE WORKBENCH</span><span>No uploads · Embedded PNG</span></footer></main>
<script>
const rows = [...document.querySelectorAll('li')];
const picks = [...document.querySelectorAll('button[data-i]')];
const filter = document.getElementById('filter');
const outlines = [...document.querySelectorAll('.outline')];
const sheet = document.querySelector('.sheet');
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
  let count = 0;
  rows.forEach((row, i) => {
    row.hidden = !row.querySelector('strong').textContent.toLowerCase().includes(q);
    outlines[i].hidden = row.hidden;
    if (!row.hidden) count++;
  });
  document.getElementById('visible-count').textContent = count + ' / ' + rows.length;
  document.getElementById('empty').hidden = count !== 0;
  show('');
});
document.getElementById('background').addEventListener('change', event => {sheet.dataset.background = event.target.value;});
document.getElementById('outlines').addEventListener('change', event => {sheet.classList.toggle('no-outlines', !event.target.checked);});
</script></body></html>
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
        "METRICS": "".join(f'<div class="metric"><small>{label}</small><strong>{value}</strong></div>' for label, value in
                           (("DIMENSIONS", f"{width} × {height}"), ("FRAMES", str(len(frames))),
                            ("COVERAGE", f"{fill:.1%}"), ("PADDING", f'{meta["padding"]} px'))),
        "COUNT": str(len(frames)),
        "DISPLAY": str(min(720, max(width, min(width * 3, 560)))),
        "WIDTH": str(width),
        "HEIGHT": str(height),
        "PNG": base64.b64encode(atlas).decode("ascii"),
        "BOXES": "".join(boxes),
        "ROWS": "".join(rows),
    }
    # Substitute only source placeholders, never values that resemble a placeholder.
    return re.sub(r"@@([A-Z]+)@@", lambda match: values[match.group(1)], _HTML)
