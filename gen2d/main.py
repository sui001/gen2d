import argparse
import math
import random
import time

from sensor_stream import make_sensor, make_simulated_sensor
from city_brain    import CityBrain
from street_agent  import StreetAgent, CENTER, PAPER_W, PAPER_H
from axidraw_driver import AxiDriver

import sys
SOUND_PORT = "COM4" if sys.platform == "win32" else "/dev/ttyACM0"

DEFAULTS = dict(
    n_seeds         = 5,
    duration        = 0,      # seconds; 0 = run until all agents die or Ctrl-C
    fork_threshold  = 0.35,
    quiet_threshold = 0.12,
    max_agents      = 40,
    output          = 'gen2d_output.svg',
)


def run(p=None, dry_run=True, sensor_fn=None, close_fn=None):
    if p is None:
        p = DEFAULTS.copy()

    driver = AxiDriver(dry_run=dry_run, paper_w=int(PAPER_W), paper_h=int(PAPER_H))
    brain  = CityBrain(
        fork_thresh  = p['fork_threshold'],
        quiet_thresh = p['quiet_threshold'],
    )

    # Seed trunk roads from centre, evenly distributed + slight random offset
    n = p['n_seeds']
    agents = []
    for i in range(n):
        angle = 2 * math.pi * i / n + random.uniform(-0.15, 0.15)
        agents.append(StreetAgent(CENTER, angle, depth=0))

    t_start    = time.time()
    duration   = p['duration']
    max_agents = p['max_agents']
    tick       = 0

    try:
        while agents:
            if duration > 0 and (time.time() - t_start) > duration:
                break

            raw, smooth = sensor_fn()
            events, spike, curve = brain.process(raw, smooth)

            new_agents = []
            for agent in agents:
                segs, bldgs, spawned = agent.tick(smooth, events, curve)
                for s in segs:
                    driver.draw_segment(s)
                for b in bldgs:
                    driver.draw_building(b)
                new_agents.extend(spawned)

            agents = [a for a in agents if a.active] + new_agents

            # Keep agent count bounded; prefer shallower roads when pruning
            if len(agents) > max_agents:
                agents = sorted(agents, key=lambda a: a.depth)[:max_agents]

            tick += 1
            if tick % 25 == 0:
                elapsed = time.time() - t_start
                forks = sum(1 for e in events if e[0] == 'fork')
                print(
                    f'tick={tick:5d}  t={elapsed:5.1f}s  agents={len(agents):2d}  '
                    f'raw={raw:.3f}  smooth={smooth:.3f}  '
                    f'spike={spike:.3f}  curve={curve:.2f}  forks={forks}'
                )

    except KeyboardInterrupt:
        print('\nStopped.')

    finally:
        print(f'\nDone. {tick} ticks, {len(driver._lines)} line segments.')
        if dry_run:
            driver.save_svg(p['output'])
        driver.close()
        if close_fn:
            close_fn()


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='gen2d: sensor-driven city plotter')
    ap.add_argument('--dry-run',  action='store_true',
                    help='output SVG only, do not connect to AxiDraw')
    ap.add_argument('--simulate', action='store_true',
                    help='use simulated sensor (implies --dry-run)')
    ap.add_argument('--port',     default=SOUND_PORT,
                    help='serial port for ESP32 sound sensor')
    ap.add_argument('--seeds',    type=int,   default=DEFAULTS['n_seeds'],
                    help='number of trunk roads from centre')
    ap.add_argument('--duration', type=int,   default=DEFAULTS['duration'],
                    help='max run time in seconds (0 = unlimited)')
    ap.add_argument('--fork',     type=float, default=DEFAULTS['fork_threshold'],
                    help='spike level that triggers a street fork (0-1)')
    ap.add_argument('--quiet',    type=float, default=DEFAULTS['quiet_threshold'],
                    help='smooth level below which roads wander organically (0-1)')
    ap.add_argument('--output',   default=DEFAULTS['output'],
                    help='output SVG path')
    args = ap.parse_args()

    p = DEFAULTS.copy()
    p['n_seeds']         = args.seeds
    p['duration']        = args.duration
    p['fork_threshold']  = args.fork
    p['quiet_threshold'] = args.quiet
    p['output']          = args.output

    if args.simulate:
        sfn, cfn = make_simulated_sensor()
        dry = True
    else:
        sfn, cfn = make_sensor(args.port)
        dry = args.dry_run

    run(p=p, dry_run=dry, sensor_fn=sfn, close_fn=cfn)
