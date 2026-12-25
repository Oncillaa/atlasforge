![AtlasForge Lite — Oncilla Digital Archive, illustrative cover](docs/brand/cover.jpg)

**[Interactive atlas preview](https://oncillaa.github.io/atlasforge/index.html)** · **[Download release v0.1.0](https://github.com/Oncillaa/atlasforge/releases/tag/v0.1.0)** · [CI tests](https://github.com/Oncillaa/atlasforge/actions/workflows/test.yml)

# AtlasForge Lite

**Pack loose PNG sprites into one transparent sheet, with coordinates you can verify.**

[Читать по-русски](README.ru.md) · [Atlas JSON](demo/packed/atlas.json) · [Offline inspector](demo/packed/preview.html)

![AtlasForge’s offline inspector in Chromium, with the original 12-sprite demo](docs/screenshot.png)

**Screenshots:** [Desktop inspector](docs/screenshot.png) · [Mobile frame search](docs/mobile.png) · [Original packed PNG texture](demo/packed/atlas.png). The screenshots are real runs of the bundled demo, not concept art.

For small games and UI kits that already have separate PNG files. AtlasForge gives you the sheet, stable pixel rectangles, and an optional browser inspector without an account, a local server, or a GUI packing step.

- Same inputs and settings produce the same layout, independent of how the file system enumerates your sprites.
- Configurable padding, optional edge extrusion for texture filtering, four sort modes, hard size caps, and power-of-two output.
- `--dry-run` previews the manifest without touching the disk. `verify` detects out-of-bounds slots, overlapping gutters, and dimension mismatches.
- Recursive inputs preserve paths as IDs, so `ui/arrow.png` and `hud/arrow.png` stay distinct.

## Quick start

Python 3.10+ and Pillow. Open a shell at the repository root:

```sh
python -m pip install .
atlasforge pack demo/sprites -o out --max-width 256 --max-height 256 --padding 3 --extrude 1 --preview
atlasforge verify out/atlas.json
```

Open `out/preview.html` in a browser. It embeds the actual PNG and works offline. Click an outline or a row to match positions and filenames; search by name to isolate frames. Switch between checkerboard, dark or light backgrounds and show/hide nonselected frame outlines to inspect transparency and pixel edges. The included demo packs 12 original Orbit UI shapes into 242 × 239 px.

```sh
atlasforge pack path/to/sprites --max-width 1024 --max-height 512 --sort height --power-of-two --dry-run
python -m unittest discover -s tests -v
```

Use `python -m atlasforge` in place of `atlasforge` if console scripts are not on your path. To rebuild the demo, first run `python demo/make_sprites.py` and repeat the packing example. Its icons are generated from simple geometry and covered by the repository's MIT license.

## Browser QA (optional)

The standard unit suite needs no browser. To exercise the actual offline demo in Chromium with Playwright installed, run `python tests/browser_smoke.py` (or add `--chromium /path/to/chromium`). It checks frame selection in both directions, filter counts and empty state, background/outlines, mobile layout and no outbound requests.

## Output contract

`atlas.png` is a straight-alpha RGBA PNG. There is no rotation, scale, color-profile conversion, or transparent trimming. Padding applies **on every side** inside each slot: `--padding 2` leaves four pixels between adjacent content rectangles. With `--extrude 1`, one ring of each sprite's edge pixels is repeated into its padding; the rest of the gutter stays transparent.

```json
{
  "meta": {
    "format": "atlasforge-lite/1",
    "image": "atlas.png",
    "size": {"w": 242, "h": 239},
    "padding": 3,
    "extrude": 1,
    "sort": "area",
    "power_of_two": false
  },
  "frames": {
    "ui/example.png": {"x": 3, "y": 3, "w": 50, "h": 28}
  }
}
```

Coordinates start at the image's top left. `x,y` is the first content pixel; `w,h` are sprite dimensions. The occupied content is the half-open rectangle `[x,x+w) × [y,y+h)`; gutters are excluded. For example, a Godot resource can use the sheet as `AtlasTexture.atlas` and `Rect2(x, y, w, h)` as its region. The JSON is this tool's own format, not a Unity or Godot importer.

## Limits and FAQ

- The named sorts are `area`, `height`, `width` (descending), and `name` (ascending). Names break ties; frame records are always written by name.
- Packing uses a best-short-side-fit free-rectangle heuristic, not exhaustive optimisation. If it says a frame does not fit, try another sort order or increase a limit. No multi-page output.
- Max 512 sprites, 8,192 px per side and 32 million pixels for the configured canvas; total source pixels are also capped at 32 million. Only static PNGs are accepted. Symbolic links are skipped.
- Outputs go outside the source tree. Normal writes refuse to replace files; use `--force` when you intend to overwrite the atlas. If a preview is already present, also pass `--preview` so it cannot become stale (or choose a fresh output folder). If the destination file system doesn't support hard links, write to a local NTFS/ext4/APFS folder first.
- Verification checks PNG chunk structure, pixel decoding, dimensions and geometry; it does not compare the atlas pixels to source files. Dry-run checks the PNG container and layout but does not composite the images. Exact PNG bytes can depend on the Pillow/zlib build even when the frame layout and image pixels are unchanged.

## Why an atlas?

Godot's [AtlasTexture documentation](https://docs.godotengine.org/en/stable/classes/class_atlastexture.html) explains how one texture plus a rectangle can represent an individual sprite. Unity's [Sprite Atlas manual](https://docs.unity3d.com/Manual/class-SpriteAtlas.html) covers combining sprite textures and the associated batching trade-offs. Use your engine's native packer if it already covers your workflow. This CLI is for when you need inspectable PNG and JSON files before engine import, or a reproducible build across tools. It does not measure renderer performance.

[MIT license](LICENSE).
