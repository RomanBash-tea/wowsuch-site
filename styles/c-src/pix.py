"""Pixel-art helpers for style C: palette, sprite painting, auto-outline, preview."""
from PIL import Image

PAL = {
    'K': '#1a1c2c',  # outline
    'N': '#333c57',  # navy dark
    '1': '#29366f',  # sky deep
    '2': '#3b5dc9',  # sky
    '3': '#41a6f6',  # sky light
    '4': '#73eff7',  # sky horizon
    'W': '#f4f4f4',  # white
    'g': '#94b0c2',  # grey-blue
    'G': '#566c86',  # slate
    't': '#257179',  # teal dark
    'v': '#38b764',  # green
    'l': '#a7f070',  # lime
    'R': '#b13e53',  # roof red
    'M': '#5d275d',  # plum shade
    'p': '#ef7d57',  # coral
    'Y': '#ffcd75',  # yellow
    'O': '#e8893a',  # shiba orange
    'H': '#f4a95a',  # shiba light
    'D': '#b8572a',  # shiba dark
    'C': '#fff1d6',  # cream
    'c': '#f2c98a',  # cream shade
    'b': '#7a4430',  # dirt / wood dark
    'B': '#4a2a1f',  # dirt darkest
    'w': '#c47a45',  # wood
}


class Grid:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = {}

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            if c is None:
                self.px.pop((x, y), None)
            else:
                self.px[(x, y)] = c

    def get(self, x, y):
        return self.px.get((x, y))

    def hline(self, x0, x1, y, c):
        for x in range(x0, x1 + 1):
            self.set(x, y, c)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            self.hline(x0, x1, y, c)

    def rows(self, spans, c):
        """spans: {y: (x0, x1)}"""
        for y, (a, b) in spans.items():
            self.hline(a, b, y, c)

    def ascii(self, rows, ox=0, oy=0):
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch not in '. ':
                    self.set(ox + i, oy + j, ch)

    def outline(self, c='K'):
        add = []
        for (x, y), col in list(self.px.items()):
            if col == c:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (x + dx, y + dy)
                if 0 <= q[0] < self.w and 0 <= q[1] < self.h and q not in self.px:
                    add.append(q)
        for q in add:
            self.px[q] = c

    def stamp(self, other, ox, oy):
        for (x, y), c in other.px.items():
            self.set(ox + x, oy + y, c)

    def preview(self, path, s=12, bg='#888888'):
        im = Image.new('RGB', (self.w * s, self.h * s), bg)
        for (x, y), c in self.px.items():
            for yy in range(y * s, y * s + s):
                for xx in range(x * s, x * s + s):
                    im.putpixel((xx, yy), tuple(int(PAL[c][i:i + 2], 16) for i in (1, 3, 5)))
        im.save(path)

    def to_paths(self, scale=1):
        """Greedy rectangle merge per colour -> {colour: path d}."""
        by = {}
        for (x, y), c in self.px.items():
            by.setdefault(c, set()).add((x, y))
        out = {}
        for c, pts in by.items():
            # horizontal runs per row
            runs = {}
            for y in range(self.h):
                xs = sorted(x for (x, yy) in pts if yy == y)
                i = 0
                while i < len(xs):
                    j = i
                    while j + 1 < len(xs) and xs[j + 1] == xs[j] + 1:
                        j += 1
                    runs.setdefault(y, []).append((xs[i], xs[j]))
                    i = j + 1
            # merge identical runs vertically
            used = set()
            rects = []
            for y in sorted(runs):
                for r in runs[y]:
                    if (y, r) in used:
                        continue
                    h = 1
                    while r in runs.get(y + h, []) and (y + h, r) not in used:
                        used.add((y + h, r))
                        h += 1
                    rects.append((r[0], y, r[1] - r[0] + 1, h))
            d = ''.join(f'M{x} {y}h{w}v{h}h-{w}z' for x, y, w, h in rects)
            out[c] = d
        return out
