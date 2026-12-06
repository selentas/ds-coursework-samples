[← Back to DS3500 Coursework Samples](../README.md)

# Biodiversity Data Pipeline

A small, tested data pipeline that pulls 2023 bird observations from the [GBIF](https://www.gbif.org/) occurrence API, cleans them while recording data-quality metrics, joins them to state reference data, and computes observation density for twelve Northeast and Mid-Atlantic states.

**Species:** European Starling (*Sturnus vulgaris*), American Crow (*Corvus brachyrhynchos*), Barred Owl (*Strix varia*)

## Results

Of 900 raw records, 280 survived cleaning, and 199 of those matched a state in the reference table. Massachusetts had the highest observation density, at about 2.1 observations per 1,000 sq km.

| State | Observations | Land area (sq km) | Observations per 1,000 sq km |
|---|---:|---:|---:|
| Massachusetts | 43 | 20,202 | 2.13 |
| Connecticut | 15 | 12,542 | 1.20 |
| Maryland | 29 | 25,142 | 1.15 |
| Vermont | 18 | 23,871 | 0.75 |
| Rhode Island | 2 | 2,678 | 0.75 |
| New Jersey | 9 | 19,047 | 0.47 |
| New York | 38 | 122,057 | 0.31 |
| Delaware | 1 | 5,047 | 0.20 |
| Virginia | 20 | 102,279 | 0.20 |
| New Hampshire | 4 | 23,187 | 0.17 |
| Maine | 10 | 79,883 | 0.13 |
| Pennsylvania | 10 | 115,883 | 0.09 |

New York has the second-highest raw count (38) but a low density because of its size. Delaware and Rhode Island rest on one and two observations, so their densities are not reliable. These figures describe where records were collected, not bird abundance (see Limitations).

![Cleaned observations by species](species_dist.png)

## Data quality

`quality_metrics.json` records what each cleaning step removed:

| Metric | Count |
|---|---:|
| Raw records fetched | 900 (300 per species, the API's per-request cap) |
| Removed: missing latitude, longitude, or date | 0 |
| Removed: duplicates | 12 |
| Removed: dates that could not be parsed | 608 |
| **Clean records** | **280 (31.11% retained)** |

## Pipeline

| Stage | Function | What happens |
|---|---|---|
| Acquire | `fetch_gbif_data` | Queries the GBIF API for each species within a latitude/longitude bounding box, returning up to 300 records per species |
| Clean | `clean_biodiversity_data` | Drops rows missing coordinates or dates, removes duplicates, parses dates, extracts the month, and records quality metrics |
| Enrich | `enrich_with_state_data` | Left-joins observations to a state reference table (land area), keeping every observation even when state metadata is missing |
| Analyze | `calculate_analysis` | Computes observations per 1,000 sq km by state and writes the chart |

The join is a deliberate left join so that observations with an unmatched or missing state are not silently lost during enrichment. They are excluded only at the final per-state aggregation.

## Project structure

```
├── pipeline.py            # acquire, clean, enrich, analyze
├── test_pipeline.py       # pytest unit tests
├── state_reference.csv    # state names and land area (sq km)
├── requirements.txt
├── quality_metrics.json   # output: cleaning metrics
├── analysis_output.json   # output: density by state
└── species_dist.png       # output: chart
```

## Run it

```bash
pip install -r requirements.txt
python pipeline.py      # runs the full pipeline (needs internet access)
pytest                  # runs the unit tests (no network needed)
```

`state_reference.csv` must sit next to `pipeline.py` with the columns `state_name` and `area_sq_km`. Outputs are written to the current folder.

## Tests

`test_pipeline.py` covers three behaviors:
- cleaning removes rows with null required fields
- the left join keeps all observation rows
- month extraction from parsed dates is correct

## Limitations

- **Sampled data.** GBIF returns at most 300 records per request and the pipeline does not paginate, so each species is a sample of the year's observations. The sample is not necessarily random, and volunteer-reported records cluster where observers are, so density reflects where people record birds as much as where birds are.
- **Many records lost to date parsing.** About 68% of the raw records were dropped because their dates could not be parsed, which leaves only 280 records to analyze.
- **Partial state coverage.** Only 199 of the 280 clean records contributed to the state table. Records with no state name, or a name not in the reference table, drop out of the aggregation.
- **Rectangular bounding box.** The search area is a latitude/longitude rectangle covering the Northeast and parts of the Mid-Atlantic, not an exact set of states.
