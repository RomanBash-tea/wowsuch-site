"""Style C sprites for the dogs mock (site-dogs/dogs.html, branch dogs-mock).

Every sprite here is a pixel map on style C's grid: one art pixel = U = 4 css px, colours from pix.PAL only.
The world, the doghouse and the shiba come from the same code style-c.html is built from (pix.py, dog.py);
build.py is NOT imported (it writes style-c.html on import), its helpers are copied below.

Day and night: world pixels carry a ROLE, not a colour. A role maps to (day PAL key, night PAL key); the page
paints it with CSS `fill:light-dark(day, night)`, so a colour scheme is a variable swap plus the night-only
pixels (moon, extra stars, lit door) that are transparent by day.

Run:
  python dogs_sprites.py                      writes dogs_sprites.out.js (the generated block) + preview PNGs
  python dogs_sprites.py --splice DOGS_HTML   also replaces the block between the two markers in that file
"""
import json
import random
import sys
from pathlib import Path

from pix import Grid, PAL
from dog import HEAD, TAIL

HERE = Path(__file__).resolve().parent
U = 4
W, SH = 112, 96            # world: 448 x 384 css px; the page crops it to the phone width, centred
GROUND = 54                # first meadow row
BASE = 78                  # doghouse base row
FEET = 88                  # the dog's feet row
HX = 8                     # the doghouse sits HX units right of where build.py draws it (PX 76 -> 84 ... )

# ---------- roles: (day, night) PAL keys; None = transparent ----------
THEME = {
    'sk1': ('1', 'K'), 'sk2': ('2', 'K'), 'sk3': ('3', '1'), 'sk4': ('4', '1'),
    'st': ('W', 'W'), 'stg': ('g', 'g'), 'stN': (None, 'W'), 'stNg': (None, 'G'),
    'moon': (None, 'C'), 'moonS': (None, 'c'),
    'cl': ('W', 'G'), 'cls': ('g', 'N'), 'bird': ('N', None),
    'hf': ('g', 'N'), 'hn': ('t', 'K'),
    'mv': ('v', 't'), 'ml': ('l', 'v'), 'mt': ('t', 'N'),
    'fly': ('Y', 'Y'),
    # doghouse
    'hR': ('R', 'M'), 'hp': ('p', 'R'), 'hM': ('M', 'K'), 'hw': ('w', 'b'), 'hb': ('b', 'B'),
    'hwin': ('N', 'Y'), 'hwinF': ('b', 'B'),
    'hd': ('K', 'Y'), 'hds': ('N', 'p'),            # door: dark by day, warm-lit at night
    'hdk': ('K', 'K'), 'hdks': ('N', 'N'),          # a door that stays dark (napping)
    'hg': ('N', 'K'), 'hgl': ('g', 'G'),            # vent grille (the machine)
    'xR': ('G', 'N'), 'xp': ('g', 'G'), 'xM': ('N', 'K'), 'xw': ('g', 'G'), 'xb': ('G', 'N'),   # not-open house, greyed
}
FIXED = set(PAL)            # plain PAL keys are the same colour day and night


def css_for_roles():
    out = []
    for k in sorted(PAL):
        out.append(f'.q{k}{{fill:{PAL[k]}}}')
    for r, (d, n) in THEME.items():
        dc = PAL[d] if d else 'transparent'
        nc = PAL[n] if n else 'transparent'
        out.append(f'.q{r}{{fill:light-dark({dc},{nc})}}')
    return ''.join(out)


def paths(g, skip=()):
    """Grid -> '<path class=q.. d=..>' string, one path per role (greedy rect merge from pix.Grid)."""
    out = []
    for c, d in sorted(g.to_paths().items()):
        if c in skip or not d:
            continue
        assert c in FIXED or c in THEME, c
        out.append(f'<path class="q{c}" d="{d}"/>')
    return ''.join(out)


def band(g, y0, a, b):
    """3-row ordered dither from role a (above) into role b (below); build.py's band()."""
    for x in range(g.w):
        g.set(x, y0, b if x % 4 == 0 else a)
        g.set(x, y0 + 1, b if (x + y0) % 2 else a)
        g.set(x, y0 + 2, a if x % 4 == 2 else b)


