"""A tiny 3D character renderer: world points -> perspective -> depth-buffered text cells."""
import math

import pygame

W, H = 1080, 1120
CW, CH = 9, 14                      # one character cell
DIST, PIVOT_Y, SCREEN_Y, PITCH = 2200, 450, 485, .18


class Ascii3D:
    def __init__(self):
        self.font = pygame.font.SysFont("consolas,dejavusansmono,couriernew,monospace", 15, bold=True)
        self.cache = {}
        self.cells = {}
        self.yaw = 0.0

    def glyph(self, ch, col):
        col = tuple(max(0, min(255, int(c))) // 12 * 12 for c in col)
        key = (ch, col)
        if key not in self.cache:
            self.cache[key] = self.font.render(ch, True, col)
        return self.cache[key]

    def project(self, x, y, z):
        """World (y up, z toward the viewer) -> (screen x, screen y, depth)."""
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        x, z = x * c + z * s, z * c - x * s
        y -= PIVOT_Y
        y, z = y * math.cos(PITCH) - z * math.sin(PITCH), y * math.sin(PITCH) + z * math.cos(PITCH)
        k = DIST / (DIST - z)
        return W / 2 + x * k, SCREEN_Y - y * k, z

    def put(self, col, row, depth, ch, color):
        old = self.cells.get((col, row))
        if old is None or depth > old[0]:
            self.cells[col, row] = (depth, ch, color)

    def point(self, x, y, z, ch, color, shade=True):
        sx, sy, d = self.project(x, y, z)
        if shade:                                    # far side of the scene is darker
            k = max(.3, min(1.15, .75 + d / 800))
            color = (color[0] * k, color[1] * k, color[2] * k)
        self.put(int(sx // CW), int(sy // CH), d, ch, color)
        return sx, sy

    def flush(self, surf):
        surf.blits([(self.glyph(ch, col), (c * CW, r * CH))
                    for (c, r), (_, ch, col) in self.cells.items()], doreturn=False)
        self.cells.clear()
