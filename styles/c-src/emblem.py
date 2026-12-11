"""The dogs page's home-screen emblem: the Shop's cheerful HEAD_DOG on a day-sky field with a strip of meadow,
in style C's palette (pix.PAL), drawn on a pixel grid and scaled nearest-neighbour by whole numbers only.

Roman, 2026-12-11 (relayed by the CoS), verbatim: «надо сделать какую-то эмблемку для ярлыка на экране, сейчас там
страшненькое ничего» -- the installed shortcut showed a blank/default icon (dogs.html had no manifest, no icon link).

Run:  python emblem.py <site assets/img dir>
Writes dogs-icon-192.png, dogs-icon-512.png, dogs-icon-maskable-512.png, dogs-apple-touch-icon.png (180),
dogs-favicon-32.png, dogs-favicon-16.png.
- "any" icons and apple-touch: a 24x24 grid (head 16x17, 4 px of field each side) -> 192 = 8x, 512 = 21x + 4 px
  field, 180 = 7x + 6 px field. Full-bleed field, no transparency: iOS fills transparency with black.
- maskable: a 32x32 grid at 16x, so the head sits inside the central 80% safe circle (radius 204.8 of 512).
- favicons: 16x16 / 32x32 grids at 1x / 2x... the head alone is 16x17, so the favicons use HEAD_PUPPY (12x12).
"""
import sys
from pathlib import Path

from PIL import Image

from pix import PAL
from dogs_sprites import HEAD_DOG, HEAD_PUPPY

FIELD = ['2'] * 8 + ['3'] * 6 + ['4'] * 4   # sky bands top to bottom (the rest of the rows are meadow)


def rgb(k):
    h = PAL[k].lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def grid(n, head):
    """n x n art grid: sky bands scaled to n, meadow under the chin, the head centred horizontally, its chin on the
    meadow's top row."""
    hw, hh = len(head[0]), len(head)
    x0, y0 = (n - hw) // 2, (n - hh) // 2 + (1 if n - hh >= 4 else 0)
    meadow = y0 + hh - 2                                       # meadow starts two rows above the chin's last row
    rows = []
    for y in range(n):
        if y >= meadow:
            band = 'l' if y == meadow else 'v'
        else:
            band = FIELD[min(len(FIELD) - 1, y * len(FIELD) // max(1, meadow))]
        rows.append([band] * n)
    for dy, line in enumerate(head):
        for dx, k in enumerate(line):
            if k != '.':
                rows[y0 + dy][x0 + dx] = k
    return rows


def render(rows, size):
    n = len(rows)
    s = size // n
    pad = (size - n * s) // 2
    img = Image.new('RGB', (size, size), rgb(rows[0][0]))
    # fill the padding with the nearest band so the field bleeds to every edge
    px = img.load()
    for Y in range(size):
        for X in range(size):
            y = min(n - 1, max(0, (Y - pad) // s)) if s else 0
            x = min(n - 1, max(0, (X - pad) // s)) if s else 0
            px[X, Y] = rgb(rows[y][x])
    return img


def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    big = grid(24, HEAD_DOG)
    render(big, 192).save(out / 'dogs-icon-192.png', optimize=True)
    render(big, 512).save(out / 'dogs-icon-512.png', optimize=True)
    render(big, 180).save(out / 'dogs-apple-touch-icon.png', optimize=True)
    render(grid(32, HEAD_DOG), 512).save(out / 'dogs-icon-maskable-512.png', optimize=True)
    small = grid(16, HEAD_PUPPY)
    render(small, 32).save(out / 'dogs-favicon-32.png', optimize=True)
    render(small, 16).save(out / 'dogs-favicon-16.png', optimize=True)
    for f in sorted(out.glob('dogs-*.png')):
        print(f.name, Image.open(f).size, f.stat().st_size, 'B')


if __name__ == '__main__':
    main(sys.argv[1])
