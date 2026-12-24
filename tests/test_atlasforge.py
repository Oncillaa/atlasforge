import base64
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import random
import struct
import tempfile
import unittest
import zlib

from PIL import Image

from atlasforge.cli import main
from atlasforge.layout import AtlasError, Rect, check_layout, pack
from atlasforge.preview import preview_html


class LayoutTests(unittest.TestCase):
    def test_padding_wraps_both_slots(self):
        frames, w, h = pack({"a": (3, 5), "b": (3, 5)}, 14, 9)
        self.assertEqual((w, h), (14, 9))
        self.assertEqual(frames, {"a": Rect(2, 2, 3, 5), "b": Rect(9, 2, 3, 5)})

    def test_boundary_touch_accepted(self):
        check_layout({"a": Rect(0, 0, 7, 9), "b": Rect(7, 0, 2, 9)}, 9, 9, 0)

    def test_collision_padded_only(self):
        frames = {"a": Rect(2, 2, 5, 5), "b": Rect(8, 2, 3, 3)}
        with self.assertRaisesRegex(AtlasError, "collision"):
            check_layout(frames, 15, 15, 2)

    def test_overflow_padded_only(self):
        with self.assertRaisesRegex(AtlasError, "overflow"):
            check_layout({"a": Rect(2, 1, 5, 5)}, 10, 10, 2)

    def test_no_rotation_to_force_fit(self):
        with self.assertRaisesRegex(AtlasError, "does not fit"):
            pack({"a": (4, 12)}, 12, 4, padding=0)

    def test_power_of_two_rounds_within_limits(self):
        _, w, h = pack({"a": (9, 12)}, 30, 25, power_of_two=True)
        self.assertEqual((w, h), (16, 16))
        with self.assertRaisesRegex(AtlasError, "does not fit"):
            pack({"a": (24, 12)}, 30, 25, power_of_two=True)

    def test_shuffle_invariant_in_each_order(self):
        items = [("a", (12, 13)), ("b", (7, 5)), ("c", (12, 13)), ("d", (2, 10))]
        for order in ("area", "height", "width", "name"):
            with self.subTest(order=order):
                self.assertEqual(pack(dict(items), 48, 48, order=order),
                                 pack(dict(reversed(items)), 48, 48, order=order))

    def test_sort_choice_changes_position(self):
        items = {"a": (4, 4), "z": (18, 19)}
        self.assertEqual(pack(items, 64, 64, order="name")[0]["a"].x, 2)
        self.assertEqual(pack(items, 64, 64, order="area")[0]["z"].x, 2)

    def test_seeded_layouts_no_pixel_collisions(self):
        rng = random.Random(26)
        for _ in range(12):
            sizes = {str(n): (rng.randrange(1, 18), rng.randrange(1, 18)) for n in range(24)}
            frames, w, h = pack(sizes, 140, 140, padding=2)
            cells = set()
            for rect in frames.values():
                for x in range(rect.x - 2, rect.right + 2):
                    for y in range(rect.y - 2, rect.bottom + 2):
                        self.assertTrue(0 <= x < w and 0 <= y < h)
                        self.assertNotIn((x, y), cells)
                        cells.add((x, y))

    def test_size_cap(self):
        with self.assertRaisesRegex(AtlasError, "canvas"):
            pack({"a": (1, 1)}, 8192, 8192)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.inputs = self.root / "source"
        self.inputs.mkdir()
        self.out = self.root / "out"

    def sprite(self, name, size=(5, 4), rgba=(10, 20, 200, 125)):
        target = self.inputs / name
        target.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGBA", size, rgba).save(target)
        return target

    def execute(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(list(map(str, args)))
        return code, stdout.getvalue(), stderr.getvalue()

    def test_output_contains_exact_rgba_and_empty_padding(self):
        a = self.sprite("ui/кнопка.PNG")
        b = self.sprite("fx/arrow.png", (4, 12), (31, 51, 73, 255))
        self.assertEqual(self.execute("pack", self.inputs, "-o", self.out, "--preview")[0], 0)
        data = json.loads((self.out / "atlas.json").read_text())
        with Image.open(self.out / "atlas.png") as atlas:
            self.assertEqual(atlas.mode, "RGBA")
            for path in (a, b):
                f = data["frames"][path.relative_to(self.inputs).as_posix()]
                x, y, w, h = (f[k] for k in ("x", "y", "w", "h"))
                with Image.open(path) as original:
                    self.assertEqual(atlas.crop((x, y, x + w, y + h)).tobytes(), original.tobytes())
                self.assertEqual(atlas.getpixel((x - 1, y - 1)), (0, 0, 0, 0))
        encoded = base64.b64encode((self.out / "atlas.png").read_bytes()).decode()
        self.assertIn(encoded, (self.out / "preview.html").read_text(encoding="utf-8"))
        self.assertEqual(self.execute("verify", self.out / "atlas.json")[0], 0)

    def test_dry_run_writes_nothing_and_matches_output(self):
        self.sprite("a.png")
        code, stdout, stderr = self.execute("pack", self.inputs, "-o", self.out, "--dry-run")
        self.assertEqual((code, stderr), (0, ""))
        self.assertFalse(self.out.exists())
        self.assertIn("a.png", json.loads(stdout)["frames"])
        self.assertEqual(self.execute("pack", self.inputs, "-o", self.out)[0], 0)
        self.assertEqual(json.loads(stdout), json.loads((self.out / "atlas.json").read_text()))

    def test_extrusion_copies_all_distinct_corners(self):
        p = self.sprite("a.png", (2, 2))
        corners = [(8, 1, 1, 16), (1, 12, 1, 33), (1, 1, 21, 44), (1, 12, 30, 95)]
        image = Image.new("RGBA", (2, 2))
        for i, pixel in enumerate(corners):
            image.putpixel((i % 2, i // 2), pixel)
        image.save(p)
        self.assertEqual(self.execute("pack", self.inputs, "-o", self.out,
                                     "--padding", 3, "--extrude", 2)[0], 0)
        with Image.open(self.out / "atlas.png") as atlas:
            self.assertEqual(atlas.size, (8, 8))
            self.assertEqual([atlas.getpixel(pos) for pos in [(1, 1), (6, 1), (1, 6), (6, 6)]],
                             corners)
            self.assertEqual(atlas.getpixel((0, 0)), (0, 0, 0, 0))

    def test_oversized_extrude(self):
        self.sprite("a.png")
        code, _, err = self.execute("pack", self.inputs, "--dry-run", "--padding", 1, "--extrude", 2)
        self.assertEqual(code, 2)
        self.assertIn("extrude", err)

    def test_fail_without_overwrite_and_allow_force(self):
        self.sprite("a.png")
        self.out.mkdir()
        png = self.out / "atlas.png"
        png.write_bytes(b"keep")
        code, _, err = self.execute("pack", self.inputs, "-o", self.out)
        self.assertEqual(code, 2)
        self.assertIn("--force", err)
        self.assertEqual(png.read_bytes(), b"keep")
        self.assertFalse((self.out / "atlas.json").exists())
        self.assertEqual(self.execute("pack", self.inputs, "-o", self.out, "--force")[0], 0)

    def test_no_stale_preview_after_force_repack(self):
        self.sprite("a.png", (5, 6))
        self.assertEqual(self.execute("pack", self.inputs, "-o", self.out, "--preview")[0], 0)
        before = {path.name: path.read_bytes() for path in self.out.iterdir()}
        self.sprite("a.png", (17, 11))
        code, stdout, err = self.execute("pack", self.inputs, "-o", self.out, "--force")
        self.assertEqual(code, 2)
        self.assertIn("--preview", err)
        self.assertEqual({path.name: path.read_bytes() for path in self.out.iterdir()}, before)
        self.assertEqual(self.execute("pack", self.inputs, "-o", self.out, "--force", "--dry-run")[0], 0)
        self.assertEqual({path.name: path.read_bytes() for path in self.out.iterdir()}, before)
        self.assertEqual(self.execute("pack", self.inputs, "-o", self.out, "--force", "--preview")[0], 0)
        encoded = base64.b64encode((self.out / "atlas.png").read_bytes()).decode()
        preview = (self.out / "preview.html").read_bytes()
        self.assertNotEqual(preview, before["preview.html"])
        self.assertIn(encoded.encode(), preview)

    def test_output_rejects_input_subdirectory(self):
        self.sprite("a.png")
        self.assertEqual(self.execute("pack", self.inputs, "-o", self.inputs / "bad")[0], 2)
        self.assertFalse((self.inputs / "bad").exists())

    def test_bad_image_rejected_without_writes(self):
        (self.inputs / "a.png").write_bytes(b"not a PNG")
        code, _, err = self.execute("pack", self.inputs, "-o", self.out)
        self.assertEqual(code, 2)
        self.assertIn("invalid PNG", err)
        self.assertFalse(self.out.exists())

    def test_apng_rejected(self):
        p = self.inputs / "animated.png"
        a = Image.new("RGBA", (4, 6), (1, 2, 3, 90))
        b = Image.new("RGBA", (4, 6), (1, 2, 3, 130))
        a.save(p, save_all=True, append_images=[b], duration=100)
        code, _, err = self.execute("pack", self.inputs, "-o", self.out)
        self.assertEqual(code, 2)
        self.assertIn("animated PNG", err)

    def test_verify_rejects_tampered_dimensions(self):
        self.sprite("a.png")
        self.execute("pack", self.inputs, "-o", self.out)
        Image.new("RGBA", (200, 200)).save(self.out / "atlas.png")
        code, _, err = self.execute("verify", self.out / "atlas.json")
        self.assertEqual(code, 2)
        self.assertIn("dimensions", err)

    def test_verify_rejects_corrupt_idat_with_valid_crc(self):
        self.sprite("a.png")
        self.assertEqual(self.execute("pack", self.inputs, "-o", self.out)[0], 0)
        image = self.out / "atlas.png"
        original = image.read_bytes()
        chunks = [original[:8]]
        offset = 8
        damaged = False
        while offset < len(original):
            size = struct.unpack_from(">I", original, offset)[0]
            kind = original[offset + 4:offset + 8]
            data = original[offset + 8:offset + size + 8]
            if kind == b"IDAT" and not damaged:
                data = b"invalid zlib payload"
                damaged = True
            chunks.append(struct.pack(">I", len(data)) + kind + data
                          + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))
            offset += size + 12
        self.assertTrue(damaged)
        image.write_bytes(b"".join(chunks))
        with Image.open(image) as crc_only:
            crc_only.verify()  # A chunk-only check misses this failure.
        code, _, err = self.execute("verify", self.out / "atlas.json")
        self.assertEqual(code, 2)
        self.assertIn("invalid PNG", err)

    def test_verify_rejects_duplicate_keys(self):
        self.out.mkdir()
        path = self.out / "atlas.json"
        path.write_text('{"frames": {}, "frames": {}}')
        code, _, err = self.execute("verify", path)
        self.assertEqual(code, 2)
        self.assertIn("duplicate JSON key", err)

    def test_pack_is_byte_identical_in_two_builds(self):
        self.sprite("a.png")
        self.sprite("b.png")
        another = self.root / "other"
        for directory in (self.out, another):
            self.assertEqual(self.execute("pack", self.inputs, "-o", directory, "--preview")[0], 0)
        for filename in ("atlas.png", "atlas.json", "preview.html"):
            self.assertEqual((self.out / filename).read_bytes(), (another / filename).read_bytes())


class PreviewTests(unittest.TestCase):
    def test_untrusted_filename_stays_text(self):
        bad_name = 'x" <img src=bad> </script> @@WIDTH@@.png'
        page = preview_html({"meta": {"size": {"w": 16, "h": 16}, "padding": 0},
                             "frames": {bad_name: Rect(0, 0, 8, 8).as_dict()}}, b"PNG")
        self.assertIn('x&quot; &lt;img src=bad&gt; &lt;/script&gt; @@WIDTH@@.png', page)
        self.assertNotIn('<img src=bad>', page)
        self.assertIn("data:image/png;base64,UE5H", page)
