"""
data_acquisition.py
-------------------
Single responsibility: retrieve raw LAMP data from performancedata.mbta.com,
clean it, and return an analysis-ready DataFrame.

No plotting, no Pydantic modeling -- only data access and cleaning.

Required packages:
    pip install pandas pyarrow requests
    (fsspec is NOT required -- we use requests+BytesIO to avoid pyarrow URL issues)
"""

import io
import pandas as pd
from pathlib import Path
from datetime import date, timedelta

# ── Dependency check ───────────────────────────────────────────────────────────

def _check_dependencies() -> None:
    """Fail fast with a clear message if a required package is missing."""
    missing = []
    for pkg in ("pyarrow", "requests"):
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)
    if missing:
        raise ImportError(
            f"Missing required package(s): {', '.join(missing)}\n"
            f"Fix:  pip install {' '.join(missing)}"
        )

_check_dependencies()

import requests  # noqa: E402  (import after dependency check)

# ── Constants ──────────────────────────────────────────────────────────────────

LAMP_BASE_URL  = "https://performancedata.mbta.com"
LAMP_INDEX_URL = (
    "https://performancedata.mbta.com"
    "/lamp/subway-on-time-performance-v1/index.csv"
)
CACHE_PATH = Path("blue_line_feb2026.parquet")

# LAMP stores parent_station as GTFS place IDs (e.g. "place-wondl"),
# NOT human-readable names.  BLUE_LINE_STOPS_GTFS is used for pivot reindexing;
# BLUE_LINE_STOPS_HUMAN is used for axis labels.
# Geographic order: Wonderland (west) -> Bowdoin (east/downtown).
BLUE_LINE_STOPS_GTFS: list[str] = [
    "place-wondl",   # Wonderland
    "place-rbmnl",   # Revere Beach
    "place-bmmnl",   # Beachmont
    "place-sdmnl",   # Suffolk Downs
    "place-orhte",   # Orient Heights
    "place-wimnl",   # Wood Island
    "place-aport",   # Airport
    "place-mvbcl",   # Maverick
    "place-aqucl",   # Aquarium
    "place-state",   # State
    "place-gover",   # Government Center
    "place-bomnl",   # Bowdoin
]

BLUE_LINE_STOPS_HUMAN: list[str] = [
    "Wonderland",
    "Revere Beach",
    "Beachmont",
    "Suffolk Downs",
    "Orient Heights",
    "Wood Island",
    "Airport",
    "Maverick",
    "Aquarium",
    "State",
    "Government Center",
    "Bowdoin",
]

STOP_ID_TO_NAME: dict[str, str] = dict(
    zip(BLUE_LINE_STOPS_GTFS, BLUE_LINE_STOPS_HUMAN)
)


# ── Low-level HTTP helpers ─────────────────────────────────────────────────────

def _fetch_parquet(url: str) -> pd.DataFrame:
    """
    Download a Parquet file over HTTPS and parse it from memory.

    We deliberately avoid pd.read_parquet(url) here.  When pyarrow handles
    an https:// URL it routes through fsspec, which fails on many Windows
    setups (proxy errors, missing aiohttp, etc.).  Downloading the raw bytes
    with requests first and then handing a BytesIO buffer to pd.read_parquet
    is portable across every platform and Python version.
    """
    resp = requests.get(url, timeout=120)
    resp.raise_for_status()          # raises HTTPError for 4xx / 5xx
    return pd.read_parquet(io.BytesIO(resp.content))


def _fetch_index() -> dict[str, str]:
    """
    Download the LAMP index CSV via requests and return a mapping of
    ISO date string -> full Parquet URL.

    If the index is unreachable or malformed we return an empty dict and
    fall back to directly-constructed URLs in the caller.
    """
    print(f"[index] Fetching {LAMP_INDEX_URL} ...")
    try:
        resp = requests.get(LAMP_INDEX_URL, timeout=30)
        resp.raise_for_status()
    except Exception as exc:
        print(f"[index] WARNING: could not load index ({exc}).\n"
              "        Will construct URLs directly for all 28 days.")
        return {}

    index_df = pd.read_csv(io.StringIO(resp.text))

    # Find whichever column holds paths ending in ".parquet"
    path_col = next(
        (c for c in index_df.columns
         if index_df[c].astype(str).str.endswith(".parquet").any()),
        None,
    )
    if path_col is None:
        print(f"[index] WARNING: no parquet path column found "
              f"(columns: {list(index_df.columns)}).\n"
              "        Will construct URLs directly for all 28 days.")
        return {}

    date_to_url: dict[str, str] = {}
    for p in index_df[path_col].dropna().astype(str):
        iso_date = p.split("/")[-1][:10]          # YYYY-MM-DD
        full_url = f"{LAMP_BASE_URL}/{p}" if not p.startswith("http") else p
        date_to_url[iso_date] = full_url

    print(f"[index] {len(date_to_url)} dates indexed.")
    return date_to_url


def _direct_url(d: date) -> str:
    """
    Construct the canonical LAMP Parquet URL for a service date without
    consulting the index.  Useful when the index lags or is unreachable.

    LAMP naming convention:
        .../YYYY/MM/DD/YYYY-MM-DD-subway-on-time-performance-v1.parquet
    """
    return (
        f"{LAMP_BASE_URL}/lamp/subway-on-time-performance-v1"
        f"/{d.year}/{d.month:02d}/{d.day:02d}"
        f"/{d.isoformat()}-subway-on-time-performance-v1.parquet"
    )


