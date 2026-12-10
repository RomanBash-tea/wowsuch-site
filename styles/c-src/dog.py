from pix import Grid

LEFT = [  # left half (12 cols) of a 24-wide front-facing shiba head
    "...KK.......",
    "..KOOK......",
    "..KOpOK.....",
    ".KOppOK.....",
    ".KOpppOK....",
    ".KOpppOKKKKK",
    "KOOppOOOOOOO",
    "KOOOOOOOOOHH",
    "KOOOOOOOOOOH",
    "KOOOCCCOOOOO",
    "KOOOOOOOOOOO",
    "KOOOKKKOOOOO",
    "KOOKKKKOOOOO",
    "KCCOKKKOOOOO",
    "KCCCCOOOOOOO",
    "KCCCCCCOOOOO",
    "KCCCCCCCCCKK",
    "KCCCCCCCCCCK",
    ".KCCCCCCKCCK",
    ".KCCCCCCCKRR",
    "..KcCCCCCCKK",
    "...KccCCCCCC",
    "....KKcccccc",
    "......KKKKKK",
]
HEAD = [r + r[::-1] for r in LEFT]

TAIL = [  # 13 wide thick crescent curl: base on the rump, cream underside on the inner curve,
          # tip resting on the back toward the head; under the arc is the dog's own back, in shade
    "....KKKKK....",
    "..KKHHHHOKK..",
    ".KHHOOOOOOOK.",
    "KHOOOOOOOOODK",
    "KOOOCCCCCOODK",
    "KOOCKKKKKCODK",
    ".KCKDDDDDKODK",
    "..K.DDDDDKODK",
    "........KOODK",
    ".......KOODK.",
]


def make_dog():
    g = Grid(43, 39)
    # body: shoulder-to-rump roughly square, rump up (digging stance)
    g.rows({12: (30, 38), 13: (26, 40), 14: (23, 40)}, 'O')
    g.rect(22, 15, 40, 24, 'O')
    g.rows({25: (23, 40), 26: (24, 39)}, 'O')
    g.rows({13: (26, 31), 14: (23, 29), 15: (23, 26)}, 'H')
    g.rows({22: (39, 40), 23: (38, 40), 24: (36, 40), 25: (34, 40), 26: (32, 39)}, 'D')
    g.rows({24: (25, 31), 25: (24, 31), 26: (25, 30)}, 'C')
    # far legs (shaded)
    g.rect(25, 26, 29, 35, 'D'); g.rect(24, 36, 29, 36, 'c')
    g.rect(15, 26, 19, 35, 'D'); g.rect(14, 36, 19, 36, 'c')
    # near hind leg: thigh, shin, paw
    g.rows({21: (32, 37), 22: (31, 39), 23: (31, 39), 24: (31, 39), 25: (31, 39), 26: (32, 39), 27: (32, 38), 28: (33, 38)}, 'O')
    g.rows({21: (32, 35), 22: (31, 34), 23: (31, 33)}, 'H')
    g.rect(33, 29, 37, 34, 'O'); g.rect(37, 29, 37, 34, 'D')
    g.rect(32, 35, 38, 36, 'C'); g.hline(32, 38, 36, 'c')
    # chest
    g.rect(5, 20, 21, 27, 'C')
    g.rows({28: (7, 20), 29: (9, 18)}, 'C')
    # near front leg thrown forward mid-scoop
    g.rect(7, 28, 12, 30, 'C')
    g.rect(4, 31, 10, 32, 'C')
    g.rect(1, 33, 8, 34, 'C')
    g.hline(1, 8, 34, 'c')
    g.rect(7, 28, 7, 30, 'c')
    # head on top
    g.ascii(HEAD, 0, 0)
    # eye highlights (light from the upper right, same side on both eyes)
    g.set(6, 12, 'W'); g.set(19, 12, 'W')
    # right side of the face in shade
    for y in range(6, 16):
        if g.get(22, y) == 'O':
            g.set(22, y, 'D')
    for y in range(13, 21):
        if g.get(22, y) == 'C':
            g.set(22, y, 'c')
    # blush
    g.set(3, 15, 'p'); g.set(20, 15, 'p')
    # collar
    g.hline(5, 18, 22, 'R'); g.hline(6, 17, 23, 'M')
    g.rect(11, 23, 12, 24, 'Y')
    # tail last
    g.ascii(TAIL, 28, 6)
    g.outline()
    g.set(2, 34, 'K'); g.set(5, 34, 'K')            # toes
    g.set(35, 36, 'K')
    for y in range(29, 35):                           # hind shin front edge
        g.set(32, y, 'K')
    return g


if __name__ == '__main__':
    make_dog().preview('dog.png')