# ======================================================================================================
# WORLD (sky, hills, meadow) -- no doghouse, no dog
# ======================================================================================================
def make_world():
    rnd = random.Random(11)
    g = Grid(W, SH)
    ov = Grid(W, SH)          # overlay: pixels that exist in one scheme only; the sky stays painted under them
    g.rect(0, 0, W - 1, 7, 'sk1'); band(g, 8, 'sk1', 'sk2')
    g.rect(0, 11, W - 1, 19, 'sk2'); band(g, 20, 'sk2', 'sk3')
    g.rect(0, 23, W - 1, 30, 'sk3'); band(g, 31, 'sk3', 'sk4')
    g.rect(0, 34, W - 1, GROUND, 'sk4')
    for (x, y) in [(9, 4), (37, 2), (50, 8), (89, 1), (20, 9), (77, 10), (105, 5)]:
        g.set(x, y, 'st')
    for (x, y) in [(29, 6), (59, 5), (103, 13)]:
        g.set(x, y, 'st'); g.set(x - 1, y, 'stg'); g.set(x + 1, y, 'stg'); g.set(x, y - 1, 'stg'); g.set(x, y + 1, 'stg')
    # night only: more stars, lower down, and a moon
    for (x, y) in [(14, 14), (33, 17), (45, 13), (66, 18), (71, 3), (24, 22), (56, 24), (40, 27), (12, 29), (97, 22), (109, 17), (3, 19)]:
        ov.set(x, y, 'stN')
    for (x, y) in [(18, 25), (62, 12)]:
        ov.set(x, y, 'stN'); ov.set(x - 1, y, 'stNg'); ov.set(x + 1, y, 'stNg'); ov.set(x, y - 1, 'stNg'); ov.set(x, y + 1, 'stNg')
    moon = ["..CCC.", ".CCc..", "CCc...", "CCc...", "CCc...", ".CCc..", "..CCC."]
    for j, r in enumerate(moon):
        for i, ch in enumerate(r):
            if ch != '.':
                ov.set(50 + i, 12 + j, 'moon' if ch == 'C' else 'moonS')

    def cloud(x, y, w):
        g.hline(x + 3, x + 7, y - 2, 'cl'); g.hline(x + 2, x + 8, y - 1, 'cl')
        g.hline(x + w - 7, x + w - 4, y - 1, 'cl')
        g.hline(x + 1, x + w - 2, y, 'cl')
        g.hline(x, x + w - 1, y + 1, 'cl')
        g.hline(x, x + w - 1, y + 2, 'cls')
        g.hline(x + 2, x + w - 3, y + 3, 'cls')
    cloud(42, 30, 15); cloud(2, 40, 13); cloud(97, 36, 13)
    for (bx, by) in [(26, 30), (33, 34), (68, 16)]:
        ov.set(bx, by, 'bird'); ov.set(bx + 1, by + 1, 'bird'); ov.set(bx + 2, by, 'bird'); ov.set(bx - 1, by - 1, 'bird'); ov.set(bx + 3, by - 1, 'bird')

    def hill(cx, top, half, c, base=GROUND + 2):
        for x in range(cx - half, cx + half + 1):
            d = abs(x - cx) / half
            h = int(round(top + (base - top) * d * d))
            for y in range(h, base + 1):
                g.set(x, y, c)
    hill(24, 41, 28, 'hf'); hill(68, 39, 26, 'hf'); hill(108, 43, 18, 'hf')
    hill(40, 47, 30, 'hn'); hill(92, 48, 30, 'hn'); hill(2, 49, 16, 'hn')
    for x in range(W):
        if g.get(x, GROUND + 2) == 'hn' and x % 5 == 0:
            g.set(x, GROUND + 1, 'hn')
    # meadow
    g.rect(0, GROUND + 3, W - 1, SH - 1, 'mv')
    for x in range(0, W, 2):
        g.set(x, GROUND + 2, 'mv')
    for _ in range(70):
        x, y = rnd.randrange(W), rnd.randrange(GROUND + 5, SH - 8)
        c = 'ml' if rnd.random() < .55 else 'mt'
        g.set(x, y, c); g.set(x - 1, y + 1, c); g.set(x + 1, y + 1, c)
    g.rect(0, SH - 5, W - 1, SH - 1, 'mt')                 # front shadow band
    for x in range(0, W, 2):
        g.set(x, SH - 6, 'mt')
    for x in range(1, W, 4):
        g.set(x, SH - 5, 'mv'); g.set(x, SH - 4, 'mv')
    for (x, y, c) in [(37, 91, 'Y'), (53, 93, 'W'), (66, 90, 'p'), (94, 92, 'Y'), (77, 94, 'W'), (30, 89, 'W'), (104, 86, 'p'), (10, 92, 'Y'), (108, 93, 'W')]:
        g.set(x, y, c); g.set(x - 1, y, 'Y' if c == 'W' else 'W'); g.set(x, y + 1, 'ml')
    return g, ov


# ======================================================================================================
# DOGHOUSE (build.py's house, shifted HX right), one grid per status
# ======================================================================================================
PX, PY = 76 + HX, BASE - 63
EAVE = PY + 22
L, R = 55 + HX, 97 + HX
DX0, DX1, DY0 = 70 + HX, 82 + HX, BASE - 21
LED = (59 + HX, BASE - 21)            # build.py's LED (59, 61) -> HX right, DY0 row
TAG = (58 + HX, BASE - 30)            # the little "L9" tag above the grille, in units


