'''
Selen Tasatmaz and Sophia Hughes
Homework 3
20 Feb 2026
hw3_bar_chart.py

This file creates a grouped horizontal bar chart with the purpose of showing the deviation of each medical condition's
 average billing amount from the overall average, grouped by insurance provider.
'''

# import the necessary library - we will use plotly
import plotly.graph_objects as go

# import our healthcare api, insurance and condition columns for the healthcare api fike
from healthcare_api import HealthcareAPI, INSURANCE_COL, CONDITION_COL

def make_bar_chart(diff):
    '''
    This function makes the grouped bar chart showcasing the average deviation of each medical condition from the
    overall average by insurance provider.
    :param diff: a pandas dataframe with columns [Medical Condition, Insurance Provider, deviation]
    :return fig: plotly figure of the grouped bar chart
    '''

    # initialize the figure and get unique insurance providers
    fig = go.Figure()
    providers = diff[INSURANCE_COL].unique()

    # for each provider, add bars showing the billing deviation for each condition
    for provider in providers:
        provider_df = diff[diff[INSURANCE_COL] == provider]

        # create the bars
        fig.add_trace(go.Bar(
            name = provider,
            x = provider_df['deviation'],
            y = provider_df[CONDITION_COL],
            orientation = "h",
        ))

    # add a vertical line when x = 0 to showcase the negative and positive side
    fig.add_vline(x = 0)

    # configure the layout with grouped bars and axis label
    fig.update_layout(
        barmode = 'group',
        title = "Deviation from Mean Billing (Within Selected Filters)",
        xaxis_title = "Billing Difference from Mean ($)",
        yaxis_title = "Medical Condition",
        height = 600
    )

    fig.add_annotation(
        text = "Positive values indicate above-mean billing. Negative values indicate below-mean billing.",
        xref = "paper", yref = "paper",
        x = 0,
        y = -0.15,
        showarrow=False
    )

    return fig

def main():
    '''
    The purpose of the main function is to test that the chart renders correctly without launching the full dashboard
    '''

    # initialize the api
    api = HealthcareAPI("healthcare_dataset.csv")

    # filter to show only show deviations in the age range of 30 to 60
    filtered = api.get_filtered_data(age_range = (30, 60))

    # calculate the difference on the filtered data
    diff = api.billing_condition(filtered)

    # create and show the figure
    fig = make_bar_chart(diff)
    fig.show()

if __name__ == "__main__":
    main()
