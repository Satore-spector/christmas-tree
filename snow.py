"""Snow made of tiny swan dancers that settle into drifts around the tree."""
import math
import random

TAU = math.tau
CELL = 24                                   # size of one snowdrift column
# Four keyframes: wings high, wings spread, wings folding, arabesque
FRAMES = (("\\o/", "~V~", " | "),
          ("_o_", "~V~", "/ \\"),
          (" o ", "/V\\", " |>"),
          (" o/", "<V~", "_/ "))


class Snow:
    def __init__(self, count=55):
        self.rng = random.Random(12)
        self.pile = {}
        self.dancers = [self.spawn(self.rng.uniform(0, 1000)) for _ in range(count)]

    def spawn(self, y):
        a, r = self.rng.uniform(0, TAU), self.rng.uniform(70, 500)
        return [r * math.cos(a), y, r * math.sin(a), self.rng.uniform(35, 75), self.rng.uniform(0, 4)]

    def height(self, x, z):
        return self.pile.get((int(x // CELL), int(z // CELL)), 0)

    def land(self, x, z):
        """Add a mound, highest in the ring around the tree. The gift's spot stays clear."""
        r = math.hypot(x, z)
        limit = max(12, 75 - abs(r - 270) * .25)
        i, j = int(x // CELL), int(z // CELL)
        for di in range(-1, 2):
            for dj in range(-1, 2):
                cx, cz = (i + di + .5) * CELL, (j + dj + .5) * CELL
                if abs(cx) < 140 and cz > 340:
                    continue
                add = 3.0 if di == dj == 0 else 1.2
                self.pile[i + di, j + dj] = min(limit, self.pile.get((i + di, j + dj), 0) + add)

    def update(self, dt):
        for n, d in enumerate(self.dancers):
            d[1] -= d[3] * dt
            if d[1] <= self.height(d[0], d[2]):
                self.land(d[0], d[2])
                self.dancers[n] = self.spawn(self.rng.uniform(900, 1050))

    def draw(self, r, t):
        for (i, j), h in self.pile.items():
            x, z = (i + .5) * CELL, (j + .5) * CELL
            r.point(x, h, z, "@" if h > 45 else "&" if h > 25 else "%" if h > 10 else ":",
                    (215, 228, 255))
            for y in range(0, int(h) - 8, 12):
                r.point(x, y, z, ":", (150, 172, 220))
        for x, y, z, _, phase in self.dancers:
            sway = 14 * math.sin(t * 1.5 + phase * 2)
            sx, sy, depth = r.project(x + sway, y, z)
            col, row = int(sx // 9), int(sy // 14)
            for dy, line in enumerate(FRAMES[int(t * 4 + phase) % 4]):
                for dx, ch in enumerate(line):
                    if ch != " ":
                        r.put(col + dx - 1, row + dy - 2, depth, ch, (236, 242, 255))
