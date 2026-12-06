
# HW5 — Animating the T

**Line:** MBTA Blue Line (Wonderland → Bowdoin)  
**Period:** February 2026 (28 service days)

---

## Setup

Install dependencies:

```bash
pip install pandas pyarrow requests pydantic matplotlib
```

For saving `.mp4` files, install ffmpeg:

```bash
conda install -c conda-forge ffmpeg
```

All five source files must be in the same directory:

```
acquire.py   model.py   animate_a.py   animate_b.py
```

---

## Running the Animations

### Animation A — Actual vs. Scheduled Travel Time

```bash
python animate_a.py
```

Builds a dual line chart day by day across February 2026. The blue line tracks
actual mean trip travel time and the green dashed line tracks scheduled travel
time. The blizzard window (Feb 23–24) is marked with a red shaded region.
Saves `mbta_blue_animation_a.mp4` in the current directory.

### Animation B — Stop × Day Heatmap

```bash
python animate_b.py
```

Reveals a heatmap one column at a time, one day per frame. Rows are Blue Line
stations in geographic order west to east (Wonderland → Bowdoin). Color encodes
mean travel time in seconds using the plasma colormap. The color scale is fixed
from the full dataset so it stays consistent across all frames.
Saves `mbta_blue_animation_b.mp4` in the current directory.

---

## Data

Raw data is fetched from the MBTA LAMP API on first run and cached locally as
`blue_line_feb2026.parquet`. Subsequent runs load from cache instantly. Delete
the `.parquet` file if you need to re-fetch fresh data.
