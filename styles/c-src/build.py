"""Build style-c.html (pixel art) from pixel maps. Writes the HTML file; no JS in output."""
import random
from pathlib import Path
from pix import Grid, PAL
from dog import make_dog

OUT = Path(__file__).resolve().parent.parent / "style-c.html"  # styles/style-c.html
U = 4                       # one art pixel = 4 css px, everywhere
W, SH, TH = 100, 104, 188   # world width, scene height, world height incl. soil (units)
rnd = random.Random(11)
g = Grid(W, TH)


def band(y0, a, b):
    """3-row ordered dither from colour a (above) into colour b (below)."""
    for x in range(W):
        g.set(x, y0, b if x % 4 == 0 else a)
        g.set(x, y0 + 1, b if (x + y0) % 2 else a)
        g.set(x, y0 + 2, a if x % 4 == 2 else b)


# ---------- sky ----------
g.rect(0, 0, W - 1, 9, '1'); band(10, '1', '2')
g.rect(0, 13, W - 1, 24, '2'); band(25, '2', '3')
g.rect(0, 28, W - 1, 37, '3'); band(38, '3', '4')
g.rect(0, 41, W - 1, 58, '4')
for (x, y) in [(5, 4), (31, 2), (44, 8), (83, 1), (14, 9), (71, 10)]:
    g.set(x, y, 'W')
for (x, y) in [(23, 6), (53, 5), (97, 2)]:          # twinkle crosses
    g.set(x, y, 'W'); g.set(x - 1, y, 'g'); g.set(x + 1, y, 'g'); g.set(x, y - 1, 'g'); g.set(x, y + 1, 'g')


def cloud(x, y, w):
    g.hline(x + 3, x + 7, y - 2, 'W'); g.hline(x + 2, x + 8, y - 1, 'W')
    g.hline(x + w - 7, x + w - 4, y - 1, 'W')
    g.hline(x + 1, x + w - 2, y, 'W')
    g.hline(x, x + w - 1, y + 1, 'W')
    g.hline(x, x + w - 1, y + 2, 'g')
    g.hline(x + 2, x + w - 3, y + 3, 'g')


cloud(40, 33, 15); cloud(2, 44, 13); cloud(84, 28, 13)
for (bx, by) in [(20, 30), (27, 34), (62, 15)]:      # distant birds
    g.set(bx, by, 'N'); g.set(bx + 1, by + 1, 'N'); g.set(bx + 2, by, 'N'); g.set(bx - 1, by - 1, 'N'); g.set(bx + 3, by - 1, 'N')


# ---------- hills ----------
def hill(cx, top, half, c, base=60):
    for x in range(cx - half, cx + half + 1):
        d = abs(x - cx) / half
        h = int(round(top + (base - top) * d * d))
        for y in range(h, base + 1):
            g.set(x, y, c)


hill(18, 45, 28, 'g'); hill(62, 43, 26, 'g'); hill(100, 47, 18, 'g')
hill(34, 51, 30, 't'); hill(86, 52, 30, 't'); hill(-4, 53, 16, 't')
for x in range(W):                                   # far tree line pixels on the teal hills
    if g.get(x, 56) == 't' and x % 5 == 0:
        g.set(x, 55, 't')

# ---------- meadow ----------
g.rect(0, 58, W - 1, SH - 1, 'v')
for x in range(0, W, 2):
    g.set(x, 57, 'v')
for _ in range(80):
    x, y = rnd.randrange(W), rnd.randrange(60, SH - 7)
    c = 'l' if rnd.random() < .55 else 't'
    g.set(x, y, c); g.set(x - 1, y + 1, c); g.set(x + 1, y + 1, c)
g.rect(0, SH - 6, W - 1, SH - 1, 't')                # front shadow band
for x in range(0, W, 2):
    g.set(x, SH - 7, 't')
for x in range(1, W, 4):
    g.set(x, SH - 6, 'v'); g.set(x, SH - 5, 'v')
