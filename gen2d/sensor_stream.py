import threading
import time
import math
import random
import serial


def make_sensor(port, baud=115200):
    """Live ESP32 sound sensor. Returns (read_fn, close_fn).
    read_fn() -> (raw, smooth) both normalised to ~0-1."""
    s = serial.Serial(port, baud, timeout=0.5)
    s.dtr = False
    s.rts = False
    state = {'raw': 0.0, 'smooth': 0.0, 'peak': 0.01}
    running = [True]

    def _reader():
        while running[0]:
            try:
                val = abs(float(s.readline().decode(errors='replace').strip()))
                state['peak'] = max(state['peak'] * 0.9995, val + 1e-6)
                n = val / state['peak']
                state['raw'] = n
                state['smooth'] = 0.75 * state['smooth'] + 0.25 * n
            except Exception:
                pass

    threading.Thread(target=_reader, daemon=True).start()

    def read_fn():
        return state['raw'], state['smooth']

    def close_fn():
        running[0] = False
        try:
            s.close()
        except Exception:
            pass

    return read_fn, close_fn


def make_simulated_sensor(base=0.08, spike_prob=0.038):
    """Simulated sensor for --simulate / dry-run testing."""
    state = {'val': base, 'smooth': base, 'phase': 0.0}

    def read_fn():
        state['phase'] += 0.06
        drift = 0.04 * math.sin(state['phase'])
        raw = state['val']
        if random.random() < spike_prob:
            raw = random.uniform(0.5, 0.95)
        else:
            raw = max(0.0, min(1.0, raw + random.gauss(0, 0.03) + drift * 0.015))
            raw = raw * 0.92 + (base + drift) * 0.08
        state['val'] = raw
        state['smooth'] = 0.82 * state['smooth'] + 0.18 * raw
        time.sleep(0.012)
        return raw, state['smooth']

    return read_fn, lambda: None
