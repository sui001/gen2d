class CityBrain:
    """Maps raw + smoothed sensor values to events that drive city growth."""

    def __init__(self, fork_thresh=0.35, quiet_thresh=0.12):
        self.fork_thresh  = fork_thresh
        self.quiet_thresh = quiet_thresh
        self._prev_smooth = 0.0
        self._fork_holdoff = 0  # global cooldown between forks

    def process(self, raw, smooth):
        """Returns (events, spike, curve).

        events  : list of ('fork', intensity) tuples
        spike   : transient component (raw - smooth), clamped positive
        curve   : 0-1, how organic/wandering streets should be (1 = very quiet)
        """
        spike = max(0.0, raw - smooth)

        events = []
        self._fork_holdoff = max(0, self._fork_holdoff - 1)
        if spike > self.fork_thresh and self._fork_holdoff == 0:
            events.append(('fork', spike))
            self._fork_holdoff = 8

        # Curvature: high when smooth is very low (quiet room)
        curve = max(0.0, 1.0 - smooth / max(self.quiet_thresh, 1e-6))
        curve = min(1.0, curve)

        self._prev_smooth = smooth
        return events, spike, curve
