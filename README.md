# gen2d — real time sensor driven output for pen plotter (axidrawv3)

phase 1: A machine that listens to the local environment then draws the city it imagines.

city gen : Streets grow outward from the centre of an A3 page. A sharp sound — a clap, a word, a motor spike — causes a road to fork. Quiet, ambient sound lets it curve gently. Buildings appear along the kerbs as the city fills in, avoiding roads, clustering at junctions, respecting each other's footprints. The result is plotted on an AxiDraw pen plotter as a continuous sequence of pen strokes.

The aesthetic follows watabou's city generators: https://watabou.github.io/ organic double-line streets that radiate outward at irregular angles, irregular building polygons that fit the gap between kerbs, a hierarchy of boulevards down to alleyways. No grid. No repetition.

---

## How it works

Sound is read live from an ESP32 (KY-038 mic) or simulated if no hardware is connected. Each tick the signal is processed into two values:

- **spike** — how much the raw reading exceeds the smoothed envelope — triggers street forks
- **curve** — how quiet the environment is — steers roads into gentle organic curves

Street agents advance 2.5 mm per tick. At each step they may fork, wander, deflect off water, or simply extend. A two-phase tick ensures the road grid is fully populated before any building placement is attempted, so buildings never land on roads.

---

## Street hierarchy

| Depth | Width | Max length | Role |
|---|---|---|---|
| 0 | 4 mm | 195 mm | Trunk boulevard |
| 1 | 2.5 mm | 135 mm | Main street |
| 2 | 1.5 mm | 90 mm | Side street |
| 3 | 0.8 mm | 55 mm | Lane |
| 4 | 0.4 mm | 30 mm | Alley |

Streets are drawn as two parallel offset lines. Buildings are placed in the gap between kerb and obstacle; at junctions where the normal placement lands on a road, a tight block of 4–5 buildings is placed aligned to the road direction instead.

---

## Water

Two water modes interrupt street growth:

**Coast** — an organic half-plane with a waveline boundary (two sine frequencies). Streets that hit water stop; if they have travelled far enough they spawn a road running parallel to the waterfront.

**River** — a cubic Bézier curve from one edge of the page to another, rendered as a wide band. Streets deflect around it the same way.

---

## Repository layout

```
simulator.html              Standalone browser simulator — open directly, no server

gen2d/
  sensor_stream.py          ESP32 serial reader + simulated fallback
  city_brain.py             Sound → fork / curve event logic
  street_agent.py           Street growth, building placement, road grid, spatial hash
  axidraw_driver.py         AxiDraw pen plotter driver
  main.py                   CLI entry point

vis/
  index.html                Simulator (GitHub Pages version)
```

---

## Browser simulator

Open `simulator.html` directly in any browser — no server, no build step. Or visit the live version:

**[sui001.github.io/gen2d](https://sui001.github.io/gen2d)**

Controls:

| Control | Effect |
|---|---|
| Roads from centre | Number of seed streets (1–6) |
| Water | None / Coast / River |
| Building density | 0.1× to 3.0× — scales spacing and probability |
| Fork threshold | How loud a spike must be to fork a road |
| Quiet threshold | How quiet before maximum organic wandering |
| Draw speed | Replay rate during the Draw phase |

**Generate** runs the simulation. **Draw** replays all strokes in plotter order at adjustable speed, with a red cursor tracking pen position. **Reset** clears everything and re-rolls the water geometry.

---

## Hardware

| Component | Role |
|---|---|
| AxiDraw (any model) | Pen plotter |
| ESP32-S3 SuperMini | Sensor node |
| KY-038 microphone | Sound sensor |
| Paper | A3 (420 × 297 mm) |

Wire KY-038 to the ESP32-S3:
```
KY-038 VCC  →  3V3
KY-038 GND  →  GND
KY-038 AO   →  GPIO1   (ADC1_CH0 on S3 SuperMini)
```

Flash the companion sketch from [sui001/gen3d](https://github.com/sui001/gen3d) (`gen3d_ear_arduino/`) — it streams a float 0–1 over serial at 115200 baud.

---

## Setup

```bash
pip install -r requirements.txt
```

pyaxidraw also requires the AxiDraw CLI installed separately:
[axidraw.com/sw](https://axidraw.com/sw)

---

## Usage

```bash
# Simulate sound, no plotter
python gen2d/main.py --simulate --seeds 4

# Simulate, export SVG
python gen2d/main.py --simulate --output city.svg

# Live ESP32 mic on COM4, plot directly to AxiDraw
python gen2d/main.py --port COM4 --plot

# River water, high building density
python gen2d/main.py --simulate --water river --density 2.0
```

### All flags

| Flag | Default | Effect |
|---|---|---|
| `--port` | — | ESP32 serial port (e.g. `COM4`, `/dev/ttyUSB0`) |
| `--simulate` | off | Use simulated sensor instead of hardware |
| `--plot` | off | Send strokes to AxiDraw after generation |
| `--seeds` | 4 | Number of seed roads from centre |
| `--density` | 1.0 | Building density multiplier |
| `--water` | none | `none` / `coast` / `river` |
| `--fork-thresh` | 0.30 | Spike level that triggers a fork |
| `--quiet-thresh` | 0.12 | Smoothed level that defines "quiet" |
| `--output` | — | SVG export path |

---

## Relationship to gen3d

This project shares its sensor hardware and ESP32 sketches with [gen3d](https://github.com/sui001/gen3d), which applies the same sound-reactive logic to a 3D printer. The KY-038 mic streams the same 0–1 float protocol over serial; it can drive gen2d with no firmware changes.

gen3d grows physical objects upward through sound. gen2d grows cities outward across paper through sound. Same signal, different dimension.

---

## Project status

| Component | Status |
|---|---|
| Browser simulator | Working |
| Sensor stream (simulated) | Working |
| Sensor stream (ESP32 serial) | Written, lightly tested |
| Street growth + building placement | Working |
| AxiDraw driver | Written, needs hardware test |
| SVG export | Written |
| Coast + river water | Working |
| Building collision / road avoidance | Working |
