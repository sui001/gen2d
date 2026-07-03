import math
import random

PAPER_W, PAPER_H = 420.0, 297.0   # A3 landscape, mm
CENTER = (PAPER_W / 2, PAPER_H / 2)
MARGIN = 8.0

# Per-depth parameters (index = depth 0-4)
_WIDTHS      = [4.0, 2.5, 1.5, 0.8, 0.4]   # visual gap between double lines, mm
_MAX_LENGTHS = [195, 135, 90,  55,  30]     # max road length before dying, mm
_BLDG_SPACE  = [999,  16,  11,  7,   5]     # mm between building placements (999=none)
_BLDG_PROB   = [0.0,  0.5, 0.70, 0.80, 0.75]
_STEP        = 2.5   # mm advanced per tick


class StreetAgent:
    def __init__(self, pos, angle, depth=0):
        self.pos        = list(pos)
        self.angle      = float(angle)
        self.depth      = min(depth, 4)
        self.active     = True
        self.total_len  = 0.0
        self.since_bldg = random.uniform(0, _BLDG_SPACE[self.depth])
        self.width      = _WIDTHS[self.depth]
        self.max_len    = _MAX_LENGTHS[self.depth]
        # Longer cooldown at depth 0 so trunk roads establish before forking
        self._fork_cd   = 8

    def tick(self, smooth, events, curve):
        """Advance one step. Returns (segments, buildings, new_agents)."""
        if not self.active:
            return [], [], []

        x, y = self.pos
        if not (MARGIN < x < PAPER_W - MARGIN and MARGIN < y < PAPER_H - MARGIN):
            self.active = False
            return [], [], []
        if self.total_len >= self.max_len:
            self.active = False
            return [], [], []

        # Organic wandering: louder = straighter, quieter = more wander
        wander = curve * 0.22 * random.gauss(0, 1) + random.gauss(0, 0.018)
        self.angle += wander

        nx = x + math.cos(self.angle) * _STEP
        ny = y + math.sin(self.angle) * _STEP
        seg = (tuple(self.pos), (nx, ny), self.width, self.depth)

        self.pos        = [nx, ny]
        self.total_len  += _STEP
        self.since_bldg += _STEP
        self._fork_cd    = max(0, self._fork_cd - 1)

        new_agents = []
        for evt, intensity in events:
            if evt == 'fork' and self._fork_cd == 0 and self.depth < 4:
                direction = random.choice([-1, 1])
                fork_angle = self.angle + direction * (
                    math.pi / 3 + random.uniform(-0.3, 0.3)
                )
                new_agents.append(StreetAgent(tuple(self.pos), fork_angle, self.depth + 1))
                self._fork_cd = 20
                # Slight deflection of the parent road at a fork
                self.angle += random.uniform(-0.18, 0.18)

        new_bldgs = []
        spacing = _BLDG_SPACE[self.depth]
        if self.since_bldg >= spacing:
            self.since_bldg = 0.0
            if random.random() < _BLDG_PROB[self.depth]:
                new_bldgs = _place_buildings(self.pos, self.angle, self.width)

        return [seg], new_bldgs, new_agents


def _place_buildings(pos, angle, road_width):
    """Place 0-2 small rectangles perpendicular to the road."""
    perp = angle + math.pi / 2
    buildings = []
    for side in (-1, 1):
        if random.random() < 0.65:
            gap  = random.uniform(1.0, 2.2)
            dist = road_width / 2 + gap + random.uniform(1.5, 3.0)
            cx = pos[0] + math.cos(perp) * side * dist
            cy = pos[1] + math.sin(perp) * side * dist
            w   = random.uniform(3.0, 6.5)
            h   = random.uniform(3.2, 7.5)
            rot = angle + random.uniform(-0.10, 0.10)
            buildings.append((cx, cy, w, h, rot))
    return buildings