def make_house(st):
    grey = st == 'closed'
    rR, rp, rM, rw, rb = ('xR', 'xp', 'xM', 'xw', 'xb') if grey else ('hR', 'hp', 'hM', 'hw', 'hb')
    house = Grid(W, SH)
    for r in range(PY, EAVE + 1):
        hw = r - PY + 2
        house.hline(PX - hw, PX + hw, r, rR)
    gable = set()
    for r in range(PY + 6, EAVE + 1):
        hw = r - PY - 5
        for x in range(max(L, PX - hw), min(R, PX + hw) + 1):
            house.set(x, r, rw); gable.add((x, r))
    house.rect(L, EAVE + 1, R, BASE, rw)
    for r in range(PY, EAVE + 1):
        hw = r - PY + 2
        house.set(PX - hw, r, rp); house.set(PX - hw + 1, r, rp)
        house.set(PX + hw, r, rM); house.set(PX + hw - 1, r, rM)
        if (r - PY) % 3 == 1:
            for x in range(PX - hw + 2, PX + hw - 1):
                if (x, r) not in gable and (x + r) % 4 != 0:
                    house.set(x, r, rM)
    for r in range(PY + 6, EAVE + 1):
        hw = r - PY - 5
        for x in (PX - hw - 1, PX + hw + 1):
            if L <= x <= R:
                house.set(x, r, rM)
    house.hline(PX - (EAVE - PY + 2), PX + (EAVE - PY + 2), EAVE, rM)
    # round window in the gable: warm-lit at night unless the house is asleep or not open
    win = 'hwin' if st in ('dig', 'vet') else ('xb' if grey else 'hdks')
    for (x, y) in [(75, 31), (76, 31), (77, 31), (74, 32), (78, 32), (74, 33), (78, 33), (75, 34), (76, 34), (77, 34)]:
        house.set(x + HX, y - 82 + BASE, rb)
    house.hline(75 + HX, 77 + HX, 32 - 82 + BASE, win); house.hline(75 + HX, 77 + HX, 33 - 82 + BASE, win)
    # planks
    for y in range(EAVE + 5, BASE, 5):
        house.hline(L + 1, R - 1, y, rb)
        for x in range(L + 3 + (y % 10), R - 1, 10):
            house.set(x, y - 2, rb)
    house.hline(L, R, EAVE + 1, rb)
    house.rect(R - 1, EAVE + 2, R, BASE, rb)
    # door arch
    d, ds = {'dig': ('hd', 'hds'), 'vet': ('hd', 'hds'), 'nap': ('hdk', 'hdks'), 'closed': ('K', 'N')}[st]
    for y in range(DY0, BASE + 1):
        inset = {DY0: 3, DY0 + 1: 1}.get(y, 0)
        house.hline(DX0 + inset, DX1 - inset, y, d)
    for y in range(DY0 + 2, BASE + 1):
        house.set(DX0 + 1, y, ds)
    house.hline(DX0 + 2, DX0 + 3, DY0 + 1, ds)
    house.hline(DX0 - 1, DX1 + 1, BASE, rb)
    # vent grille (the machine) left of the door
    gy = BASE - 18
    house.rect(58 + HX, gy, 66 + HX, gy + 10, 'hg' if not grey else 'xb')
    for y in range(gy + 1, gy + 10, 2):
        house.hline(59 + HX, 65 + HX, y, 'hgl' if not grey else 'xw')
    house.rect(58 + HX, DY0 - 1, 60 + HX, DY0 + 1, 'hg' if not grey else 'xb')      # LED housing
    if st == 'closed':
        # boarded door: two crossed planks + a horizontal one, wood colour, so it reads "not open yet"
        for i in range(0, DX1 - DX0 - 1):
            house.set(DX0 + 1 + i, DY0 + 3 + i, 'w'); house.set(DX0 + 2 + i, DY0 + 3 + i, 'w')
            house.set(DX1 - 1 - i, DY0 + 3 + i, 'w'); house.set(DX1 - 2 - i, DY0 + 3 + i, 'w')
        house.rect(DX0 - 1, DY0 + 9, DX1 + 1, DY0 + 11, 'w')
        house.hline(DX0 - 1, DX1 + 1, DY0 + 11, 'b')
    if st == 'vet':
        # a white sign with a red cross on the wall right of the door
        sx, sy = DX1 + 3, DY0 + 1
        house.rect(sx, sy, sx + 8, sy + 8, 'W')
        house.hline(sx, sx + 8, sy + 8, 'g')
        house.rect(sx + 3, sy + 1, sx + 5, sy + 7, 'R')
        house.rect(sx + 1, sy + 3, sx + 7, sy + 5, 'R')
    house.outline()
    for (x, y) in [(98, 78), (99, 79), (99, 80), (99, 81), (99, 82)]:          # power cable
        house.set(x + HX, y - 82 + BASE, 'N' if not grey else 'G')
    if st == 'nap':
        # three Zs drifting up from the roof, white with an outline
        zs = Grid(W, SH)
        for (zx, zy, s) in [(PX + 9, PY + 4, 3), (PX + 14, PY - 1, 4), (PX + 20, PY - 7, 5)]:
            zs.hline(zx, zx + s - 1, zy, 'W'); zs.hline(zx, zx + s - 1, zy + s - 1, 'W')
            for i in range(1, s - 1):
                zs.set(zx + s - 1 - i, zy + i, 'W')
        zs.outline()
        house.stamp(zs, 0, 0)
    return house


def ground_shadow(st):
    g = Grid(W, SH)
    g.rows({BASE + 1: (L - 1, R + 1), BASE + 2: (L + 1, R - 1)}, 'mt')
    return g


