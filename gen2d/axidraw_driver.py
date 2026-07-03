import math

MM_TO_IN = 1.0 / 25.4


def _rect_corners(cx, cy, w, h, angle):
    ca, sa = math.cos(angle), math.sin(angle)
    return [
        (cx + ca * sx - sa * sy, cy + sa * sx + ca * sy)
        for sx, sy in [(-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)]
    ]


class AxiDriver:
    def __init__(self, dry_run=True, paper_w=420, paper_h=297):
        self.dry_run = dry_run
        self.paper_w = paper_w
        self.paper_h = paper_h
        self._lines  = []   # (x1, y1, x2, y2) mm — for SVG output
        self._ad     = None

        if not dry_run:
            from pyaxidraw import axidraw
            ad = axidraw.AxiDraw()
            ad.interactive()
            ad.options.speed_pendown = 35
            ad.options.speed_penup   = 75
            ad.connect()
            ad.penup()
            self._ad = ad

    def _draw(self, x1, y1, x2, y2):
        self._lines.append((x1, y1, x2, y2))
        if self._ad:
            self._ad.penup()
            self._ad.moveto(x1 * MM_TO_IN, y1 * MM_TO_IN)
            self._ad.pendown()
            self._ad.lineto(x2 * MM_TO_IN, y2 * MM_TO_IN)

    def draw_segment(self, seg):
        """Draw one double-line road segment."""
        (x1, y1), (x2, y2), width, depth = seg
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy)
        if L < 0.01:
            return
        px, py = -dy / L * width / 2, dx / L * width / 2
        self._draw(x1 + px, y1 + py, x2 + px, y2 + py)
        self._draw(x1 - px, y1 - py, x2 - px, y2 - py)

    def draw_building(self, b):
        """Draw a small rotated rectangle."""
        cx, cy, w, h, rot = b
        # Clip to paper before drawing
        if not (4 < cx < self.paper_w - 4 and 4 < cy < self.paper_h - 4):
            return
        corners = _rect_corners(cx, cy, w, h, rot)
        for i in range(4):
            a = corners[i]
            b_ = corners[(i + 1) % 4]
            self._draw(a[0], a[1], b_[0], b_[1])

    def save_svg(self, path='gen2d_output.svg'):
        w, h = self.paper_w, self.paper_h
        parts = [
            '<?xml version="1.0" encoding="utf-8"?>',
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">',
            f'<rect width="{w}" height="{h}" fill="white"/>',
        ]
        for x1, y1, x2, y2 in self._lines:
            parts.append(
                f'<line x1="{x1:.3f}" y1="{y1:.3f}" '
                f'x2="{x2:.3f}" y2="{y2:.3f}" '
                f'stroke="black" stroke-width="0.3"/>'
            )
        parts.append('</svg>')
        with open(path, 'w') as f:
            f.write('\n'.join(parts))
        print(f'Saved {len(self._lines)} lines -> {path}')

    def close(self):
        if self._ad:
            try:
                self._ad.penup()
                self._ad.moveto(0, 0)
                self._ad.disconnect()
            except Exception:
                pass