for (x, y, c) in [(31, 99, 'Y'), (47, 101, 'W'), (60, 98, 'p'), (88, 100, 'Y'), (71, 102, 'W'), (24, 97, 'W'), (96, 94, 'p'), (4, 100, 'Y')]:
    g.set(x, y, c); g.set(x - 1, y, 'Y' if c == 'W' else 'W'); g.set(x, y + 1, 'l')

# ---------- soil (behind the UI) ----------
g.hline(0, W - 1, SH, 'B')
for x in range(0, W, 3):
    g.set(x, SH + 1, 't')
for _ in range(170):
    x, y = rnd.randrange(W), rnd.randrange(SH + 3, TH)
    g.set(x, y, 'B' if rnd.random() < .75 else 'w')
    if rnd.random() < .35:
        g.set(x + 1, y, 'B')

# ---------- doghouse (set back, base on row 82) ----------
PX, PY, EAVE, BASE = 76, 19, 41, 82
L, R = 55, 97
HX = -4                      # whole house shifted left: roof outline keeps 2 units of sky on the right
house = Grid(W, TH)
for r in range(PY, EAVE + 1):
    hw = r - PY + 2
    house.hline(PX - hw, PX + hw, r, 'R')
gable = set()
for r in range(PY + 6, EAVE + 1):
    hw = r - PY - 5
    for x in range(max(L, PX - hw), min(R, PX + hw) + 1):
        house.set(x, r, 'w'); gable.add((x, r))
house.rect(L, EAVE + 1, R, BASE, 'w')
# roof: lit left slope, dark right slope, shingle courses only on the roof band
for r in range(PY, EAVE + 1):
    hw = r - PY + 2
    house.set(PX - hw, r, 'p'); house.set(PX - hw + 1, r, 'p')
    house.set(PX + hw, r, 'M'); house.set(PX + hw - 1, r, 'M')
    if (r - PY) % 3 == 1:
        for x in range(PX - hw + 2, PX + hw - 1):
            if (x, r) not in gable and (x + r) % 4 != 0:
                house.set(x, r, 'M')
for r in range(PY + 6, EAVE + 1):                    # gable trim
    hw = r - PY - 5
    for x in (PX - hw - 1, PX + hw + 1):
        if L <= x <= R:
            house.set(x, r, 'M')
house.hline(PX - (EAVE - PY + 2), PX + (EAVE - PY + 2), EAVE, 'M')
# round vent window in the gable
for (x, y) in [(75, 31), (76, 31), (77, 31), (74, 32), (78, 32), (74, 33), (78, 33), (75, 34), (76, 34), (77, 34)]:
    house.set(x, y, 'b')
house.hline(75, 77, 32, 'N'); house.hline(75, 77, 33, 'N')
# planks
for y in range(EAVE + 5, BASE, 5):
    house.hline(L + 1, R - 1, y, 'b')
    for x in range(L + 3 + (y % 10), R - 1, 10):
        house.set(x, y - 2, 'b')
house.hline(L, R, EAVE + 1, 'b')
house.rect(R - 1, EAVE + 2, R, BASE, 'b')
# door arch
DX0, DX1, DY0 = 70, 82, 61
for y in range(DY0, BASE + 1):
    inset = {DY0: 3, DY0 + 1: 1}.get(y, 0)
    house.hline(DX0 + inset, DX1 - inset, y, 'K')
for y in range(DY0 + 2, BASE + 1):
    house.set(DX0 + 1, y, 'N')
house.hline(DX0 + 2, DX0 + 3, DY0 + 1, 'N')
house.hline(DX0 - 1, DX1 + 1, BASE, 'b')
# vent grille (the machine) left of the door
house.rect(58, 64, 66, 74, 'N')
for y in range(65, 74, 2):
    house.hline(59, 65, y, 'g')
house.rect(58, 60, 60, 62, 'N')                       # LED housing
house.outline()
g.stamp(house, HX, 0)
LED = (59 + HX, 61)
for (x, y) in [(98, 78), (99, 79), (99, 80), (99, 81), (99, 82)]:   # power cable
    g.set(x + HX, y, 'N')
g.rows({83: (54 + HX, 98 + HX), 84: (56 + HX, 96 + HX)}, 't')            # house shadow

