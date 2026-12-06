[← Back to DS3500 Coursework Samples](../README.md)

# Healthcare Analytics Dashboard

An interactive dashboard for exploring a hospital patient dataset, built with [Panel](https://panel.holoviz.org/) and [Plotly](https://plotly.com/python/) on top of a reusable data API class. It answers two questions: how do billing amounts differ across medical conditions and insurance providers, and which medications are prescribed for which conditions?

![Billing deviation bar chart](screenshots/bar_chart.png)
![Condition to medication Sankey diagram](screenshots/sankey.png)

## What it shows

### Tab 1: Billing deviations (grouped horizontal bar chart)

For each medical condition, the chart shows how its average billing amount differs from the overall average billing amount in the filtered data, with one bar per insurance provider. Bars to the right of zero are above the mean and bars to the left are below it.

Sidebar controls:
- **Age range slider** to compare life stages
- **Insurance provider checkboxes** to focus on one or more providers (none selected shows all)
- **Admission type multiselect** (Emergency, Elective, Urgent) to see whether the circumstances of admission affect billing

### Tab 2: Condition to medication flow (Sankey diagram)

Shows how many patients flow from each medical condition (left) to each prescribed medication (right), so the width of a band is the number of patients.

Sidebar controls:
- **Condition multiselect** to focus on one or more conditions
- **Medication multiselect** to focus on one or more medications
- **Gender select** (All, Female, Male) to compare treatment patterns

The sidebar switches automatically so only the controls for the active tab are visible.

## How it is built

The code is split into layers, each with a single job:

| File | Role |
|---|---|
| `healthcare_api.py` | `HealthcareAPI` class that loads and cleans the data and supplies everything the dashboard needs |
| `bar_chart.py` | Builds the grouped bar chart from a deviation table |
| `sankey.py` | Builds the Sankey diagram from a source / target / count table |
| `app.py` | Creates the widgets, binds them to the charts, and lays out the dashboard |
| `healthcare_dataset.csv` | The dataset |

### The `HealthcareAPI` class

| Method | Purpose |
|---|---|
| `process_data` | Cleans the data on load |
| `get_dropdown(column)` | Unique values in a column, for building widget options |
| `get_slider_bounds(column)` | Minimum and maximum of a numeric column, so slider limits are read from the data instead of hard-coded |
| `get_filtered_data(...)` | Filters by age range, gender, insurance, admission type, condition, and medication |
| `billing_condition(df)` | Average billing per condition and insurance provider minus the overall average, sorted by deviation |
| `flow_condition_medication(df)` | Patient counts for each condition and medication pair |

The chart and dashboard code never read the CSV directly. They go through the API, so the data logic can change without touching the visualizations.

### Cleaning rules

- Rows with a missing **medical condition, medication, billing amount, or age** are dropped, since the analysis cannot use them.
- Missing **gender, admission type, or insurance** values are set to "Unknown" so those rows stay in the data.

## Run it

```bash
pip install -r requirements.txt
python app.py
```

The dashboard opens in your browser. `healthcare_dataset.csv` must be in the same folder as the code.

## Data

[Healthcare Dataset](https://www.kaggle.com/datasets/prasad22/healthcare-dataset) from Kaggle (55,500 rows). The data is synthetic, so the patterns in it demonstrate the technique and are not real clinical or billing findings.