# ======================================================================================================
# THE SHIBA: dog.py's head and tail, body re-composed per pose
# ======================================================================================================
def face(g, mood):
    """Edit the eyes / mouth of a HEAD already stamped at (0,0)."""
    def both(x, y, c):
        g.set(x, y, c); g.set(23 - x, y, c)
    if mood in ('happy', 'nap'):
        for y in (11, 12, 13):
            for x in range(3, 7):
                both(x, y, 'O')
        both(6, 12, 'O')
    if mood == 'happy':
        both(4, 11, 'K'); both(5, 11, 'K'); both(3, 12, 'K'); both(6, 12, 'K')
        # mouth wide open, bigger tongue
        for x in range(9, 15):
            g.set(x, 19, 'K')
        g.hline(10, 13, 20, 'R'); g.set(9, 20, 'K'); g.set(14, 20, 'K')
        g.hline(11, 12, 21, 'R'); g.set(10, 21, 'K'); g.set(13, 21, 'K')
        g.hline(11, 12, 22, 'K')
    elif mood == 'nap':
        both(3, 12, 'K'); both(4, 13, 'K'); both(5, 13, 'K'); both(6, 12, 'K')
        g.hline(10, 13, 19, 'C')
        g.hline(10, 13, 20, 'C')
    elif mood == 'vet':
        # worried brows: one dark pixel over the inner corner of each eye
        both(6, 10, 'K')
    if mood not in ('happy', 'nap'):
        g.set(6, 12, 'W'); g.set(19, 12, 'W')


def make_shiba(pose='dig', mood='idle'):
    """pose: dig (front leg thrown forward mid-scoop) | stand | lie.  mood: idle | happy | nap | vet."""
    g = Grid(46, 39)
    lie = pose == 'lie'
    g.rows({12: (30, 38), 13: (26, 40), 14: (23, 40)}, 'O')
    g.rect(22, 15, 40, 24 if not lie else 26, 'O')
    g.rows({25: (23, 40), 26: (24, 39)}, 'O')
    g.rows({13: (26, 31), 14: (23, 29), 15: (23, 26)}, 'H')
    g.rows({22: (39, 40), 23: (38, 40), 24: (36, 40), 25: (34, 40), 26: (32, 39)}, 'D')
    if not lie:
        g.rows({24: (25, 31), 25: (24, 31), 26: (25, 30)}, 'C')
        g.rect(25, 26, 29, 35, 'D'); g.rect(24, 36, 29, 36, 'c')
        g.rect(15, 26, 19, 35, 'D'); g.rect(14, 36, 19, 36, 'c')
        g.rows({21: (32, 37), 22: (31, 39), 23: (31, 39), 24: (31, 39), 25: (31, 39), 26: (32, 39), 27: (32, 38), 28: (33, 38)}, 'O')
        g.rows({21: (32, 35), 22: (31, 34), 23: (31, 33)}, 'H')
        g.rect(33, 29, 37, 34, 'O'); g.rect(37, 29, 37, 34, 'D')
        g.rect(32, 35, 38, 36, 'C'); g.hline(32, 38, 36, 'c')
        g.rect(5, 20, 21, 27, 'C')
        g.rows({28: (7, 20), 29: (9, 18)}, 'C')
    else:
        # lying: haunch on the side, belly on the ground, two front paws out in front
        g.rows({21: (32, 37), 22: (31, 39), 23: (31, 39), 24: (31, 39), 25: (31, 39), 26: (30, 39), 27: (24, 38)}, 'O')
        g.rows({21: (32, 35), 22: (31, 34), 23: (31, 33)}, 'H')
        g.rows({26: (36, 39), 27: (34, 38)}, 'D')
        g.rect(5, 20, 22, 27, 'C')
        g.rect(2, 26, 9, 27, 'C'); g.hline(2, 9, 27, 'c')
        g.rect(13, 26, 20, 27, 'C'); g.hline(13, 20, 27, 'c')
    if pose == 'dig':
        g.rect(7, 28, 12, 30, 'C')
        g.rect(4, 31, 10, 32, 'C')
        g.rect(1, 33, 8, 34, 'C')
        g.hline(1, 8, 34, 'c')
        g.rect(7, 28, 7, 30, 'c')
    elif pose == 'stand':
        g.rect(7, 28, 12, 35, 'C'); g.rect(7, 28, 7, 35, 'c')
        g.rect(6, 36, 12, 36, 'c')
    g.ascii(HEAD, 0, 0)
    face(g, mood)
    for y in range(6, 16):
        if g.get(22, y) == 'O':
            g.set(22, y, 'D')
    for y in range(13, 21):
        if g.get(22, y) == 'C':
            g.set(22, y, 'c')
    g.set(3, 15, 'p'); g.set(20, 15, 'p')
    g.hline(5, 18, 22, 'R'); g.hline(6, 17, 23, 'M')
    g.rect(11, 23, 12, 24, 'Y')
    g.ascii(TAIL, 28, 6)
    if mood == 'vet':
        # a white bandage wrapped round the forehead, red cross on the front
        g.hline(2, 21, 6, 'W'); g.hline(1, 22, 7, 'W'); g.hline(1, 22, 8, 'g')
        g.set(11, 6, 'R'); g.set(12, 6, 'R'); g.hline(10, 13, 7, 'R'); g.set(11, 8, 'R'); g.set(12, 8, 'R')
        # and a plaster on the near hind leg
        if not lie:
            g.rect(33, 31, 36, 32, 'W'); g.hline(33, 36, 32, 'g')
    g.outline()
    if pose == 'dig':
        g.set(2, 34, 'K'); g.set(5, 34, 'K')
    if pose == 'stand':
        g.set(9, 36, 'K')
    if not lie:
        g.set(35, 36, 'K')
        for y in range(29, 35):
            g.set(32, y, 'K')
    else:
        g.set(5, 27, 'K'); g.set(16, 27, 'K')
    return g


