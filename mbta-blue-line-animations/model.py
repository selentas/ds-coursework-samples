"""
model.py
--------
Single responsibility: represent the subway line and expose all
aggregated data as Pydantic computed fields.

No data fetching, no plotting — only modeling and computation.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from pydantic import BaseModel, computed_field


class SubwayLine(BaseModel):
    """
    Holds the cleaned stop-level DataFrame for one subway line across
    one calendar month, and exposes every aggregated quantity the
    animation layers need as computed fields.

    The animation layers must consume *only* these computed fields —
    they must never access `df` directly.

    stops_ordered must contain the same identifiers used in the
    parent_station column of df (GTFS place IDs, e.g. "place-wondl").
    Pass stop_labels separately for human-readable axis labels.
    """

    route_name: str
    route_id: str

    model_config = {"arbitrary_types_allowed": True}

    df: pd.DataFrame
    stops_ordered: list[str]
    stop_labels: list[str]

    @computed_field
    @property
    def stops(self) -> list[str]:
        """Ordered GTFS station IDs — copy to prevent mutation of model state."""
        return list(self.stops_ordered)

    @computed_field
    @property
    def stop_display_labels(self) -> list[str]:
        """Human-readable station names in the same geographic order as stops()."""
        return list(self.stop_labels)

    @computed_field
    @property
    def dates(self) -> list[str]:
        """Sorted list of service dates in the month as ISO strings."""
        return sorted(str(d) for d in self.df["service_date"].unique())

    @computed_field
    @property
    def daily_avg_travel(self) -> dict[str, float]:
        """
        Date string -> mean actual end-to-end trip travel time (seconds).
        Aggregated at trip level first to avoid over-weighting by stop count.
        """
        trip_day = (
            self.df
            .drop_duplicates(subset=["trip_id", "service_date"])
            [["service_date", "trip_total_travel_seconds"]]
            .dropna()
        )
        result = (
            trip_day
            .groupby("service_date")["trip_total_travel_seconds"]
            .mean()
        )
        return {str(k): float(v) for k, v in result.items()}

    @computed_field
    @property
    def daily_avg_scheduled(self) -> dict[str, float]:
        """
        Date string -> mean scheduled end-to-end trip travel time (seconds).
        Only trips that matched a GTFS schedule are included; unmatched /
        storm-day trips are excluded via dropna().
        """
        trip_day = (
            self.df
            .drop_duplicates(subset=["trip_id", "service_date"])
            [["service_date", "trip_total_scheduled_seconds"]]
            .dropna()
        )
        result = (
            trip_day
            .groupby("service_date")["trip_total_scheduled_seconds"]
            .mean()
        )
        return {str(k): float(v) for k, v in result.items()}

    @computed_field
    @property
    def travel_by_stop_and_day(self) -> pd.DataFrame:
        """
        Pivot table: rows = stops (geographic order), columns = dates.
        Cell value = mean actual travel_time_seconds at that stop on that day.
        Rows are indexed by GTFS IDs; use stop_display_labels for axis labels.
        """
        pivot = (
            self.df
            .dropna(subset=["travel_time_seconds"])
            .groupby(["parent_station", "service_date"])["travel_time_seconds"]
            .mean()
            .unstack("service_date")
        )
        pivot = pivot.reindex(index=self.stops_ordered)
        pivot = pivot[sorted(pivot.columns, key=str)]
        return pivot

    @computed_field
    @property
    def vmin(self) -> float:
        """Global minimum travel time (s) — fixes heatmap colour scale across frames."""
        return float(np.nanmin(self.travel_by_stop_and_day.values))

    @computed_field
    @property
    def vmax(self) -> float:
        """Global maximum travel time (s) — fixes heatmap colour scale across frames."""
        return float(np.nanmax(self.travel_by_stop_and_day.values))