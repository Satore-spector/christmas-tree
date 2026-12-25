"""CHRISTMAS GARDEN - a rotating 3D ASCII Christmas tree with orchids, peonies, swan-dancer snow and a gift.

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

from ascii3d import Ascii3D
from snow import Snow

W, H = 1080, 1120
FPS = 30
TAU = math.tau
LINK = "https://open.spotify.com/playlist/06caQBAGs3Ac8bXVcEEdMQ?si=9bfa310b0e854c7d"
HERE = Path(__file__).resolve().parent

CREAM = (250, 240, 220)
GOLD = (255, 205, 100)
RED = (176, 30, 58)
INK = (62, 36, 48)

ENV_W, ENV_H = 640, 420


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


# ------------------------------------------------------------------ 3D models
def radius_at(y):
    """Tree radius at world height y: five scalloped tiers."""
    u = clamp((875 - y) / 765)
    tier = (u * 5) % 1 if u < 1 else 1
    return (22 + 390 * u) * (.72 + .28 * tier)


def build_tree(rng):
    pts = []                                             # (x, y, z, char, colour)
    for _ in range(3600):
        y = 110 + 765 * (1 - math.sqrt(rng.random()))
        a, depth = rng.uniform(0, TAU), rng.uniform(.62, 1.0)
        r = radius_at(y) * depth
        col = mix((14, 70, 46), (130, 220, 135), (depth - .6) * 2 + rng.uniform(-.25, .25))
        pts.append((r * math.cos(a), y - 18 * depth ** 2, r * math.sin(a), rng.choice("/\\*^yA|"), col))
    for y in range(0, 120, 9):                           # trunk
        for i in range(18):
            a = i * TAU / 18
            pts.append((32 * math.cos(a), y, 32 * math.sin(a), "|" if i % 2 else "H", (150, 98, 66)))
    return pts


def make_flower(kind, a, y, size, inner, outer):
    """A cupped 3D blossom facing out of the tree at angle a."""
    nx, nz = math.cos(a), math.sin(a)
    base = radius_at(y) + 8
    pts = []

    def add(u, v, out, ch, col):                         # u sideways, v up, out along the normal
        d = base + out
        pts.append((nx * d - nz * u, y + v, nz * d + nx * u, ch, col))

    if kind == "P":
        for ring, (n, ch) in enumerate(((22, "@"), (16, "&"), (11, "@"), (6, "*"))):
            r = size * (1 - ring * .25)
            for i in range(n):
                q = i * TAU / n + ring
                add(r * math.cos(q), r * math.sin(q), ring * 9, ch, mix(outer, inner, ring / 3))
    else:
        for deg, length in ((90, 1.0), (-38, .95), (218, .95), (6, 1.15), (174, 1.15)):
            q = math.radians(deg)
            for k in (.35, .65, 1.0):
                for side in (-.2, 0, .2):
                    add(size * length * k * math.cos(q + side), size * length * k * math.sin(q + side),
                        14 * k, "0" if k == 1 else "O", mix(outer, inner, k))
        for k in (.2, .45, .7):                          # lip
            add(0, -size * k, 18, "V", outer)
        add(0, 0, 22, "$", GOLD)
    return pts


def build_flowers(rng):
    peony = (((255, 214, 226), (226, 72, 128)), ((255, 250, 244), (232, 170, 190)),
             ((255, 204, 170), (220, 76, 84)))
    orchid = (((255, 252, 255), (196, 40, 150)), ((226, 176, 250), (128, 36, 160)),
              ((255, 190, 224), (170, 20, 100)))
    pts = []
    for i in range(30):                                  # golden-angle spiral covers every side
        y = 835 - 660 * ((i + .5) / 30) ** .75
        kind = "PO"[i % 2]
        cols = (peony if kind == "P" else orchid)[rng.randrange(3)]
        pts += make_flower(kind, i * 2.39996, y, 24 + 22 * (875 - y) / 700, *cols)
    return pts


def build_lights(rng):
    pts = []
    for i in range(190):                                 # one spiral string of fairy lights
        u = i / 189
        y, a = 830 - 660 * u, u * TAU * 6
        r = radius_at(y) + 12
        pts.append((r * math.cos(a), y, r * math.sin(a), rng.randrange(3), rng.uniform(0, TAU)))
    return pts


def ascii_image(img, cols=22, rows=11):
    """Turn a picture into coloured characters."""
    small = pygame.transform.smoothscale(img, (cols, rows))
    out = []
    for j in range(rows):
        for i in range(cols):
            r, g, b, a = small.get_at((i, j))
            if a > 100:
                out.append((i - cols / 2, j - rows / 2, "@%#*+=:."[min(7, (r + g + b) // 96)],
                            (max(r, 70), max(g, 70), max(b, 90))))
    return out


class App:
    def __init__(self):
        rng = random.Random(25)
        self.r = Ascii3D()
        self.snow = Snow()
        self.tree = build_tree(rng) + build_flowers(rng)
        self.lights = build_lights(rng)
        self.stars = [(rng.randrange(W), rng.randrange(820), rng.choice("..'+"), rng.uniform(0, TAU))
                      for _ in range(140)]
        self.sticker = ascii_image(make_sticker())
        self.fonts = {}
        self.veil = pygame.Surface((W, H), pygame.SRCALPHA)
        self.link_rect = pygame.Rect(0, 0, 0, 0)
        self.gift_rect = pygame.Rect(0, 0, 0, 0)
        self.env_rect = pygame.Rect(0, 0, 0, 0)
        self.last_t = 0.0
        self.reset()

    def reset(self):
        self.state = "closed"            # closed -> gift_open -> letter_open
        self.since = 0.0

    # ------------------------------------------------------------ input
    def hotspot(self, pos, t):
        """What is clickable under `pos` right now: 'gift', 'envelope', 'link' or None."""
        age = t - self.since
        if self.state == "closed" and self.gift_rect.collidepoint(pos):
            return "gift"
        if self.state == "gift_open" and age > 1.8 and self.env_rect.collidepoint(pos):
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

    # ------------------------------------------------------------ scene
    def text(self, surf, s, center, color, size=18):
        if size not in self.fonts:
            self.fonts[size] = mono(size)
        img = self.fonts[size].render(s, True, color)
        rect = img.get_rect(center=center)
        surf.blit(img, rect)
        return rect

    def draw_star(self, t):
        spin, pulse = t * 1.4, 1 + .08 * math.sin(t * 3)
        for i in range(10):
            a0, a1 = math.pi / 2 + i * math.pi / 5, math.pi / 2 + (i + 1) * math.pi / 5
            r0, r1 = (58, 24) if i % 2 == 0 else (24, 58)
            for k in range(7):
                u = k / 7
                x = r0 * math.cos(a0) * (1 - u) + r1 * math.cos(a1) * u
                y = r0 * math.sin(a0) * (1 - u) + r1 * math.sin(a1) * u
                self.r.point(x * pulse * math.cos(spin), 915 + y * pulse, x * pulse * math.sin(spin),
                             "*", GOLD, False)
        self.r.point(0, 915, 0, "@", (255, 248, 210), False)

    def draw_gift(self, t):
        opened = 0.0 if self.state == "closed" else ease((t - self.since) / .9)
        shake = 5 * math.sin(t * 28) if self.state == "closed" and t % 3 < .6 else 0
        seen = []

        def p(x, y, z, ch, col):
            seen.append(self.r.point(x + shake, y, z + 450, ch, col, False))

        xs, zs = range(-85, 86, 10), range(-60, 61, 12)
        for y in range(6, 100, 13):
            for x in xs:
                band = abs(x) < 18
                for z, k in ((60, 1.0), (-60, .5)):
                    p(x, y, z, "#" if band else "%", mix((0, 0, 0), GOLD if band else (212, 44, 72), k))
            for z in zs:
                for x in (-86, 86):
                    p(x, y, z, "=", (132, 20, 46))
        c, s = math.cos(opened * 2.0), math.sin(opened * 2.0)
        for x in range(-95, 96, 9):                      # lid swings on its back edge
            for d in range(0, 141, 14):
                band = abs(x) < 18 or 56 <= d <= 84
                p(x, 108 + d * s, -70 + d * c, "#" if band else "=", GOLD if band else (232, 62, 90))
        for i in range(40):                              # bow
            q = i * TAU / 40
            x, y = 62 * math.sin(q), 34 * abs(math.sin(q * 2))
            p(x, 108 + 70 * s + y * c, 70 * c - 70 - y * s, "&", (255, 222, 130))
        left, top = min(a for a, _ in seen), min(b for _, b in seen)
        self.gift_rect = pygame.Rect(left, top, max(a for a, _ in seen) - left + 9,
                                     max(b for _, b in seen) - top + 14)

    def draw_scene(self, surf, t):
        r = self.r
        r.yaw = .22 * math.sin(t * .4)                   # the camera drifts around the scene
        surf.fill((9, 10, 30))
        for x, y, ch, ph in self.stars:
            k = .6 + .4 * math.sin(t * 2 + ph)
            surf.blit(r.glyph(ch, (200 * k, 205 * k, 255 * k)), (x + r.yaw * 60, y))
        for radius in range(60, 541, 30):                # snowy ground
            for i in range(radius // 6):
                a = i * TAU / (radius // 6) + radius
                r.point(radius * math.cos(a), -4, radius * math.sin(a), "~" if i % 3 else ".",
                        (130, 150, 200))
        spin = t * .35
        c, s = math.cos(spin), math.sin(spin)
        for x, y, z, ch, col in self.tree:
            r.point(x * c - z * s, y, x * s + z * c, ch, col)
        cols = ((255, 190, 80), (255, 90, 120), (120, 200, 255))
        for x, y, z, ci, ph in self.lights:
            k = .55 + .45 * math.sin(t * 2.6 + ph)
            r.point(x * c - z * s, y, x * s + z * c, "O" if k > .5 else "o",
                    mix((90, 70, 60), cols[ci], k))
        self.draw_star(t)
        self.draw_gift(t)
        self.snow.draw(r, t)
        r.flush(surf)
        if self.state == "closed":
            k = .75 + .25 * math.sin(t * 3)
            self.text(surf, "<-- click the gift", (810, self.gift_rect.centery), mix((0, 0, 0), CREAM, k), 22)

    # ------------------------------------------------------------ 3D cards
    def card(self, surf, center, w, h, yaw, pitch, scale, fill, edge):
        """Draw a tilted ASCII sheet; returns a function mapping card (u, v, lift) to the screen."""
        def at(u, v, lift=0):
            x, z = u * math.cos(yaw) - lift * math.sin(yaw), u * math.sin(yaw) + lift * math.cos(yaw)
            y, z = v * math.cos(pitch) - z * math.sin(pitch), v * math.sin(pitch) + z * math.cos(pitch)
            k = scale * 1400 / (1400 - z)
            return center[0] + x * k, center[1] + y * k

        hw, hh = w / 2, h / 2
        corners = [at(-hw, -hh), at(hw, -hh), at(hw, hh), at(-hw, hh)]
        pygame.draw.polygon(surf, fill, corners)
        for depth in (-14, 0):                           # two edges give the sheet thickness
            col = mix(edge, (0, 0, 0), .45 if depth else 0)
            for u in range(int(-hw), int(hw) + 1, 10):
                for v in (-hh, hh):
                    surf.blit(self.r.glyph("=", col), self.r.glyph("=", col).get_rect(center=at(u, v, depth)))
            for v in range(int(-hh), int(hh) + 1, 14):
                for u in (-hw, hw):
                    surf.blit(self.r.glyph("|", col), self.r.glyph("|", col).get_rect(center=at(u, v, depth)))
        return at

    def write(self, surf, at, s, v, color, size=18):
        """Print a line across a card one character at a time so it follows the tilt."""
        step = size * .6
        rects = [self.text(surf, ch, at((i - (len(s) - 1) / 2) * step, v), color, size)
                 for i, ch in enumerate(s)]
        return rects[0].unionall(rects)

    def line3d(self, surf, at, a, b, ch, color, lift=0):
        n = int(math.dist(a, b) / 11) + 1
        g = self.r.glyph(ch, color)
        for i in range(n + 1):
            u = i / n
            surf.blit(g, g.get_rect(center=at(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, lift)))

    def draw_envelope(self, surf, t):
        self.env_rect = pygame.Rect(0, 0, 0, 0)
        rise = ease((t - self.since - .5) / 1.3)
        if rise <= 0:
            return
        x, y = 540, 960 - 310 * rise + 7 * math.sin(t * 2) * rise
        scale = .18 + .82 * rise
        yaw = (1 - rise) * TAU + .22 * math.sin(t * 1.1)  # spins once on the way up
        at = self.card(surf, (x, y), ENV_W, ENV_H, yaw, .1 * math.sin(t * .8), scale,
                       (74, 56, 56), (222, 62, 82))
        if math.cos(yaw) > 0:
            for a in ((-320, 210), (320, 210)):
                self.line3d(surf, at, a, (0, -20), ".", (222, 196, 160))
            for i, j, ch, col in self.sticker:
                g = self.r.glyph(ch, col)
                surf.blit(g, g.get_rect(center=at(i * 9 * 1.05, -40 + j * 15 * 1.05, 24)))
            self.write(surf, at, "A letter for you", 150, CREAM, 30)
        self.env_rect = pygame.Rect(x - ENV_W // 2, y - ENV_H // 2, ENV_W, ENV_H)
        if rise >= 1:
            for i in range(6):                           # music notes orbit the envelope
                q = t * .9 + i * TAU / 6
                self.text(surf, "d" if i % 2 else "J",
                          (540 + 390 * math.cos(q), y - 60 * math.sin(q) - 40),
                          GOLD if math.sin(q) < 0 else (150, 110, 60), int(30 - 8 * math.sin(q)))
            self.text(surf, "click the envelope to open it", (540, 910), CREAM, 22)

    def draw_letter(self, surf, t, mouse):
        age = t - self.since
        flap, slide, grow = ease(age / .6), ease((age - .6) / .7), ease((age - 1.3) / .7)
        yaw = .06 * math.sin(t * .9)
        center = (540, 650 + 150 * slide)

        def envelope():
            at = self.card(surf, center, ENV_W, ENV_H, yaw, 0, 1, (94, 72, 66), (222, 196, 160))
            for a in ((-320, 210), (320, 210)):
                self.line3d(surf, at, a, (0, -20), ".", (222, 196, 160))
            tip = (0, -210 + 200 * math.cos(flap * math.pi))      # flap folds back in 3D
            for a in ((-320, -210), (320, -210)):
                self.line3d(surf, at, a, tip, "*", (246, 230, 202), 90 * math.sin(flap * math.pi))

        def paper():
            py = (650 - 330 * slide) * (1 - grow) + 590 * grow
            return self.card(surf, (540, py), 560 + 180 * grow, 360 + 240 * grow,
                             yaw, .05 * math.sin(t * .7) + .7 * math.sin(math.pi * grow), 1,
                             (255, 251, 240), (196, 146, 50))

        self.link_rect = pygame.Rect(0, 0, 0, 0)
        if grow < .35:
            paper()
            envelope()
            return
        envelope()
        at = paper()
        if grow < 1:
            return
        self.write(surf, at, "Merry Christmas", -205, RED, 46)
        self.write(surf, at, "Under the tree there is one more present:", -115, INK, 22)
        self.write(surf, at, "a playlist, just for you.", -75, INK, 22)
        self.write(surf, at, "d  J  d", -5, RED, 34)
        head, tail = LINK.split("?")
        a = self.write(surf, at, head, 100, (30, 90, 180), 16)
        b = self.write(surf, at, "?" + tail, 132, (30, 90, 180), 16)
        self.link_rect = a.union(b).inflate(20, 20)
        hover = self.link_rect.collidepoint(mouse)
        pygame.draw.rect(surf, (200, 20, 80) if hover else (30, 90, 180), self.link_rect, 2, border_radius=8)
        self.write(surf, at, "click the link to listen", 215, (140, 110, 110), 20)

    def render(self, surf, t, mouse=(-1, -1)):
        self.snow.update(max(0.0, t - self.last_t))      # t stands still while paused
        self.last_t = t
        self.draw_scene(surf, t)
        if self.state != "closed":
            age = t - self.since
            dim = ease((age - .7) / 1.0) if self.state == "gift_open" else 1.0
            self.veil.fill((8, 6, 20, int(170 * dim)))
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
