"""Local command line and file I/O for AtlasForge Lite."""
import argparse
import io
import json
import os
from pathlib import Path
import sys
import tempfile

from PIL import Image, UnidentifiedImageError

from .layout import (
    AtlasError, ORDERS, PIXELS, SPRITES, Rect, check_layout, pack,
    validate_canvas, validate_padding,
)
from .preview import preview_html

FILE_BYTES = 64 * 1024 * 1024
ATLAS_FILE = "atlas.png"
MANIFEST_FILE = "atlas.json"
PREVIEW_FILE = "preview.html"
FORMAT = "atlasforge-lite/1"


def _png(path, decode=False):
    if path.stat().st_size > FILE_BYTES:
        raise AtlasError(f"PNG exceeds 64 MiB: {path.name!r}")
    try:
        with Image.open(path, formats=("PNG",)) as source:
            validate_canvas(*source.size)
            if source.is_animated or source.get_format_mimetype() == "image/apng":
                raise AtlasError(f"animated PNG is not supported: {path.name!r}")
            if decode:
                return source.convert("RGBA")
            size = source.size
            source.verify()
            return size
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError) as err:
        raise AtlasError(f"invalid PNG: {path.name!r}: {err}") from err


def discover(root):
    if not root.is_dir():
        raise AtlasError("input must be a directory")
    sources = {}
    for here, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if not (Path(here) / d).is_symlink())
        for filename in sorted(filenames):
            path = Path(here) / filename
            if path.suffix.lower() != ".png" or path.is_symlink() or not path.is_file():
                continue
            key = path.relative_to(root).as_posix()
            sources[key] = path
            if len(sources) > SPRITES:
                raise AtlasError(f"input has more than {SPRITES} PNG sprites")
    if not sources:
        raise AtlasError("no PNG sprites found")
    return sources


def _render(sources, frames, width, height, extrude=0):
    atlas = Image.new("RGBA", (width, height))
    nearest = Image.Resampling.NEAREST
    for name in sorted(frames):
        rect = frames[name]
        with _png(sources[name], decode=True) as image:
            if image.size != (rect.w, rect.h):
                raise AtlasError(f"sprite dimensions changed during packing: {name!r}")
            atlas.paste(image, (rect.x, rect.y))
            if extrude:
                w, h = image.size
                p = extrude
                # Copy four edge strips and four corners into the gutter.
                for s in (0, 1):
                    edge_x, dest_x = (0, rect.x - p) if not s else (w - 1, rect.right)
                    edge_y, dest_y = (0, rect.y - p) if not s else (h - 1, rect.bottom)
                    atlas.paste(image.crop((edge_x, 0, edge_x + 1, h)).resize((p, h), nearest),
                                (dest_x, rect.y))
                    atlas.paste(image.crop((0, edge_y, w, edge_y + 1)).resize((w, p), nearest),
                                (rect.x, dest_y))
                    for corner_y, target_y in ((0, rect.y - p), (h - 1, rect.bottom)):
                        atlas.paste(image.getpixel((edge_x, corner_y)),
                                    (dest_x, target_y, dest_x + p, target_y + p))
    buffer = io.BytesIO()
    atlas.save(buffer, format="PNG")
    return buffer.getvalue()


def _output_manifest(frames, width, height, args):
    return {
        "meta": {
            "format": FORMAT, "image": ATLAS_FILE, "size": {"w": width, "h": height},
            "padding": args.padding, "extrude": args.extrude, "sort": args.sort,
            "power_of_two": args.power_of_two,
        },
        "frames": {name: frames[name].as_dict() for name in sorted(frames)},
    }


def _output_json(data):
    # ASCII escapes safely serialize arbitrary legal filenames without losing Unicode.
    return (json.dumps(data, ensure_ascii=True, indent=2) + "\n").encode("utf-8")


def _safe_write_all(output, items, force):
    targets = [output / name for name in items]
    for path in targets:
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise AtlasError(f"not a regular output file: {path.name!r}")
        if path.exists() and not force:
            raise AtlasError(f"{path.name!r} exists; use --force to replace it")
    output.mkdir(parents=True, exist_ok=True)
    pending = []
    try:
        for path, data in zip(targets, items.values()):
            with tempfile.NamedTemporaryFile(dir=output, delete=False) as handle:
                pending.append((Path(handle.name), path))
                handle.write(data)
        for temp, path in pending:
            if force:
                temp.replace(path)
            else:
                os.link(temp, path)  # Atomic, and never overwrites a concurrent creation.
    finally:
        for temp, _ in pending:
            temp.unlink(missing_ok=True)