DOGX = 8


def place_dog(pose, mood):
    d = make_shiba(pose, mood)
    h = max(y for (_, y) in d.px) + 1
    g = Grid(W, SH)
    g.stamp(d, DOGX, FEET - h + 1)
    return g, FEET - h + 1


def dog_shadow():
    g = Grid(W, SH)
    g.rows({FEET: (DOGX + 10, DOGX + 41), FEET + 1: (DOGX + 13, DOGX + 38)}, 'mt')
    return g


def make_dig_site():
    """Dug hole under the scooping paw + dirt pile with a bone between the dog and the doghouse."""
    g = Grid(W, SH)
    for y, (a, b) in {FEET - 2: (DOGX - 2, DOGX + 16), FEET - 1: (DOGX - 2, DOGX + 18), FEET: (DOGX - 2, DOGX + 18),
                      FEET + 1: (DOGX - 1, DOGX + 17), FEET + 2: (DOGX + 1, DOGX + 14)}.items():
        g.hline(a, b, y, 'b')
    for y, (a, b) in {FEET - 1: (DOGX, DOGX + 12), FEET: (DOGX - 1, DOGX + 14), FEET + 1: (DOGX + 2, DOGX + 11)}.items():
        g.hline(a, b, y, 'B')
    ox, oy = 56 - 47, FEET - 1 - 95          # build.py's pile spans x 47..65, base row 95
    pile = Grid(W, SH)
    for y, (a, b) in {88: (55, 57), 89: (53, 59), 90: (51, 61), 91: (50, 62), 92: (49, 63),
                      93: (48, 64), 94: (48, 65), 95: (47, 65)}.items():
        pile.hline(a + ox, b + ox, y + oy, 'b')
    for (x, y) in [(54, 90), (58, 92), (51, 93), (61, 94), (56, 94), (53, 95), (63, 93)]:
        pile.set(x + ox, y + oy, 'B')
    for (x, y) in [(55, 89), (52, 92), (57, 91), (60, 93)]:
        pile.set(x + ox, y + oy, 'w')
    bone = Grid(W, SH)
    for j, r in enumerate(["CC......CC", "CCCCCCCCCC", "cCCCCCCCCc", "cc......cc"]):
        for i, ch in enumerate(r):
            if ch != '.':
                bone.set(51 + i + ox, 85 + j + oy, ch)
    bone.outline()
    g.stamp(bone, 0, 0)
    pile.outline()
    g.stamp(pile, 0, 0)
    for (x, y) in [(19, 93), (20, 94), (21, 95), (16, 94)]:
        g.set(x + DOGX - 2, y + FEET - 96, 'b')
    return g


SPECKS = [(22, 91), (23, 89), (25, 88), (26, 90), (24, 92), (27, 91)]     # build.py's flying dirt, same offsets


# ======================================================================================================
# SMALL SPRITES (inline SVG, fixed PAL colours, same 4 px pixel)
# ======================================================================================================
def bitmap(rows, fill):
    d = ''
    for j, r in enumerate(rows):
        i = 0
        while i < len(r):
            if r[i] == fill:
                k = i
                while k + 1 < len(r) and r[k + 1] == fill:
                    k += 1
                d += f'M{i} {j}h{k - i + 1}v1h-{k - i + 1}z'
                i = k + 1
            else:
                i += 1
    return d


def sprite(rows, cls='', title=None):
    w, h = len(rows[0]), len(rows)
    assert all(len(r) == w for r in rows), rows
    body = ''.join(f'<path fill="{PAL[c]}" d="{bitmap(rows, c)}"/>' for c in sorted(set(''.join(rows)) - {'.'}))
    c = f' class="{cls}"' if cls else ''
    return (f'<svg{c} viewBox="0 0 {w} {h}" width="{w * U}" height="{h * U}" shape-rendering="crispEdges" '
            f'aria-hidden="true">{body}</svg>')


def glyph(rows, cls='px-g'):
    """One-colour icon painted with currentColor (tab icons, paw, magnifier)."""
    w, h = len(rows[0]), len(rows)
    return (f'<svg class="{cls}" viewBox="0 0 {w} {h}" width="{w * U}" height="{h * U}" shape-rendering="crispEdges" '
            f'aria-hidden="true"><path fill="currentColor" d="{bitmap(rows, "X")}"/></svg>')