# ---------- dig site ----------
DOGX, DOGY = 2, 60                                   # feet on row 96
g.rows({96: (12, 43), 97: (15, 40)}, 't')            # dog shadow
for y, (a, b) in {94: (0, 18), 95: (0, 20), 96: (0, 20), 97: (1, 19), 98: (3, 16)}.items():
    g.hline(a, b, y, 'b')
for y, (a, b) in {95: (2, 14), 96: (1, 16), 97: (4, 13)}.items():
    g.hline(a, b, y, 'B')
dog = make_dog()
g.stamp(dog, DOGX, DOGY)

pile = Grid(W, TH)                                   # dirt pile + bone, between dog and house
for y, (a, b) in {88: (55, 57), 89: (53, 59), 90: (51, 61), 91: (50, 62), 92: (49, 63),
                  93: (48, 64), 94: (48, 65), 95: (47, 65)}.items():
    pile.hline(a, b, y, 'b')
for (x, y) in [(54, 90), (58, 92), (51, 93), (61, 94), (56, 94), (53, 95), (63, 93)]:
    pile.set(x, y, 'B')
for (x, y) in [(55, 89), (52, 92), (57, 91), (60, 93)]:
    pile.set(x, y, 'w')
bone = Grid(W, TH)
for j, r in enumerate(["CC......CC", "CCCCCCCCCC", "cCCCCCCCCc", "cc......cc"]):
    for i, ch in enumerate(r):
        if ch != '.':
            bone.set(51 + i, 85 + j, ch)
bone.outline()
g.stamp(bone, 0, 0)
pile.outline()
g.stamp(pile, 0, 0)
for (x, y, c) in [(19, 93, 'b'), (20, 94, 'b'), (21, 95, 'b'), (11, 94, 'B'), (16, 94, 'b'), (0, 93, 'b')]:
    g.set(x, y, c)

paths = g.to_paths()
world_paths = (f'<rect y="{SH}" width="{W}" height="{TH - SH}" fill="{PAL["b"]}"/>' +
               ''.join(f'<path fill="{PAL[c]}" d="{d}"/>' for c, d in paths.items()))
speck_d = ''.join(f'M{x} {y}h1v1h-1z' for x, y in [(22, 91), (23, 89), (25, 88), (26, 90), (24, 92), (27, 91)])


# ---------- small pixel icons (same 4px scale) ----------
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


def sprite_svg(rows, cls=''):
    w, h = len(rows[0]), len(rows)
    body = ''.join(f'<path fill="{PAL[c]}" d="{bitmap(rows, c)}"/>' for c in sorted(set(''.join(rows)) - {'.'}))
    return (f'<svg class="{cls}" viewBox="0 0 {w} {h}" width="{w * U}" height="{h * U}" '
            f'shape-rendering="crispEdges" aria-hidden="true">{body}</svg>')


def icon(rows):
    return (f'<svg viewBox="0 0 7 7" width="28" height="28" shape-rendering="crispEdges" aria-hidden="true">'
            f'<path fill="currentColor" d="{bitmap(rows, "X")}"/></svg>')


ICON_DOG = icon(["..X.X..", "..X.X..", "X.....X", "X.XXX.X", ".XXXXX.", ".XXXXX.", "..XXX.."])
ICON_VIL = icon(["...X...", "..XXX..", ".XXXXX.", "XXXXXXX", ".XX.XX.", ".XX.XX.", ".XX.XX."])
ICON_SHOP = icon(["..XXX..", ".X...X.", "XXXXXXX", "XXXXXXX", "XXX.XXX", "XXXXXXX", ".XXXXX."])
ICON_PRO = icon(["..XXX..", "..XXX..", "..XXX..", ".......", ".XXXXX.", "XXXXXXX", "XXXXXXX"])
BONE = sprite_svg([".KK...KK.",
                   "KCCK.KCCK",
                   ".KCCKCCcK",
                   ".KCCCCcK.",
                   "KCcKKKCcK",
                   ".KK...KK."][:0] or
                  ["KK.....KK", "KCK...KCK", ".KCKKKCK.", ".KCCCCcK.", "KCcKKKKcK", "KK.....KK"])
