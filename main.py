"""CHRISTMAS GARDEN - an ASCII Christmas tree dressed in orchids and peonies, with a gift below.

Click the gift and a letter floats out. Click the envelope to open it, then click the link.

Run:  python main.py   (1080x1120 canvas, 30 fps)
Keys: ESC quit | SPACE pause | R wrap the gift again | S save PNG
Optional: put an image named sticker.png beside this file to use it on the envelope.
"""
import math
import random
import webbrowser
from pathlib import Path

import pygame

W, H = 1080, 1120
FPS = 30
TAU = math.tau
LINK = "https://open.spotify.com/playlist/06caQBAGs3Ac8bXVcEEdMQ?si=9bfa310b0e854c7d"
HERE = Path(__file__).resolve().parent

CREAM = (250, 240, 220)
GOLD = (255, 205, 100)
RED = (176, 30, 58)
INK = (62, 36, 48)

GIFT = pygame.Rect(435, 965, 210, 120)              # box body
LID = pygame.Rect(422, 930, 236, 44)
ENV_W, ENV_H = 640, 420
ENV_CENTER = (540, 650)


def clamp(x):
    return max(0.0, min(1.0, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def mix(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * clamp(k)) for i in range(3))


def font(names, size, bold=False, italic=False):
    return pygame.font.SysFont(names, size, bold=bold, italic=italic)


def mono(size):
    return font("consolas,dejavusansmono,couriernew,monospace", size, bold=True)


def serif(size, italic=False):
    return font("georgia,dejavuserif,timesnewroman,serif", size, italic=italic)


def glow_sprite(radius, color):
    s = pygame.Surface((radius * 2, radius * 2))
    for r in range(radius, 0, -1):
        k = (1 - r / radius) ** 2
        pygame.draw.circle(s, [int(c * k) for c in color], (radius, radius), r)
    return s


# ------------------------------------------------------------------ flowers
def petal_points(cx, cy, angle, length, width, ruffle=0.0, phase=0.0, round_tip=.55):
    """Outline of one petal growing from (cx, cy) in direction `angle`."""
    left, right = [], []
    for i in range(25):
        u = i / 24
        half = width * math.sin(math.pi * u ** (1 - round_tip * .45)) ** .65
        half *= 1 + ruffle * math.sin(u * 21 + phase)
        reach = length * u
        if u > .85:
            reach += length * ruffle * .5 * math.sin(u * 60 + phase)
        x, y = cx + math.cos(angle) * reach, cy + math.sin(angle) * reach
        nx, ny = -math.sin(angle) * half, math.cos(angle) * half
        left.append((x + nx, y + ny))
        right.append((x - nx, y - ny))
    return left + right[::-1]


def draw_petal(surf, glyph, rng, c, angle, length, width, inner, outer, **shape):
    """A filled petal with a soft gradient, a bright rim and ASCII veins."""
    for k, scale in enumerate((1.0, .86, .68, .48)):
        pts = petal_points(c[0], c[1], angle, length * scale, width * scale, **shape)
        pygame.draw.polygon(surf, mix(outer, inner, k / 3), pts)
        if k == 0:
            pygame.draw.aalines(surf, mix(outer, (255, 255, 255), .55), True, pts)
    for _ in range(int(length * width / 55)):
        u = rng.uniform(.2, .92)
        v = rng.uniform(-.65, .65) * math.sin(math.pi * u)
        x = c[0] + math.cos(angle) * length * u - math.sin(angle) * width * v
        y = c[1] + math.sin(angle) * length * u + math.cos(angle) * width * v
        col = mix(mix(inner, outer, u), (255, 255, 255), rng.uniform(.15, .5))
        g = glyph.render(rng.choice(".:'*~"), True, col)
        surf.blit(g, g.get_rect(center=(x, y)))


def make_peony(radius, inner, outer, rng, glyph):
    size = radius * 2 + 16
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    c = (size / 2, size / 2)
    # rings of ruffled, cupped petals, large outside and tight in the heart
    for ring, (n, ln, wd) in enumerate(((8, 1.0, .46), (7, .78, .38), (6, .57, .30), (5, .38, .22))):
        turn = rng.uniform(0, TAU)
        for i in range(n):
            draw_petal(s, glyph, rng, c, turn + i * TAU / n + rng.uniform(-.12, .12),
                       radius * ln, radius * wd,
                       mix(inner, outer, .1 * ring), mix(outer, inner, .18 * ring),
                       ruffle=.09, phase=rng.uniform(0, TAU), round_tip=.9)
    for _ in range(16):
        a, d = rng.uniform(0, TAU), rng.uniform(0, radius * .16)
        pygame.draw.circle(s, GOLD, (c[0] + math.cos(a) * d, c[1] + math.sin(a) * d), max(2, radius // 22))
    return s


def make_orchid(radius, base, accent, rng, glyph):
    """Moth orchid: three slim sepals, two broad petals and a bright lip."""
    size = radius * 2 + 16
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    c = (size / 2, size / 2 - radius * .06)
    throat = mix(base, accent, .45)
    for deg in (-90, 38, 142):
        draw_petal(s, glyph, rng, c, math.radians(deg), radius * .95, radius * .27, throat, base, round_tip=.35)
    for deg in (-6, 186):
        draw_petal(s, glyph, rng, c, math.radians(deg), radius * .98, radius * .52, throat, base, round_tip=.95)
    for _ in range(26):                                      # freckles
        a, d = rng.uniform(0, TAU), rng.uniform(radius * .12, radius * .44)
        pygame.draw.circle(s, accent, (c[0] + math.cos(a) * d, c[1] + math.sin(a) * d), 2)
    for deg, ln, wd in ((58, .50, .17), (122, .50, .17), (90, .66, .22)):   # lip
        draw_petal(s, glyph, rng, c, math.radians(deg), radius * ln, radius * wd,
                   (255, 205, 60), accent, round_tip=.8)
    for side in (-1, 1):                                     # lip tendrils
        pts = [(c[0] + side * radius * x, c[1] + radius * y) for x, y in ((.05, .58), (.17, .72), (.10, .80))]
        pygame.draw.lines(s, (255, 225, 150), False, pts, 2)
    pygame.draw.circle(s, (255, 250, 240), c, max(3, radius // 8))
    pygame.draw.circle(s, (255, 190, 40), (c[0], c[1] + radius * .09), max(2, radius // 14))
    return s


# ------------------------------------------------------------------ tree and background
def half_width(y):
    """Half width of the tree at height y: five scalloped tiers."""
    top, bottom = 165, 930
    u = clamp((y - top) / (bottom - top))
    tier = (u * 5) % 1 if u < 1 else 1
    return (22 + 390 * u) * (.72 + .28 * tier)


def build_scene(rng):
    bg = pygame.Surface((W, H))
    for y in range(H):
        pygame.draw.line(bg, mix((10, 12, 38), (36, 18, 48), y / H), (0, y), (W, y))
    bg.blit(glow_sprite(520, (34, 30, 62)), (20, 40), special_flags=pygame.BLEND_ADD)
    for _ in range(180):
        pygame.draw.circle(bg, mix((90, 90, 140), (235, 235, 255), rng.random()),
                           (rng.randrange(W), rng.randrange(820)), rng.choice((1, 1, 1, 2)))
    # snowy ground
    pygame.draw.ellipse(bg, (150, 165, 205), (-200, 1030, W + 400, 300))
    pygame.draw.ellipse(bg, (196, 208, 236), (-120, 1052, W + 240, 260))

    g = mono(19)
    cache = {}

    def stamp(ch, col, pos):
        key = (ch, col)
        if key not in cache:
            cache[key] = g.render(ch, True, col)
        bg.blit(cache[key], cache[key].get_rect(center=pos))

    pygame.draw.rect(bg, (78, 46, 34), (508, 900, 64, 140))
    for y in range(910, 1040, 14):
        for x in range(516, 570, 12):
            stamp("|", (140, 92, 62), (x, y))
    # soft dark body, then thousands of needles
    body = [(540 - half_width(y), y) for y in range(165, 931, 5)]
    body += [(540 + half_width(y), y) for y in range(930, 164, -5)]
    pygame.draw.polygon(bg, (10, 52, 40), body)
    for y in range(160, 946, 8):
        hw = half_width(min(y, 930))
        for _ in range(int(hw * .34) + 4):
            dx = rng.uniform(-1, 1)
            x = 540 + dx * hw + rng.uniform(-9, 9)
            yy = y + rng.uniform(-6, 6) + 18 * dx * dx      # boughs droop at the tips
            light = clamp(.55 - .35 * dx + rng.uniform(-.35, .35))
            col = mix((16, 82, 54), (128, 214, 132), light)
            col = tuple(v // 8 * 8 for v in col)
            ch = rng.choice("//*^y" if dx < -.15 else "\\\\*^y" if dx > .15 else "|*^A")
            stamp(ch, col, (x, yy))
    return bg


# ------------------------------------------------------------------ envelope art
def music_note(surf, x, y, size, color):
    pygame.draw.ellipse(surf, color, (x, y, size, size * .72))
    top = y - size * 1.5
    pygame.draw.line(surf, color, (x + size - 2, y + size * .36), (x + size - 2, top), max(2, size // 6))
    pygame.draw.line(surf, color, (x + size - 2, top), (x + size * 1.6, top + size * .55), max(2, size // 5))


def make_sticker(d=190):
    """A penguin in headphones, eyes closed, enjoying a song (or the user's sticker.png)."""
    s = pygame.Surface((d, d), pygame.SRCALPHA)
    pygame.draw.circle(s, (206, 232, 246), (d // 2, d // 2), d // 2)
    custom = HERE / "sticker.png"
    if custom.exists():
        img = pygame.image.load(str(custom)).convert_alpha()
        k = d * .86 / max(img.get_size())
        img = pygame.transform.smoothscale(img, (int(img.get_width() * k), int(img.get_height() * k)))
        s.blit(img, img.get_rect(center=(d // 2, d // 2)))
    else:
        navy = (38, 44, 74)
        pygame.draw.ellipse(s, navy, (36, 40, 118, 126))
        for x in (50, 92):
            pygame.draw.ellipse(s, (255, 255, 255), (x, 70, 48, 62))
        pygame.draw.ellipse(s, (255, 255, 255), (52, 100, 86, 56))
        for x in (64, 104):                                  # happy closed eyes
            pygame.draw.arc(s, navy, (x, 90, 22, 20), .25, math.pi - .25, 4)
        pygame.draw.polygon(s, (255, 164, 52), [(80, 114), (110, 114), (95, 131)])
        for x in (52, 118):
            pygame.draw.ellipse(s, (255, 158, 170), (x, 114, 20, 11))
        pygame.draw.arc(s, RED, (32, 24, 126, 130), .05, math.pi - .05, 9)
        for x in (22, 142):
            pygame.draw.rect(s, RED, (x, 76, 26, 52), border_radius=12)
            pygame.draw.rect(s, GOLD, (x + 8, 88, 10, 28), border_radius=5)
    pygame.draw.circle(s, GOLD, (d // 2, d // 2), d // 2, 4)
    return s


class App:
    def __init__(self):
        rng = random.Random(25)
        self.bg = build_scene(rng)
        glyph = mono(11)

        peony_cols = (((255, 214, 226), (226, 72, 128)), ((255, 250, 244), (232, 170, 190)),
                      ((255, 204, 170), (220, 76, 84)))
        orchid_cols = (((255, 252, 255), (196, 40, 150)), ((226, 176, 250), (128, 36, 160)),
                       ((255, 190, 224), (170, 20, 100)))
        # (kind, x, y, radius, colour)
        layout = (("P", 540, 292, 45, 0), ("O", 488, 385, 46, 0), ("O", 606, 398, 40, 1),
                  ("P", 448, 493, 54, 1), ("O", 556, 512, 52, 2), ("P", 650, 500, 40, 2),
                  ("O", 372, 608, 55, 1), ("P", 512, 640, 64, 0), ("O", 668, 622, 55, 0),
                  ("P", 316, 748, 62, 2), ("O", 442, 757, 57, 0), ("P", 618, 755, 55, 1),
                  ("O", 752, 750, 60, 2), ("O", 230, 867, 57, 2), ("P", 372, 872, 52, 0),
                  ("O", 533, 868, 60, 1), ("P", 698, 868, 64, 0), ("O", 846, 874, 52, 0))
        self.flowers = []
        for kind, x, y, r, c in layout:
            if kind == "P":
                img = make_peony(r, *peony_cols[c], rng, glyph)
            else:
                img = make_orchid(r, *orchid_cols[c], rng, glyph)
            self.flowers.append((img, x, y, rng.uniform(0, TAU)))

        self.lights = []
        for y0 in (330, 455, 575, 700, 815):                 # swags of fairy lights
            hw = half_width(y0) * .95
            for i in range(int(hw / 14) + 2):
                u = i / (int(hw / 14) + 1)
                x = 540 - hw + 2 * hw * u
                y = y0 + 48 * math.sin(math.pi * u) - 14 * u
                self.lights.append((x, y, rng.choice((0, 1, 2)), rng.uniform(0, TAU)))
        cols = ((255, 190, 80), (255, 90, 120), (120, 200, 255))
        self.glows = [glow_sprite(15, c) for c in cols]
        self.light_cols = cols
        self.star_glow = glow_sprite(110, (150, 110, 40))
        self.gift_glow = glow_sprite(190, (80, 55, 20))
        self.snow = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(18, 55), rng.uniform(0, TAU),
                      mono(rng.choice((12, 16, 22))).render(rng.choice("*+."), True, (228, 236, 255)))
                     for _ in range(120)]
        self.sticker = make_sticker()
        self.veil = pygame.Surface((W, H), pygame.SRCALPHA)
        self.link_rect = pygame.Rect(0, 0, 0, 0)
        self.reset()

    def reset(self):
        self.state = "closed"            # closed -> gift_open -> letter_open
        self.since = 0.0

    # ------------------------------------------------------------ input
    def hotspot(self, pos, t):
        """What is clickable under `pos` right now: 'gift', 'envelope', 'link' or None."""
        age = t - self.since
        if self.state == "closed" and GIFT.union(LID.inflate(0, 50)).collidepoint(pos):
            return "gift"
        if self.state == "gift_open" and age > 1.8:
            if pygame.Rect(0, 0, ENV_W, ENV_H).move(ENV_CENTER[0] - ENV_W // 2,
                                                    ENV_CENTER[1] - ENV_H // 2).collidepoint(pos):
                return "envelope"
        if self.state == "letter_open" and age > 2.0 and self.link_rect.collidepoint(pos):
            return "link"
        return None

    def click(self, pos, t):
        hit = self.hotspot(pos, t)
        if hit == "gift":
            self.state, self.since = "gift_open", t
        elif hit == "envelope":
            self.state, self.since = "letter_open", t
        elif hit == "link":
            print("Opening", LINK)
            webbrowser.open(LINK)

    # ------------------------------------------------------------ drawing
    def draw_star(self, surf, t):
        cx, cy = 540, 140
        surf.blit(self.star_glow, (cx - 110, cy - 110), special_flags=pygame.BLEND_ADD)
        pulse = 1 + .06 * math.sin(t * 3)
        pts = []
        for i in range(10):
            a, r = -math.pi / 2 + i * math.pi / 5, (48 if i % 2 == 0 else 20) * pulse
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
        pygame.draw.polygon(surf, GOLD, pts)
        pygame.draw.polygon(surf, (255, 245, 200), pts, 3)

    def draw_gift(self, surf, t):
        opened = 0.0 if self.state == "closed" else ease((t - self.since) / .9)
        if self.state == "closed":
            surf.blit(self.gift_glow, (540 - 190, 1010 - 190), special_flags=pygame.BLEND_ADD)
        else:
            pygame.draw.ellipse(surf, (60, 14, 28), (GIFT.x + 4, GIFT.y - 18, GIFT.w - 8, 36))
        pygame.draw.rect(surf, RED, GIFT, border_radius=8)
        g = mono(15).render("*", True, (232, 100, 120))
        for y in range(GIFT.y + 14, GIFT.bottom - 6, 24):
            for x in range(GIFT.x + 14, GIFT.right - 8, 28):
                surf.blit(g, (x, y))
        pygame.draw.rect(surf, GOLD, (GIFT.centerx - 17, GIFT.y, 34, GIFT.h))

        lid = pygame.Surface((LID.w, LID.h + 60), pygame.SRCALPHA)
        pygame.draw.rect(lid, (206, 44, 72), (0, 60, LID.w, LID.h), border_radius=8)
        pygame.draw.rect(lid, GOLD, (LID.w // 2 - 17, 60, 34, LID.h))
        for side in (-1, 1):                                 # bow
            loop = [(LID.w / 2, 60), (LID.w / 2 + side * 68, 14), (LID.w / 2 + side * 76, 50)]
            pygame.draw.polygon(lid, GOLD, loop)
            pygame.draw.aalines(lid, (255, 240, 190), True, loop)
        pygame.draw.circle(lid, (255, 226, 140), (LID.w // 2, 56), 15)
        wiggle = 0
        if self.state == "closed":
            wiggle = 3 * math.sin(t * 14) if t % 3 < .6 else 0
        lid = pygame.transform.rotate(lid, wiggle + 28 * opened)
        center = (LID.centerx + 235 * opened,
                  LID.centery - 30 - 110 * math.sin(math.pi * opened) + 110 * opened)
        surf.blit(lid, lid.get_rect(center=center))

        if self.state == "closed":
            label = serif(26, italic=True).render("click the gift", True, CREAM)
            label.set_alpha(int(170 + 80 * math.sin(t * 3)))
            surf.blit(label, label.get_rect(center=(810, 1030)))

    def envelope_front(self):
        e = pygame.Surface((ENV_W, ENV_H), pygame.SRCALPHA)
        pygame.draw.rect(e, (244, 226, 196), (0, 0, ENV_W, ENV_H), border_radius=16)
        for a, b in (((0, ENV_H), (ENV_W // 2, 190)), ((ENV_W, ENV_H), (ENV_W // 2, 190))):
            pygame.draw.aaline(e, (196, 166, 130), a, b)
        pygame.draw.rect(e, RED, (0, 0, ENV_W, ENV_H), 5, border_radius=16)
        e.blit(self.sticker, self.sticker.get_rect(center=(ENV_W // 2, 200)))
        txt = serif(36, italic=True).render("A letter for you", True, INK)
        e.blit(txt, txt.get_rect(center=(ENV_W // 2, 345)))
        return e

    def draw_envelope(self, surf, t):
        age = t - self.since
        rise = ease((age - .5) / 1.3)
        if rise <= 0:
            return
        env = self.envelope_front()
        scale = .18 + .82 * rise
        env = pygame.transform.rotozoom(env, -10 * (1 - rise), scale)
        bob = 7 * math.sin(t * 2) * rise
        x = 540 + (ENV_CENTER[0] - 540) * rise
        y = 960 + (ENV_CENTER[1] - 960) * rise + bob
        surf.blit(env, env.get_rect(center=(x, y)))
        if rise >= 1:
            for i in range(4):                               # floating music notes
                u = (t * .35 + i / 4) % 1
                side = -1 if i % 2 else 1
                note = pygame.Surface((60, 70), pygame.SRCALPHA)
                music_note(note, 8, 46, 22, (RED, (122, 60, 170))[i % 2])
                note.set_alpha(int(255 * math.sin(math.pi * u)))
                surf.blit(note, (x - 30 + side * (125 + 55 * u) + 8 * math.sin(u * 9), y + 0 - 90 * u - 20))
            hint = serif(26, italic=True).render("click the envelope to open it", True, CREAM)
            surf.blit(hint, hint.get_rect(center=(540, ENV_CENTER[1] + ENV_H // 2 + 45)))

    def draw_letter(self, surf, t, mouse):
        age = t - self.since
        flap, slide, grow = ease(age / .6), ease((age - .6) / .7), ease((age - 1.3) / .7)
        left, top = ENV_CENTER[0] - ENV_W // 2, ENV_CENTER[1] - ENV_H // 2 + int(150 * slide)
        right, bottom, mid = left + ENV_W, top + ENV_H, ENV_CENTER[0]

        tip_y = top + 200 * (1 - 2 * flap)                   # flap swings from front to back
        pygame.draw.rect(surf, (168, 128, 98), (left, top, ENV_W, ENV_H), border_radius=16)
        if flap >= .5:
            pygame.draw.polygon(surf, (222, 196, 160), [(left, top + 4), (right, top + 4), (mid, tip_y)])

        # the sheet of paper: slides up out of the pocket, then comes forward
        pw = int(560 + 180 * grow)
        ph = int(360 + 240 * grow)
        py = (top + 30 - 330 * slide) * (1 - grow) + 290 * grow
        paper = pygame.Rect(mid - pw // 2, int(py), pw, ph)

        def draw_paper():
            pygame.draw.rect(surf, (255, 251, 240), paper, border_radius=10)
            pygame.draw.rect(surf, GOLD, paper.inflate(-24, -24), 3, border_radius=6)

        def draw_pocket():
            a, b, c, d = (left, top), (mid, top + 215), (right, top), (right, bottom)
            pygame.draw.polygon(surf, (238, 218, 186), [a, b, (left, bottom)])
            pygame.draw.polygon(surf, (238, 218, 186), [c, b, d])
            low = [(left, bottom), (mid, top + 185), (right, bottom)]
            pygame.draw.polygon(surf, (246, 230, 202), low)
            pygame.draw.aalines(surf, (190, 158, 122), False, low)
            pygame.draw.aalines(surf, (190, 158, 122), False, [a, b, c])

        if grow < .35:
            draw_paper()
            draw_pocket()
            if flap < .5:
                pygame.draw.polygon(surf, (232, 208, 172), [(left, top + 4), (right, top + 4), (mid, tip_y)])
        else:
            draw_pocket()
            draw_paper()

        self.link_rect = pygame.Rect(0, 0, 0, 0)
        if grow >= 1:
            def line(text, f, color, y):
                img = f.render(text, True, color)
                r = img.get_rect(center=(mid, paper.y + y))
                surf.blit(img, r)
                return r

            line("Merry Christmas", serif(62, italic=True), RED, 95)
            line("Under the tree there is one more present:", serif(27), INK, 185)
            line("a playlist, just for you.", serif(27), INK, 225)
            music_note(surf, mid - 16, paper.y + 320, 30, RED)
            f = mono(17)
            head, tail = LINK.split("?")
            self.link_rect = pygame.Rect(paper.x + 35, paper.y + 385, pw - 70, 90)
            hover = self.link_rect.collidepoint(mouse)
            pygame.draw.rect(surf, (255, 226, 232) if hover else (246, 238, 222), self.link_rect, border_radius=12)
            color = (200, 20, 80) if hover else (30, 90, 180)
            for text, y in ((head, 415), ("?" + tail, 447)):
                r = line(text, f, color, y)
                pygame.draw.line(surf, color, r.bottomleft, r.bottomright, 2)
            line("click the link to listen", serif(23, italic=True), (140, 110, 110), 520)

    def render(self, surf, t, mouse=(-1, -1)):
        surf.blit(self.bg, (0, 0))
        self.draw_star(surf, t)
        for x, y, c, ph in self.lights:
            k = .55 + .45 * math.sin(t * 2.6 + ph)
            if k > .5:
                surf.blit(self.glows[c], (x - 15, y - 15), special_flags=pygame.BLEND_ADD)
            pygame.draw.circle(surf, mix((90, 70, 60), self.light_cols[c], k), (int(x), int(y)), 4)
        for img, x, y, ph in self.flowers:
            sway = 2.5 * math.sin(t * 1.3 + ph)
            surf.blit(img, img.get_rect(center=(x + sway, y)))
        self.draw_gift(surf, t)
        for x, y, v, ph, flake in self.snow:
            surf.blit(flake, ((x + 22 * math.sin(t * .8 + ph)) % W, (y + v * t) % H))

        if self.state != "closed":
            age = t - self.since
            dim = ease((age - .7) / 1.0) if self.state == "gift_open" else 1.0
            self.veil.fill((8, 6, 20, int(150 * dim)))
            surf.blit(self.veil, (0, 0))
            if self.state == "gift_open":
                self.draw_envelope(surf, t)
            else:
                self.draw_letter(surf, t, mouse)


def main():
    pygame.init()
    scale = min(1.0, (pygame.display.Info().current_h - 90) / H)
    view = (int(W * scale), int(H * scale))
    screen = pygame.display.set_mode(view)
    pygame.display.set_caption("CHRISTMAS GARDEN  |  orchids & peonies")
    canvas = pygame.Surface((W, H))
    app, clock = App(), pygame.time.Clock()
    t, paused = 0.0, False
    while True:
        mx, my = pygame.mouse.get_pos()
        mouse = (mx / scale, my / scale)
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                pygame.quit()
                return
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                app.click((e.pos[0] / scale, e.pos[1] / scale), t)
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_SPACE:
                    paused = not paused
                elif e.key == pygame.K_r:
                    app.reset()
                elif e.key == pygame.K_s:
                    out = HERE / "outputs"
                    out.mkdir(exist_ok=True)
                    pygame.image.save(canvas, str(out / f"christmas_{t:06.2f}.png"))
        dt = clock.tick(FPS) / 1000
        if not paused:
            t += dt
        app.render(canvas, t, mouse)
        pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND if app.hotspot(mouse, t)
                                else pygame.SYSTEM_CURSOR_ARROW)
        screen.blit(pygame.transform.smoothscale(canvas, view) if scale < 1 else canvas, (0, 0))
        pygame.display.flip()


if __name__ == "__main__":
    main()