def mirror(left, center):
    """Symmetric rows from a left half and a centre column."""
    return [l + c + l[::-1] for l, c in zip(left, center)]


def grid_rows(g):
    xs = [x for x, _ in g.px]; ys = [y for _, y in g.px]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    return [''.join(g.get(x, y) or '.' for x in range(x0, x1 + 1)) for y in range(y0, y1 + 1)]


def outlined(rows):
    g = Grid(len(rows[0]) + 2, len(rows) + 2)
    g.ascii(rows, 1, 1)
    g.outline()
    return grid_rows(g)


# treats bone and the flame, from build.py (same maps)
BONE = ["KK.......KK", "KCKKKKKKKCK", ".KCCCCCCCK.", "KccKKKKKccK", "KK.......KK"]
FLAME_S = ["..K....", "..KK...", ".KpK.K.", ".KppKpK", "KppYppK", "KpYYYpK", ".KYYYK.", "..KKK.."]
SHOVEL = ["....KK", "...KbK", "..KbK.", "KKbK..", "KggK..", "KgK...", ".K...."]
BUBBLE_TAIL = ["KWWWWK", ".KWWK.", ".KWK..", "KK...."]
PAWCUR = ["K...", "KK..", "KKK.", "KKKK", "KKK.", "KK..", "K..."]
NEXT = ["KKKKK", ".KYK.", "..K.."]

# the big streak flame: two frames, swapped with steps() in CSS
FLAME_A = outlined([
    "....p.....",
    "....pp....",
    "...ppp..p.",
    "...pppp.pp",
    "..pppppppp",
    ".pppYppppp",
    ".ppYYYpppp",
    "pppYYYYppp",
    "ppYYCYYYpp",
    "ppYYCCYYpp",
    "ppYCCCCYpp",
    ".pYYCCYYp.",
    "..pYYYYp..",
])
FLAME_B = outlined([
    ".....p....",
    "....pp....",
    ".p..ppp...",
    "pp.pppp...",
    "pppppppp..",
    "pppppYppp.",
    "ppppYYYpp.",
    "pppYYYYppp",
    "ppYYYCYYpp",
    "ppYYCCYYpp",
    "ppYCCCCYpp",
    ".pYYCCYYp.",
    "..pYYYYp..",
])
FLAME_OFF = [r.replace('p', 'G').replace('Y', 'g').replace('C', 'W') for r in FLAME_A]

# the streak-freeze shield: icy with a snowflake when ready, slate when used
SHIELD_ON = outlined([
    "43333333332",
    "43333W33332",
    "433W3W3W332",
    "4333WWW3332",
    "43WWWWWWW32",
    "4333WWW3332",
    ".43W3W3W32.",
    ".4333W3332.",
    "..4333332..",
    "...43332...",
    "....432....",
    ".....2.....",
])
SHIELD_OFF = [r.replace('3', 'g').replace('4', 'g').replace('2', 'G').replace('W', 'G') for r in SHIELD_ON]

# coins for the night dig and the piggy bank
COIN_DOGE = outlined([".YYY.", "YYCYO", "YCYYO", "YYYOO", ".OOO."])
COIN_LTC = outlined([".WWW.", "WWWWg", "WWWWg", "WWWgg", ".ggg."])

# the moonrocket, pointing right (never rotated: a rotated pixel is not a pixel)
ROCKET = [
    "..KK.........",
    ".KRRK........",
    "KKKKKKKKKKK..",
    "YpKCCCCC33CK.",
    "pYKCCCC3W3CCK",
    "YpKCCCCC33CK.",
    "KKKKKKKKKKK..",
    ".KRRK........",
    "..KK.........",
]
MOON = outlined(["..CCC.", ".CCc..", "CCc...", "CCc...", "CCc...", ".CCc..", "..CCC."])

# glyphs (currentColor): build.py's tab icons; the Dog tab icon is also the paw
G_DOG = ["..X.X..", "..X.X..", "X.....X", "X.XXX.X", ".XXXXX.", ".XXXXX.", "..XXX.."]
G_VIL = ["...X...", "..XXX..", ".XXXXX.", "XXXXXXX", ".XX.XX.", ".XX.XX.", ".XX.XX."]
G_SHOP = ["..XXX..", ".X...X.", "XXXXXXX", "XXXXXXX", "XXX.XXX", "XXXXXXX", ".XXXXX."]
G_PRO = ["..XXX..", "..XXX..", "..XXX..", ".......", ".XXXXX.", "XXXXXXX", "XXXXXXX"]
G_LOOK = [".XXX...", "X...X..", "X...X..", "X...X..", ".XXXX..", "....XX.", ".....XX"]