BONE = sprite_svg(["KK.......KK", "KCKKKKKKKCK", ".KCCCCCCCK.", "KccKKKKKccK", "KK.......KK"])
FLAME = sprite_svg(["..K....", "..KK...", ".KpK.K.", ".KppKpK", "KppYppK", "KpYYYpK", ".KYYYK.", "..KKK.."])
SHOVEL = sprite_svg(["....KK", "...KbK", "..KbK.", "KKbK..", "KggK..", "KgK...", ".K...."])
BUBBLE_TAIL = sprite_svg(["KWWWWK", ".KWWK.", ".KWK..", "KK...."], 'sc-tail')
NEXT = sprite_svg(["KKKKK", ".KYK.", "..K.."], 'sc-next')
PAW = sprite_svg(["K...", "KK..", "KKK.", "KKKK", "KKK.", "KK..", "K..."], "sc-cur")

NOTCH = ("polygon(4px 0,calc(100% - 4px) 0,calc(100% - 4px) 4px,100% 4px,100% calc(100% - 4px),"
         "calc(100% - 4px) calc(100% - 4px),calc(100% - 4px) 100%,4px 100%,4px calc(100% - 4px),"
         "0 calc(100% - 4px),0 4px,4px 4px)")
OUTLINE_TS = ",".join(f"{x}px {y}px 0 #1a1c2c" for x, y in
                      [(-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, -2), (-2, 2), (2, 2), (0, 4), (2, 4), (-2, 4)])
UI_TOP = 44 + SH * U            # 460
TAB_H = 64

