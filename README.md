# Slab Pulse Simulator

Interactive 3D replay of cyclic load tests on doweled jointed concrete airfield slabs (STRATA Lab, University of Alabama). Upload a load–LVDT data file and the page bends the two panels through the LVDT readings, plots the deflection histories, and draws load–deflection loops for any sensor.

**Live page:** https://YOUR-USERNAME.github.io/slab-pulse-simulator/

No data ships with this repository. Files you upload stay in your browser and are never sent to a server.

## What it does

- 3D slab with the loading head, 11–12 LVDTs and the doweled joint, deformed live from your data
- Load vs time and LVDT deflection vs time charts that follow playback
- Load–deflection loops for a chosen sensor (RB2 by default), two conditions side by side
- MP4 video export (1920 × 1080), transparent PNG-frame export, and PNG graph export

## Data file format

Tab- or comma-separated text with one header row. Columns are matched by name:

| Needed | Matched by |
|---|---|
| time (s) | contains `time` |
| cycle | starts with `cycle` |
| load (kip) | contains `load` |
| A1–A3, RB1, RB3 | `Right` + `A1`, `A2`, `A3`, `B1`, `B3` |
| RB2 (optional) | `Right` + `B2` |
| LB1–LB3, C1–C3 | `Left` + `B1`, `B2`, `B3`, `C1`, `C2`, `C3` |

Deflections in inches, 16 samples per load cycle. Signs are used as recorded and drawn with positive = down.

## Run locally

Open `index.html` in Chrome or Edge. Three.js and the video libraries load from jsDelivr, so you need an internet connection. MP4 export needs Chrome, Edge or Safari 16.4+.

## Author

Archana Kumari, STRATA Lab, Department of Civil, Construction, and Environmental Engineering, University of Alabama. Advisor: Dr. Armen Amirkhanian.