# mini doghouses for the village cards (12 x 11 + outline), one per status
def kennel(st):
    grey = st == 'closed'
    rf, wd, dk = ('G', 'g', 'N') if grey else ('R', 'w', 'b')
    rows = [
        "....rr....",
        "...rrrr...",
        "..rrrrrr..",
        ".rrrrrrrr.",
        "rrrrrrrrrr",
        ".wwwwwwww.",
        ".wLwDDwww.",
        ".wwDDDDww.",
        ".wwDDDDww.",
        ".dddddddd.",
    ]
    led = {'dig': 'l', 'nap': 'G', 'vet': 'R', 'closed': 'g'}[st]
    door = {'dig': 'K', 'nap': 'K', 'vet': 'K', 'closed': 'b'}[st]
    rows = [r.replace('r', rf).replace('w', wd).replace('d', dk).replace('L', led).replace('D', door) for r in rows]
    rows = outlined(rows)                 # 12 x 12
    rows = [r + '..' for r in rows]       # room for a status mark on the right
    rows = ['..............', '..............'] + rows
    g = Grid(14, 14)
    g.ascii(rows)
    if st == 'nap':
        for (x, y) in [(9, 0), (10, 0), (11, 0), (12, 0), (11, 1), (10, 2), (9, 3), (10, 3), (11, 3), (12, 3)]:   # a 4 x 4 Z
            g.set(x, y, 'W')
    if st == 'vet':
        g.rect(9, 7, 13, 11, 'W'); g.set(11, 8, 'R'); g.hline(10, 12, 9, 'R'); g.set(11, 10, 'R')
    if st == 'closed':
        # boarded door: wood planks across it
        for y in (9, 11):
            g.hline(4, 7, y, 'w')
        g.hline(4, 7, 10, 'b')
    if st in ('nap', 'vet'):
        add = []
        for (x, y), c in list(g.px.items()):
            if c in ('W', 'R'):
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if g.get(x + dx, y + dy) is None:
                        add.append((x + dx, y + dy))
        for q in add:
            g.set(q[0], q[1], 'K')
    return [''.join(g.get(x, y) or '.' for x in range(14)) for y in range(14)]


# shiba heads for the Shop: puppy, dog, big dog -- they grow on the same 4 px pixel, never scaled.
# The big dog is dog.py's own head; the two smaller ones are drawn after it.
HEAD_PUPPY = [l + l[::-1] for l in [
    ".KK...",
    "KOpK..",
    "KOppKK",
    "KOOOOO",
    "KOOCOO",
    "KOKKOO",
    "KCKWOO",
    "KCCCCC",
    "KCCCCK",
    ".KCCCK",
    "..KKRR",
    "...KKK",
]]
HEAD_DOG = [l + l[::-1] for l in [
    "..KK....",
    ".KOOK...",
    ".KOpOK..",
    "KOOppOKK",
    "KOOppOOO",
    "KOOOOOOH",
    "KOOOCCOO",
    "KOOKKKOO",
    "KOOKKWOO",
    "KCCKKKOO",
    "KCCCCOOO",
    "KCCCCCCK",
    ".KCCCCCK",
    ".KCCCCKC",
    "..KRRRRR",
    "...KMMMM",
    "....KKKK",
]]
# dog.py's head with the same eye highlights make_dog() adds
HEAD_BIG = [r[:6] + 'W' + r[7:17] + 'W' + r[18:] if i == 12 else r for i, r in enumerate(HEAD)]


# ======================================================================================================
# OUTPUT
# ======================================================================================================
BEGIN = '/* ===== PIXEL SPRITES: generated by dogs-styles styles/c-src/dogs_sprites.py; do not edit by hand ===== */'
END = '/* ===== END PIXEL SPRITES ===== */'


def build():
    world, overlay = make_world()
    houses = {}
    for st in ('dig', 'nap', 'vet', 'closed'):
        g = Grid(W, SH)
        g.stamp(ground_shadow(st), 0, 0)
        g.stamp(make_house(st), 0, 0)
        houses[st] = paths(g)
    dogs, tops = {}, {}
    for key, (pose, mood) in {'dig': ('dig', 'idle'), 'happy': ('stand', 'happy'), 'idle': ('stand', 'idle'),
                              'vet': ('stand', 'vet'), 'nap': ('lie', 'nap')}.items():
        dg, top = place_dog(pose, mood)
        sh = dog_shadow()
        if pose == 'lie':
            sh = Grid(W, SH); sh.rows({FEET + 1: (DOGX + 2, DOGX + 40), FEET + 2: (DOGX + 5, DOGX + 37)}, 'mt')
        dogs[key] = paths(sh) + '<g class="dogmove">' + paths(dg) + '</g>'
        tops[key] = top
    dig_site = paths(make_dig_site())
    specks = ''.join(f'M{x + DOGX - 2} {y + FEET - 96}h1v1h-1z' for x, y in SPECKS)
    data = {
        'U': U, 'W': W, 'H': SH,
        'world': paths(world) + paths(overlay),
        'house': houses,
        'dog': dogs,
        'dogTop': tops,
        'digSite': dig_site + f'<path class="specks qb" d="{specks}"/>',
        'led': {'x': LED[0], 'y': LED[1]},
        'plaque': {'x': (L + 2) * U, 'y': (EAVE + 3) * U, 'w': (R - L - 3) * U},
        'tag': {'x': TAG[0] * U, 'y': TAG[1] * U},
        'door': {'x': DX0 * U, 'y': DY0 * U},
        'sprite': {
            'bone': sprite(BONE), 'flameS': sprite(FLAME_S), 'shovel': sprite(SHOVEL),
            'flameA': sprite(FLAME_A, 'fa'), 'flameB': sprite(FLAME_B, 'fb'), 'flameOff': sprite(FLAME_OFF),
            'shieldOn': sprite(SHIELD_ON), 'shieldOff': sprite(SHIELD_OFF),
            'doge': sprite(COIN_DOGE), 'ltc': sprite(COIN_LTC), 'rocket': sprite(ROCKET, 'rocket'), 'moon': sprite(MOON),
            'tail': sprite(BUBBLE_TAIL, 'tail'), 'cur': sprite(PAWCUR, 'cur'), 'next': sprite(NEXT),
            'puppy': sprite(HEAD_PUPPY), 'dog': sprite(HEAD_DOG), 'bigdog': sprite(HEAD_BIG),
            'kdig': sprite(kennel('dig')), 'knap': sprite(kennel('nap')), 'kvet': sprite(kennel('vet')), 'kclosed': sprite(kennel('closed')),
        },
        'glyph': {'dog': glyph(G_DOG), 'village': glyph(G_VIL), 'shop': glyph(G_SHOP), 'profile': glyph(G_PRO),
                  'paw': glyph(G_DOG, 'px-g paw'), 'look': glyph(G_LOOK, 'px-g look')},
        'css': css_for_roles(),
    }
    js = (BEGIN + '\nconst PX=' + json.dumps(data, separators=(',', ':'), ensure_ascii=False) + ';\n' + END)
    return js, data, (world, overlay), houses