def _build(args):
    input_dir = args.input.resolve()
    output_dir = args.output.resolve() if args.output else None
    if output_dir and output_dir.is_relative_to(input_dir):
        raise AtlasError("output must be outside the input directory")
    if not args.dry_run and output_dir is None:
        raise AtlasError("--output is required unless using --dry-run")
    validate_canvas(args.max_width, args.max_height)
    validate_padding(args.padding)
    if not 0 <= args.extrude <= args.padding:
        raise AtlasError("--extrude must be between 0 and --padding")
    sources = discover(input_dir)
    sizes = {name: _png(path) for name, path in sources.items()}
    if sum(w * h for w, h in sizes.values()) > PIXELS:
        raise AtlasError(f"combined input exceeds {PIXELS:,} pixels")
    frames, width, height = pack(sizes, args.max_width, args.max_height, args.padding,
                                 args.sort, args.power_of_two)
    manifest = _output_manifest(frames, width, height, args)
    manifest_bytes = _output_json(manifest)
    if args.dry_run:
        print(manifest_bytes.decode("utf-8"), end="")
        return
    existing_preview = output_dir / PREVIEW_FILE
    if not args.preview and (existing_preview.exists() or existing_preview.is_symlink()):
        raise AtlasError(f"{PREVIEW_FILE!r} already exists; use --preview --force "
                         "to regenerate it or choose a fresh output directory")
    image_bytes = _render(sources, frames, width, height, args.extrude)
    items = {ATLAS_FILE: image_bytes, MANIFEST_FILE: manifest_bytes}
    if args.preview:
        items[PREVIEW_FILE] = preview_html(manifest, image_bytes).encode("utf-8", "backslashreplace")
    _safe_write_all(output_dir, items, args.force)
    print(f"Packed {len(frames)} sprites → {width}×{height}. Files: {', '.join(items)}")


def _unique_pairs(pairs):
    values = {}
    for key, value in pairs:
        if key in values:
            raise AtlasError(f"duplicate JSON key: {key!r}")
        values[key] = value
    return values


def _verify(args):
    if args.manifest.stat().st_size > 4 * 1024 * 1024:
        raise AtlasError("manifest exceeds 4 MiB")
    try:
        data = json.loads(args.manifest.read_text(encoding="utf-8"),
                          object_pairs_hook=_unique_pairs)
        meta = data["meta"]
        if meta["format"] != FORMAT or meta["image"] != ATLAS_FILE:
            raise AtlasError(f"expected {FORMAT} manifest and {ATLAS_FILE}")
        width, height = meta["size"]["w"], meta["size"]["h"]
        padding, extrude = meta["padding"], meta["extrude"]
        frames = {name: Rect(**rect) for name, rect in data["frames"].items()}
    except (AttributeError, KeyError, TypeError, json.JSONDecodeError,
            RecursionError, UnicodeError) as error:
        raise AtlasError("invalid atlas manifest") from error
    check_layout(frames, width, height, padding)
    if type(extrude) is not int or not 0 <= extrude <= padding:
        raise AtlasError("invalid extrusion")
    if meta.get("sort") not in ORDERS or type(meta.get("power_of_two")) is not bool:
        raise AtlasError("invalid sort or power-of-two flag")
    if meta["power_of_two"] and (width & (width - 1) or height & (height - 1)):
        raise AtlasError("manifest declares power-of-two but has a non-power-of-two side")
    image_path = args.image or args.manifest.with_name(ATLAS_FILE)
    if _png(image_path) != (width, height):
        raise AtlasError("atlas PNG dimensions do not match manifest")
    # Image.verify() validates the chunk stream, but does not decompress IDAT.
    # Bound dimensions first, then decode every pixel to reject broken bitmaps.
    with _png(image_path, decode=True) as bitmap:
        if bitmap.size != (width, height):
            raise AtlasError("decoded atlas PNG dimensions do not match manifest")
    print(f"Verified {len(frames)} frames in {width}×{height}: no collisions or overflow.")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="atlasforge", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("pack", help="pack PNGs from a folder, including subfolders")
    build.add_argument("input", type=Path)
    build.add_argument("-o", "--output", type=Path, help="directory outside the input tree")
    build.add_argument("--max-width", type=int, default=2048, help="default: 2048 px")
    build.add_argument("--max-height", type=int, default=2048, help="default: 2048 px")
    build.add_argument("--padding", type=int, default=2, help="gutter on every side (default: 2 px)")
    build.add_argument("--extrude", type=int, default=0, help="copy edges into the gutter (default: 0)")
    build.add_argument("--sort", choices=ORDERS, default="area", help="default: area")
    build.add_argument("--power-of-two", action="store_true", help="round both sides up within limits")
    build.add_argument("--preview", action="store_true", help="export a standalone HTML inspector")
    build.add_argument("--force", action="store_true", help="replace existing outputs")
    build.add_argument("--dry-run", action="store_true", help="print manifest and write nothing")
    verify = commands.add_parser("verify", help="check the manifest bounds, overlaps, and PNG size")
    verify.add_argument("manifest", type=Path)
    verify.add_argument("--image", type=Path, help="defaults to atlas.png beside the manifest")
    args = parser.parse_args(argv)
    try:
        (_build if args.command == "pack" else _verify)(args)
    except (AtlasError, OSError) as err:
        print(f"atlasforge: {err}", file=sys.stderr)
        return 2
    return 0