def _feb2026_dates() -> list[date]:
    """Return all 28 dates in February 2026."""
    start = date(2026, 2, 1)
    return [start + timedelta(days=i) for i in range(28)]


# ── Fetching ───────────────────────────────────────────────────────────────────

def fetch_raw_dataframe(route_id: str = "Blue") -> pd.DataFrame:
    """
    Download all 28 February 2026 Parquet files, filter to *route_id*,
    and return the concatenated raw DataFrame.

    On first run this takes a few minutes.  Results are cached to
    CACHE_PATH so subsequent runs load instantly from disk.

    Per-day errors are printed in full so you can see exactly what failed,
    rather than being swallowed by a bare except.
    """
    if CACHE_PATH.exists():
        print(f"[cache] Loading from {CACHE_PATH}")
        return pd.read_parquet(CACHE_PATH)

    date_index = _fetch_index()
    frames: list[pd.DataFrame] = []
    failures: list[tuple[str, str]] = []

    for d in _feb2026_dates():
        iso = d.isoformat()
        url = date_index.get(iso) or _direct_url(d)

        print(f"[fetch] {iso} ... ", end="", flush=True)
        try:
            df = _fetch_parquet(url)
            df = df[df["trunk_route_id"] == route_id]
            frames.append(df)
            print(f"{len(df):,} rows")
        except Exception as exc:
            msg = f"{type(exc).__name__}: {exc}"
            print(f"FAILED\n         {msg}")
            failures.append((iso, msg))

    if failures:
        print(f"\n[fetch] {len(failures)}/{len(_feb2026_dates())} day(s) failed:")
        for iso, msg in failures:
            print(f"  {iso}: {msg}")

    if not frames:
        raise RuntimeError(
            "No data was fetched for February 2026 -- every day failed.\n"
            "The per-day errors above explain why.  Common causes:\n\n"
            "  1. Missing packages      ->  pip install pyarrow requests\n"
            "  2. Network / firewall    ->  check you can open this URL in a browser:\n"
            f"     {_direct_url(_feb2026_dates()[0])}\n"
            "  3. Data not published    ->  open the index CSV in a browser and\n"
            f"     confirm Feb 2026 dates appear:\n     {LAMP_INDEX_URL}"
        )

    combined = pd.concat(frames, ignore_index=True)
    combined.to_parquet(CACHE_PATH, index=False)
    print(f"\n[cache] Saved {len(combined):,} rows -> {CACHE_PATH}")
    return combined


# ── Cleaning ───────────────────────────────────────────────────────────────────

def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # 1. Parse service_date
    df["service_date"] = pd.to_datetime(
        df["service_date"].astype(str), format="%Y%m%d"
    ).dt.date

    # 2. Drop rows missing critical fields
    critical_cols = [
        "trip_id", "stop_id", "parent_station",
        "stop_timestamp", "travel_time_seconds",
        "service_date", "stop_sequence",
    ]
    df = df.dropna(subset=critical_cols)

    # 3. Deduplicate: keep earliest stop_timestamp per trip-stop-date
    df = (
        df.sort_values("stop_timestamp")
          .drop_duplicates(subset=["trip_id", "stop_id", "service_date"], keep="first")
    )

    # 4. Drop non-positive travel times (sensor gaps / first-stop artifacts)
    df = df[df["travel_time_seconds"] > 0]

    # 5. Mark rows that have a scheduled travel time match
    df["has_schedule"] = df["scheduled_travel_time"].notna()

    # 6. Per-trip actual and scheduled totals
    trip_totals = (
        df.groupby(["trip_id", "service_date"])["travel_time_seconds"]
          .sum()
          .reset_index()
          .rename(columns={"travel_time_seconds": "trip_total_travel_seconds"})
    )
    sched_totals = (
        df[df["has_schedule"]]
          .groupby(["trip_id", "service_date"])["scheduled_travel_time"]
          .sum()
          .reset_index()
          .rename(columns={"scheduled_travel_time": "trip_total_scheduled_seconds"})
    )

    # 7. Merge totals back onto stop-level frame
    df = df.merge(trip_totals, on=["trip_id", "service_date"], how="left")
    df = df.merge(sched_totals, on=["trip_id", "service_date"], how="left")

    df["parent_station"] = df["parent_station"].str.strip()
    return df.reset_index(drop=True)


# ── Public interface ───────────────────────────────────────────────────────────

def get_blue_line_dataframe() -> pd.DataFrame:
    """Fetch (or load from cache) and clean the February 2026 Blue Line data."""
    raw = fetch_raw_dataframe(route_id="Blue")
    return clean_dataframe(raw)


def get_blue_line_stops() -> list[str]:
    """
    Return the ordered list of Blue Line GTFS station IDs (west -> east).
    These match the parent_station values in the cleaned DataFrame.
    Use STOP_ID_TO_NAME to convert to human-readable labels.
    """
    return BLUE_LINE_STOPS_GTFS.copy()


# ── Quick smoke-test ───────────────────────────────────────────────────────────

if __name__ == "__main__":
    df = get_blue_line_dataframe()
    print(f"\nCleaned DataFrame : {df.shape[0]:,} rows x {df.shape[1]} cols")
    print(f"Date range        : {df['service_date'].min()} -> {df['service_date'].max()}")
    print(f"Unique trips      : {df['trip_id'].nunique():,}")
    print(f"Stations (GTFS)   : {sorted(df['parent_station'].unique())}")