import os
import requests
import pandas as pd
import json
import matplotlib.pyplot as plt
import seaborn as sns


def fetch_gbif_data(species_list, year):
    """Fetch GBIF occurrence data for given species and year."""
    records = []

    for species in species_list:
        print(f"Fetching data for {species}...")

        params = {
            "scientificName": species,
            "year": year,
            "hasCoordinate": "true",
            "decimalLatitude": "38.8,47.5",
            "decimalLongitude": "-77.5,-66.5",
            "limit": 300
        }

        response = requests.get(
            "https://api.gbif.org/v1/occurrence/search",
            params=params
        )

        data = response.json().get("results", [])

        for obs in data:
            records.append({
                "species": species,
                "lat": obs.get("decimalLatitude"),
                "lon": obs.get("decimalLongitude"),
                "date": obs.get("eventDate"),
                "state": obs.get("stateProvince"),
                "coord_uncertainty": obs.get("coordinateUncertaintyInMeters")
            })

    df = pd.DataFrame(records)
    print(f"Raw records fetched: {len(df)}")
    return df


def clean_biodiversity_data(raw_df):
    """Clean GBIF data and compute data quality metrics."""
    metrics = {
        "raw_count": len(raw_df),
        "removed_missing": 0,
        "removed_duplicates": 0,
        "removed_invalid_dates": 0
    }

    df = raw_df.copy()

    # Remove missing required fields
    before = len(df)
    df = df.dropna(subset=["lat", "lon", "date"])
    metrics["removed_missing"] = before - len(df)

    # Remove duplicates
    before = len(df)
    df = df.drop_duplicates()
    metrics["removed_duplicates"] = before - len(df)

    before = len(df)
    df["parsed_date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["parsed_date"])
    metrics["removed_invalid_dates"] = before - len(df)

    # Extract month
    df["month"] = df["parsed_date"].dt.month

    metrics["clean_count"] = len(df)
    metrics["percent_retained"] = round(
        (metrics["clean_count"] / metrics["raw_count"]) * 100, 2
    )

    return df, metrics


def enrich_with_state_data(cleaned_df, state_ref_df):
    """
    Enrich observations with state reference data.
    Join type: LEFT JOIN (keeps all observations even if state metadata is missing).
    """
    cleaned_df["state"] = cleaned_df["state"].str.strip().str.title()
    state_ref_df["state"] = state_ref_df["state"].str.strip().str.title()

    enriched = cleaned_df.merge(
        state_ref_df,
        on="state",
        how="left"
    )

    return enriched


def calculate_analysis(enriched_df):
    """Perform biodiversity analysis and generate outputs."""
    density = (
        enriched_df
        .groupby("state")
        .agg(
            observations=("species", "count"),
            land_area=("land_area_sq_km", "first")
        )
        .dropna()
    )

    density["obs_per_1000_sq_km"] = (
        density["observations"] / density["land_area"]
    ) * 1000

    density.reset_index(inplace=True)
    density.to_json("analysis_output.json", orient="records", indent=4)

    # Grouped bar chart: species distribution by month
    plt.figure(figsize=(14, 2))
    sns.barplot(
        data=enriched_df,
        x="month",
        y="species",
        hue="species",
        estimator=len
    )
    plt.title("Species Observations by Month")
    plt.savefig("species_dist.png")
    plt.close()


def main():

    print("Fetching GBIF data...")

    species_list = [
        "Sturnus vulgaris",
        "Corvus brachyrhynchos",
        "Strix varia"
    ]

    raw_df = fetch_gbif_data(species_list, 2023)

    cleaned_df, quality_metrics = clean_biodiversity_data(raw_df)

    with open("quality_metrics.json", "w") as f:
        json.dump(quality_metrics, f, indent=4)

    # Load state reference data
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    state_path = os.path.join(BASE_DIR, "state_reference.csv")

    state_ref = pd.read_csv(state_path)

   # Column name correction
    state_ref = state_ref.rename(columns={
        "state_name": "state",
        "area_sq_km": "land_area_sq_km"
    })

    enriched_df = enrich_with_state_data(cleaned_df, state_ref)

    calculate_analysis(enriched_df)
    print("Pipeline complete.")


if __name__ == "__main__":
    main()