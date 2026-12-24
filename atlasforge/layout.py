"""Deterministic rectangle packing, independent of file I/O and Pillow."""
from dataclasses import dataclass
from itertools import combinations


class AtlasError(ValueError):
    """Invalid input, manifest or impossible layout."""


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    w: int
    h: int

    @property
    def right(self):
        return self.x + self.w

    @property
    def bottom(self):
        return self.y + self.h

    def overlaps(self, other):
        return (self.x < other.right and self.right > other.x
                and self.y < other.bottom and self.bottom > other.y)

    def contains(self, other):
        return (self.x <= other.x and self.y <= other.y
                and self.right >= other.right and self.bottom >= other.bottom)

    def as_dict(self):
        return dict(x=self.x, y=self.y, w=self.w, h=self.h)


SIDES = 8192
PIXELS = 32_000_000
SPRITES = 512
ORDERS = ("area", "height", "width", "name")


def validate_canvas(width, height):
    if (type(width) is not int or type(height) is not int or
            not (1 <= width <= SIDES and 1 <= height <= SIDES)
            or width * height > PIXELS):
        raise AtlasError(f"canvas must be 1..{SIDES} px per side and ≤{PIXELS:,} pixels")


def validate_padding(padding):
    if type(padding) is not int or not 0 <= padding <= 32:
        raise AtlasError("padding must be an integer from 0 to 32")


def _make_free(rect, used):
    if not rect.overlaps(used):
        return (rect,)
    splits = []
    if rect.x < used.x < rect.right:
        splits.append(Rect(rect.x, rect.y, used.x - rect.x, rect.h))
    if rect.x < used.right < rect.right:
        splits.append(Rect(used.right, rect.y, rect.right - used.right, rect.h))
    if rect.y < used.y < rect.bottom:
        splits.append(Rect(rect.x, rect.y, rect.w, used.y - rect.y))
    if rect.y < used.bottom < rect.bottom:
        splits.append(Rect(rect.x, used.bottom, rect.w, rect.bottom - used.bottom))
    return splits


def _rebuild_free(free, used):
    pieces = sorted(
        {piece for rect in free for piece in _make_free(rect, used)},
        key=lambda rect: (-rect.w * rect.h, rect.y, rect.x, rect.w, rect.h),
    )
    kept = []
    for rect in pieces:
        if not any(other.contains(rect) for other in kept):
            kept.append(rect)
    return kept


def check_layout(frames, width, height, padding):
    """Check that padded slots fit and are pairwise disjoint; borders may touch."""
    validate_canvas(width, height)
    validate_padding(padding)
    bounds = Rect(0, 0, width, height)
    if not 1 <= len(frames) <= SPRITES:
        raise AtlasError(f"expected 1..{SPRITES} frames")
    slots = {}
    for name, rect in frames.items():
        if (not isinstance(name, str) or not name
                or not isinstance(rect, Rect)
                or any(type(n) is not int for n in (rect.x, rect.y, rect.w, rect.h))
                or min(rect.w, rect.h) < 1):
            raise AtlasError(f"invalid frame for {name!r}")
        slot = Rect(rect.x - padding, rect.y - padding,
                    rect.w + 2 * padding, rect.h + 2 * padding)
        if not bounds.contains(slot):
            raise AtlasError(f"overflow: padded frame {name!r} is outside {width}×{height}")
        slots[name] = slot
    for (a, first), (b, second) in combinations(slots.items(), 2):
        if first.overlaps(second):
            raise AtlasError(f"collision: padded frames {a!r} and {b!r} overlap")


def pack(sizes, max_w, max_h, padding=2, order="area", power_of_two=False):
    """Return {name: content rect}, output width and output height."""
    validate_canvas(max_w, max_h)
    validate_padding(padding)
    if order not in ORDERS:
        raise AtlasError(f"unknown sort order: {order!r}")
    if not 1 <= len(sizes) <= SPRITES:
        raise AtlasError(f"expected 1..{SPRITES} PNG sprites")

    limit_w = 1 << (max_w.bit_length() - 1) if power_of_two else max_w
    limit_h = 1 << (max_h.bit_length() - 1) if power_of_two else max_h
    free = [Rect(0, 0, limit_w, limit_h)]
    frames = {}
    sorter = {
        "area": lambda n, w, h: (-w * h, -max(w, h), -min(w, h), n),
        "height": lambda n, w, h: (-h, -w, n),
        "width": lambda n, w, h: (-w, -h, n),
        "name": lambda n, w, h: (n,),
    }[order]
    for name, (w, h) in sorted(sizes.items(), key=lambda pair: sorter(pair[0], *pair[1])):
        if min(w, h) < 1:
            raise AtlasError(f"empty sprite: {name!r}")
        slot_w, slot_h = w + padding * 2, h + padding * 2
        fits = (r for r in free if r.w >= slot_w and r.h >= slot_h)
        def score(rect):
            dw, dh = rect.w - slot_w, rect.h - slot_h
            return min(dw, dh), max(dw, dh), rect.y, rect.x, rect.w, rect.h
        target = min(fits, default=None, key=score)
        if target is None:
            raise AtlasError(f"{name!r} ({w}×{h}, padding {padding}) does not fit "
                             f"in {limit_w}×{limit_h}; raise a limit or try another --sort")
        slot = Rect(target.x, target.y, slot_w, slot_h)
        frames[name] = Rect(slot.x + padding, slot.y + padding, w, h)
        free = _rebuild_free(free, slot)

    width = max(r.right for r in frames.values()) + padding
    height = max(r.bottom for r in frames.values()) + padding
    if power_of_two:
        width, height = (1 << (n - 1).bit_length() for n in (width, height))
    check_layout(frames, width, height, padding)
    return frames, width, height