css = f"""
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#1a1c2c}}
.sc-phone{{position:relative;width:400px;height:860px;overflow:hidden;background:#1a1c2c;color:#1a1c2c;
 font-family:'VT323',monospace;font-size:20px;line-height:1;isolation:isolate}}
.sc-phone svg{{display:block}}
.sc-world{{position:absolute;left:0;top:44px;z-index:-2}}
.sc-top{{position:absolute;left:0;top:0;width:400px;height:44px;display:flex;align-items:center;
 justify-content:space-between;padding:0 8px 0 12px;background:#1a1c2c;box-shadow:inset 0 -4px #333c57}}
.sc-logo{{font-family:'Press Start 2P',monospace;font-size:12px;color:#ffcd75}}
.sc-logo b{{color:#73eff7;font-weight:400}}
.sc-demo{{background:#fff1d6;color:#1a1c2c;font-size:18px;line-height:18px;padding:4px 8px 6px;clip-path:{NOTCH};
 box-shadow:inset 0 -3px #f2c98a}}
.sc-scene{{position:absolute;left:0;top:44px;width:400px;height:{SH * U}px}}
.sc-say{{position:absolute;font-family:'Press Start 2P',monospace;font-size:12px;line-height:12px;white-space:nowrap;
 text-shadow:{OUTLINE_TS};animation:sc-bob 2.4s steps(1) infinite}}
.sc-say1{{left:16px;top:22px;color:#a7f070}}
.sc-say2{{left:244px;top:14px;color:#ef7d57;animation-delay:-.8s}}
.sc-say3{{left:118px;top:64px;color:#ffcd75;animation-delay:-1.6s}}
@keyframes sc-bob{{50%{{transform:translateY(-4px)}}}}
.sc-bubble{{position:absolute;left:12px;top:158px;background:#f4f4f4;border:4px solid #1a1c2c;clip-path:{NOTCH};
 padding:8px 10px 6px;font-family:'Press Start 2P',monospace;font-size:12px;line-height:18px;color:#1a1c2c;
 box-shadow:inset 0 -4px #94b0c2}}
.sc-tail{{position:absolute;left:44px;top:214px}}
.sc-plaque{{position:absolute;left:{(L + HX) * U + 6}px;top:{(EAVE + 3) * U}px;width:{(R - L + 1) * U - 12}px;height:30px;
 background:#fff1d6;border:4px solid #1a1c2c;clip-path:{NOTCH};font-size:18px;line-height:20px;text-align:center;
 box-shadow:inset 0 -3px #f2c98a}}
.sc-tag{{position:absolute;left:{(58 + HX) * U - 2}px;top:{52 * U + 2}px;padding:3px 3px 2px 4px;background:#94b0c2;
 border:2px solid #1a1c2c;font-family:'Press Start 2P',monospace;font-size:8px;line-height:8px}}
.sc-led{{animation:sc-blink 1.6s steps(1) infinite}}
@keyframes sc-blink{{50%{{fill:#257179}}}}
.sc-specks{{animation:sc-fly .9s steps(3) infinite}}
@keyframes sc-fly{{0%{{transform:translate(0,2px)}}100%{{transform:translate(-3px,-3px)}}}}
.sc-ui{{position:absolute;left:0;top:{UI_TOP}px;width:400px;height:{860 - UI_TOP - TAB_H}px;padding:12px 16px 0 14px;
 display:flex;flex-direction:column;gap:10px;filter:drop-shadow(4px 4px 0 #4a2a1f)}}
.sc-box{{position:relative;background:#fff1d6;border:4px solid #1a1c2c;clip-path:{NOTCH};box-shadow:inset 0 -4px #f2c98a}}
.sc-status{{display:flex;align-items:center;gap:10px;height:62px;padding:0 12px 0 10px;color:#f4f4f4;
 background:linear-gradient(#3b5dc9 0 28px,#29366f 28px);box-shadow:inset 0 0 0 4px #f4f4f4}}
.sc-status svg,.sc-stat svg{{flex:none}}
.sc-st1{{font-size:26px;line-height:24px}}
.sc-st2{{font-size:18px;line-height:18px;color:#94b0c2;margin-top:1px}}
.sc-next{{margin-left:auto;align-self:flex-end;margin-bottom:8px;animation:sc-blink2 1s steps(1) infinite}}
@keyframes sc-blink2{{50%{{opacity:0}}}}
.sc-led2{{width:12px;height:12px;background:#a7f070;box-shadow:0 0 0 4px #1a1c2c;margin:0 4px 0 4px;animation:sc-blink3 1.6s steps(1) infinite}}
@keyframes sc-blink3{{50%{{background:#38b764}}}}
.sc-row{{display:flex;gap:8px;height:62px}}
.sc-stat{{display:flex;align-items:center;gap:6px;padding:0 6px 0 8px;min-width:0}}
.sc-treats{{flex:0 0 118px}}
.sc-streak{{flex:1}}
.sc-num{{font-size:36px;line-height:28px}}
.sc-lbl{{font-size:18px;line-height:16px;color:#7a4430;text-transform:uppercase;letter-spacing:1px}}
.sc-hint{{font-size:18px;line-height:16px;color:#5d275d;white-space:nowrap}}
.sc-pack{{padding:6px 12px 8px}}
.sc-pack-h{{display:flex;justify-content:space-between;align-items:baseline}}
.sc-pack-t{{font-family:'Press Start 2P',monospace;font-size:12px;line-height:12px}}
.sc-pack-n{{font-size:28px;line-height:20px}}
.sc-bar{{height:20px;margin:5px 0 5px;border:4px solid #1a1c2c;background:#1a1c2c;
 background-image:repeating-linear-gradient(90deg,#a7f070 0 13px,transparent 13px 16px),
  repeating-linear-gradient(90deg,#38b764 0 13px,transparent 13px 16px),
  repeating-linear-gradient(90deg,#333c57 0 13px,transparent 13px 16px);
 background-size:{14 * 16}px 4px,{14 * 16}px 100%,100% 100%;background-repeat:no-repeat;background-position:2px 0,2px 0,2px 0}}
.sc-pack p{{font-size:18px;line-height:16px;color:#5d275d}}
.sc-walk{{display:flex;align-items:center;justify-content:center;gap:14px;width:100%;height:74px;flex:none;border:4px solid #1a1c2c;
 clip-path:{NOTCH};background:#ffcd75;color:#1a1c2c;cursor:pointer;font:inherit;
 box-shadow:inset 0 -10px #ef7d57,inset 4px 4px #fff1d6,inset -4px 0 #ef7d57}}
.sc-walk:active{{transform:translateY(4px);box-shadow:inset 0 -4px #ef7d57,inset 4px 4px #ef7d57}}
.sc-walk-t{{display:flex;flex-direction:column;align-items:flex-start;gap:4px;margin-bottom:6px}}
.sc-walk-l{{font-family:'Press Start 2P',monospace;font-size:24px;line-height:24px}}
.sc-walk-s{{font-size:20px;line-height:18px}}
.sc-cur{{animation:sc-nudge 1s steps(1) infinite}}
@keyframes sc-nudge{{50%{{transform:translateX(4px)}}}}
.sc-tabs{{position:absolute;left:0;bottom:0;width:400px;height:{TAB_H}px;display:flex;background:#1a1c2c;box-shadow:inset 0 4px #333c57}}
.sc-tab{{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;border:0;background:none;
 color:#94b0c2;font:18px/16px 'VT323',monospace;cursor:pointer;padding-top:4px}}
.sc-tab[aria-current]{{color:#ffcd75;background:#333c57;box-shadow:inset 0 4px #ffcd75}}
"""