def preview(path, grids, s=4):
    from PIL import Image
    img = None
    for night in (False, True):
        im = Image.new('RGB', (W * s, SH * s), '#000000')
        for g in grids:
            for (x, y), c in g.px.items():
                key = c if c in PAL else THEME[c][1 if night else 0]
                if key is None:
                    continue
                col = tuple(int(PAL[key][i:i + 2], 16) for i in (1, 3, 5))
                for yy in range(y * s, y * s + s):
                    for xx in range(x * s, x * s + s):
                        im.putpixel((xx, yy), col)
        if img is None:
            img = Image.new('RGB', (W * s * 2 + 8, SH * s), '#ffffff')
        img.paste(im, (0 if not night else W * s + 8, 0))
    img.save(path)


def preview_rows(path, items, s=8):
    from PIL import Image
    wd = sum(len(r[0]) * s + 16 for r in items) + 16
    ht = max(len(r) for r in items) * s + 32
    for bg, suffix in (('#fff1d6', ''), ('#333c57', '-dark')):
        im = Image.new('RGB', (wd, ht), bg)
        x0 = 16
        for rows in items:
            for j, r in enumerate(rows):
                for i, ch in enumerate(r):
                    if ch == '.':
                        continue
                    col = (26, 28, 44) if ch == 'X' else tuple(int(PAL[ch][k:k + 2], 16) for k in (1, 3, 5))
                    for yy in range(16 + j * s, 16 + j * s + s):
                        for xx in range(x0 + i * s, x0 + i * s + s):
                            im.putpixel((xx, yy), col)
            x0 += len(rows[0]) * s + 16
        im.save(str(path).replace('.png', suffix + '.png'))


if __name__ == '__main__':
    js, data, world, houses = build()
    out = HERE / 'dogs_sprites.out.js'
    out.write_text(js, encoding='utf-8', newline='\n')
    print('wrote', out, len(js.encode('utf-8')), 'bytes')
    if '--preview' in sys.argv:
        pv = Path(sys.argv[sys.argv.index('--preview') + 1])
        pv.mkdir(parents=True, exist_ok=True)
        for st, mood in (('dig', ('dig', 'idle')), ('nap', ('lie', 'nap')), ('vet', ('stand', 'vet')), ('closed', ('stand', 'idle'))):
            gs = [world[0], world[1], ground_shadow(st), make_house(st)]
            dg, _ = place_dog(*mood)
            gs += [dog_shadow(), dg]
            if st == 'dig':
                gs.insert(4, make_dig_site())
            preview(pv / f'world-{st}.png', gs)
        dg, _ = place_dog('stand', 'happy'); preview(pv / 'world-happy.png', [world[0], world[1], ground_shadow('dig'), make_house('dig'), dog_shadow(), dg])
        preview_rows(pv / 'icons.png', [BONE, FLAME_S, FLAME_A, FLAME_B, FLAME_OFF, SHIELD_ON, SHIELD_OFF, COIN_DOGE, COIN_LTC,
                                        ROCKET, MOON, SHOVEL, kennel('dig'), kennel('nap'), kennel('vet'), kennel('closed'),
                                        HEAD_PUPPY, HEAD_DOG, HEAD_BIG])
    if '--splice' in sys.argv:
        target = Path(sys.argv[sys.argv.index('--splice') + 1])
        src = target.read_text(encoding='utf-8')
        a, b = src.index(BEGIN), src.index(END) + len(END)
        target.write_text(src[:a] + js + src[b:], encoding='utf-8', newline='')
        print('spliced into', target)
