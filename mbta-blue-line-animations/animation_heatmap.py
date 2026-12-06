"""
animation_heatmap.py
--------------------
Single responsibility: consume SubwayLine computed fields and produce
Animation B — Stop × Day Travel Time Heatmap, revealing one column per frame.

No data fetching, no aggregation happens here.
"""

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.image import AxesImage
import numpy as np

from data_acquistion import (
    get_blue_line_dataframe,
    get_blue_line_stops,
    BLUE_LINE_STOPS_HUMAN,
)
from model import SubwayLine

# ── Blizzard reference ─────────────────────────────────────────────────────────
BLIZZARD_START = 22   # 0-indexed column (Feb 23)
BLIZZARD_END   = 23   # 0-indexed column (Feb 24)


# ── Update function ────────────────────────────────────────────────────────────

def update(frame: int, full_data: np.ndarray,
           im: AxesImage, col_label: plt.Text, dates: list[str]) -> tuple:
    """
    Called once per frame.
    Reveals columns 0..frame of the heatmap; the rest stay NaN (transparent).
    Updates im in place via set_array() — never creates a new artist.
    """
    visible = full_data.copy()
    visible[:, frame + 1:] = np.nan          # mask future columns

    im.set_array(visible)
    col_label.set_text(f"Date: {dates[frame]}")

    return im, col_label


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

    pivot = model.travel_by_stop_and_day   # rows=stops (GTFS IDs), cols=dates
    dates = model.dates                    # list[str], sorted ISO strings
    # FIX: use human-readable labels for the y-axis instead of raw GTFS IDs
    stop_labels = model.stop_display_labels  # list[str], human names

    n_stops = len(stop_labels)
    n_days  = len(dates)

    # Full data array; NaN cells render as the "bad" colour (transparent with
    # set_bad in the colormap).
    full_data = pivot.values.astype(float)   # shape (n_stops, n_days)

    # Starting frame: all NaN
    initial_data = np.full_like(full_data, np.nan)

    # ── Figure / axes setup ───────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(14, 6))
    fig.patch.set_facecolor("#0d1117")
    ax.set_facecolor("#161b22")

    cmap = plt.get_cmap("plasma").copy()
    cmap.set_bad(color="#161b22")           # NaN → background colour

    im = ax.imshow(
        initial_data,
        aspect="auto",
        origin="upper",
        cmap=cmap,
        vmin=model.vmin,
        vmax=model.vmax,
        interpolation="nearest",
    )

    # Colour bar
    cbar = fig.colorbar(im, ax=ax, pad=0.01, fraction=0.03)
    cbar.set_label("Mean Travel Time (s)", color="#c9d1d9", fontsize=9)
    cbar.ax.yaxis.set_tick_params(color="#c9d1d9")
    plt.setp(cbar.ax.yaxis.get_ticklabels(), color="#c9d1d9", fontsize=8)

    # FIX: y-axis uses human-readable station names (not GTFS IDs)
    ax.set_yticks(range(n_stops))
    ax.set_yticklabels(stop_labels, fontsize=8, color="#c9d1d9")

    # x-axis: every 7th date label
    x_tick_positions = list(range(0, n_days, 7))
    ax.set_xticks(x_tick_positions)
    ax.set_xticklabels([dates[i][5:] for i in x_tick_positions],
                       rotation=30, ha="right", fontsize=8, color="#c9d1d9")

    ax.set_xlabel("Service Date (MM-DD)", color="#c9d1d9", labelpad=8)
    ax.set_ylabel("Station (West → East)", color="#c9d1d9", labelpad=8)
    ax.set_title(
        "MBTA Blue Line — Travel Time by Stop & Day\nFebruary 2026",
        color="#e6edf3", fontsize=13, pad=12,
    )

    for spine in ax.spines.values():
        spine.set_edgecolor("#30363d")
    ax.tick_params(colors="#c9d1d9")

    # Blizzard marker lines (vertical)
    for col in (BLIZZARD_START, BLIZZARD_END):
        ax.axvline(col, color="#ff7b72", linewidth=1.5, linestyle="--", alpha=0.7)
    ax.text(BLIZZARD_START + 0.15, 0.98, "❄ Blizzard",
            transform=ax.get_xaxis_transform(),
            color="#ff7b72", fontsize=7.5, va="top")

    # Day counter label
    col_label = ax.text(
        0.98, 0.97, "", transform=ax.transAxes,
        ha="right", va="top", fontsize=9, color="#e6edf3",
    )

    plt.tight_layout()

    # ── FuncAnimation ────────────────────────────────────────────────────────
    # FIX: blit=False for saving to GIF.
    # blit=True only redraws artists returned by update() — (im, col_label).
    # Static decorations such as axvline, the colorbar, title, and axis labels
    # are NOT returned and will be erased from every saved frame.  blit=False
    # redraws the entire figure per frame, ensuring all decorations are visible
    # in the output GIF.
    anim = FuncAnimation(
        fig,
        func=update,
        frames=n_days,
        fargs=(full_data, im, col_label, dates),
        interval=300,
        blit=False,       # FIX: was True — static artists disappeared in GIF
        repeat=False,
    )

    # ── Save ─────────────────────────────────────────────────────────────────
    output_path = "animation_heatmap.gif"
    print(f"Saving Animation B → {output_path}  ({n_days} frames) …")
    anim.save(output_path, writer=PillowWriter(fps=4))
    print("Done.")

    plt.show()


if __name__ == "__main__":
    main()