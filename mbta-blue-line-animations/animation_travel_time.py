"""
animation_travel_time.py
------------------------
Single responsibility: consume SubwayLine computed fields and produce
Animation A — Actual vs. Scheduled Travel Time, building day by day.

No data fetching, no aggregation happens here.
"""

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.lines import Line2D
import numpy as np

from data_acquistion import (
    get_blue_line_dataframe,
    get_blue_line_stops,
    BLUE_LINE_STOPS_HUMAN,
)
from model import SubwayLine

# ── Blizzard reference ─────────────────────────────────────────────────────────
# The February 2026 blizzard struck primarily on Feb 23–24.
BLIZZARD_START = 22   # 0-indexed day (Feb 23)
BLIZZARD_END   = 23   # 0-indexed day (Feb 24)


# ── Update function ────────────────────────────────────────────────────────────

def update(frame: int, dates, actual_vals, sched_vals,
           line_actual: Line2D, line_sched: Line2D,
           day_label: plt.Text) -> tuple:
    """
    Called once per frame.  Reveals data up to and including *frame*.
    Updates existing artist objects in place — never creates new ones.
    """
    x = list(range(frame + 1))

    line_actual.set_data(x, actual_vals[: frame + 1])
    line_sched.set_data(x,  sched_vals[: frame + 1])

    day_label.set_text(f"Service date: {dates[frame]}")

    return line_actual, line_sched, day_label


# ── Main ───────────────────────────────────────────────────────────────────────

def main() -> None:
    # ── Build model ──────────────────────────────────────────────────────────
    df = get_blue_line_dataframe()
    model = SubwayLine(
        route_name="Blue Line",
        route_id="Blue",
        df=df,
        stops_ordered=get_blue_line_stops(),
        stop_labels=BLUE_LINE_STOPS_HUMAN,
    )

    dates = model.dates          # list[str], sorted
    n = len(dates)
    x_ticks = list(range(n))

    # Pull daily averages; use NaN when a date has no data
    actual_vals = [model.daily_avg_travel.get(d, np.nan) for d in dates]
    sched_vals  = [model.daily_avg_scheduled.get(d, np.nan) for d in dates]

    # ── Figure / axes setup (done once, before animation) ────────────────────
    fig, ax = plt.subplots(figsize=(12, 5))
    fig.patch.set_facecolor("#0d1117")
    ax.set_facecolor("#161b22")

    for spine in ax.spines.values():
        spine.set_edgecolor("#30363d")
    ax.tick_params(colors="#c9d1d9")
    ax.xaxis.label.set_color("#c9d1d9")
    ax.yaxis.label.set_color("#c9d1d9")

    # Blizzard shaded region
    ax.axvspan(BLIZZARD_START - 0.5, BLIZZARD_END + 0.5,
               color="#ff7b72", alpha=0.15, zorder=0)
    ax.axvline(BLIZZARD_START, color="#ff7b72", linewidth=1, linestyle="--",
               alpha=0.6, zorder=1)
    ax.text(BLIZZARD_START + 0.1, 0.98, "❄ Blizzard",
            transform=ax.get_xaxis_transform(),
            color="#ff7b72", fontsize=8, va="top")

    # Determine y-axis range from full dataset
    all_vals = [v for v in actual_vals + sched_vals if not np.isnan(v)]
    y_pad = (max(all_vals) - min(all_vals)) * 0.15
    ax.set_ylim(min(all_vals) - y_pad, max(all_vals) + y_pad)
    ax.set_xlim(-0.5, n - 0.5)

    # x-axis: show every 7th date label so they don't overlap
    ax.set_xticks(x_ticks[::7])
    ax.set_xticklabels([dates[i][5:] for i in x_ticks[::7]],
                       rotation=30, ha="right", fontsize=8)

    ax.set_xlabel("Service Date (MM-DD)", labelpad=8)
    ax.set_ylabel("Mean Trip Travel Time (seconds)", labelpad=8)
    ax.set_title(
        "MBTA Blue Line — Actual vs. Scheduled Travel Time\nFebruary 2026",
        color="#e6edf3", fontsize=13, pad=12,
    )
    ax.grid(color="#21262d", linewidth=0.7)

    # Create artist objects once — update() will call set_data() on them
    (line_actual,) = ax.plot([], [], color="#58a6ff", linewidth=2.2,
                             label="Actual", zorder=3)
    (line_sched,)  = ax.plot([], [], color="#3fb950", linewidth=2.2,
                             linestyle="--", label="Scheduled", zorder=3)

    day_label = ax.text(
        0.98, 0.95, "", transform=ax.transAxes,
        ha="right", va="top", fontsize=9, color="#e6edf3",
    )

    legend_patches = [
        mpatches.Patch(color="#58a6ff", label="Actual"),
        mpatches.Patch(color="#3fb950", label="Scheduled"),
        mpatches.Patch(color="#ff7b72", alpha=0.4, label="Blizzard period"),
    ]
    ax.legend(handles=legend_patches, loc="upper left",
              facecolor="#161b22", edgecolor="#30363d", labelcolor="#c9d1d9",
              fontsize=8)

    plt.tight_layout()

    # ── FuncAnimation ────────────────────────────────────────────────────────
    anim = FuncAnimation(
        fig,
        func=update,
        frames=n,
        fargs=(dates, actual_vals, sched_vals, line_actual, line_sched, day_label),
        interval=300,     # ms per frame  (~3.3 fps)
        blit=False,       # FIX: was True — static artists disappeared in GIF
        repeat=False,
    )

    # ── Save ─────────────────────────────────────────────────────────────────
    output_path = "animation_travel_time.gif"
    print(f"Saving Animation A → {output_path}  ({n} frames) …")
    anim.save(output_path, writer=PillowWriter(fps=4))
    print("Done.")

    plt.show()


if __name__ == "__main__":
    main()