html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=400">
<title>WoWSuch - Dog home - style C (pixel)</title>
<link href="https://fonts.googleapis.com/css2?family=Press+Start+2P&family=VT323&display=swap" rel="stylesheet">
<style>{css}</style></head>
<body><div class="sc-phone">
<svg class="sc-world" viewBox="0 0 {W} {TH}" width="400" height="{TH * U}" shape-rendering="crispEdges" aria-hidden="true">{world_paths}<rect class="sc-led" x="{LED[0]}" y="{LED[1]}" width="1" height="1" fill="#a7f070"/><path class="sc-specks" fill="#7a4430" d="{speck_d}"/></svg>
<header class="sc-top"><span class="sc-logo">WoW<b>Such</b></span><span class="sc-demo">Demo · play mode · no real money</span></header>
<section class="sc-scene" aria-label="Biscuit the shiba digging in front of doghouse No. 1">
<span class="sc-say sc-say1">very walk</span><span class="sc-say sc-say2">much treats</span><span class="sc-say sc-say3">so streak</span>
<div class="sc-bubble">wow.<br>such digging.</div>{BUBBLE_TAIL}
<div class="sc-plaque">No. 1 · Biscuit Hill</div>
<div class="sc-tag">L9</div>
</section>
<main class="sc-ui">
<div class="sc-box sc-status">{SHOVEL}<div><p class="sc-st1">Biscuit is digging</p><p class="sc-st2">Biscuit Hill · No. 1 mirrors a real L9</p></div></div>
<div class="sc-row">
<div class="sc-box sc-stat sc-treats">{BONE}<div><p class="sc-num">120</p><p class="sc-lbl">Treats</p></div></div>
<div class="sc-box sc-stat sc-streak">{FLAME}<div><p class="sc-num">5 days <span class="sc-lbl">streak</span></p><p class="sc-hint">2 more days → +30 treats</p></div></div>
</div>
<div class="sc-box sc-pack"><div class="sc-pack-h"><span class="sc-pack-t">Pack walks today</span><span class="sc-pack-n">14 / 20</span></div>
<div class="sc-bar" role="img" aria-label="14 of 20 pack walks"></div><p>20 walks → double treats tomorrow</p></div>
<button class="sc-walk" type="button">{PAW}<span class="sc-walk-t"><span class="sc-walk-l">WALK</span><span class="sc-walk-s">+10 treats · once a day</span></span></button>
</main>
<nav class="sc-tabs" aria-label="Main">
<button class="sc-tab" type="button" aria-current="page">{ICON_DOG}Dog</button>
<button class="sc-tab" type="button">{ICON_VIL}Village</button>
<button class="sc-tab" type="button">{ICON_SHOP}Shop</button>
<button class="sc-tab" type="button">{ICON_PRO}Profile</button>
</nav>
</div></body></html>
"""
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_bytes(html.encode('utf-8'))
print('bytes', len(html.encode('utf-8')))
