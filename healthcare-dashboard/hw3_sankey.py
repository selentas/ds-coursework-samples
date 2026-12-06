'''
Selen Tasatmaz and Sophia Hughes
Homework 3
20 Feb 2026
hw3_sankey.py

This file creates a sankey diagram to show the "flow" (number of patients) from condition type to medication
prescribed.
'''

# import the necessary libraries (we will be using plotly)
import pandas as pd
import plotly.graph_objects as go

# import the health care api from the api file
from healthcare_api import HealthcareAPI


def _code_mapping(df, src, targ):
    '''
    This is a helper function that maps source and target column values to integer  indices required by Plotly's
    Sankey diagram.
    :param df: pandas dataframe containing source and target columns
    :param src: column name for the source layer
    :param targ: column name for the target layer
    :return: tuple in format (integer indices, dictionary mapping labels to indices)
    '''

    # combine the source and target labels, assign them with a unique inex
    all_labels = pd.concat([df[src], df[targ]]).unique()
    labels = {label: i for i, label in enumerate(all_labels)}

    # replace label values with integer indices
    df = df.copy()
    df[src] = df[src].map(labels)
    df[targ] = df[targ].map(labels)

    # return the dataframe and labels
    return df, labels


def make_sankey(df, src, targ, vals, **kwargs):
    '''
    This function builds a sankey diagram
    :param df: pandas dataframe containing source, target, count columns
    :param src: column name for the source layer
    :param targ: column name for the target layer
    :param vals: column name for the value column
    :param kwargs: optional parameters (line_width, width, height, and title)
    :return: creates a sankey diagram
    '''

    # use helper function to get index labels
    df, mapping = _code_mapping(df, src, targ)

    # extract optional layout parameters with defaults
    line_width = kwargs.get("line_width", 0.5)
    width = kwargs.get("width", 900)
    height = kwargs.get("height", 600)
    title = kwargs.get("title", None)

    # create the flows between nodes
    link = {
        "source": df[src],
        "target": df[targ],
        "value": df[vals],
        "line": {"width": line_width}
    }

    # labeling the nodes with the name rather than index
    node = {"label": list(mapping.keys())}

    # showing figure, applying layout
    fig = go.Figure(go.Sankey(link = link, node = node))
    fig.update_layout(width = width, height = height)

    # add title if provided
    if title:
        fig.update_layout(title = title)

    return fig


def main():
    '''
    Purpose of the main function is to test the sankey diagram through loading and filtering data, and showing the
    patient flow from medical condition to medication prescribed
    :return:
    '''

    # initialize the api
    api = HealthcareAPI("healthcare_dataset.csv")

    # filter the data set to show patients from ages 30 to 60 years old
    filtered = api.get_filtered_data(age_range = (30, 60))

    # get the flow (number of patients) from medical condition to medication prescribed
    flow_df = api.flow_condition_medication(filtered)

    # make the sankey diagram
    fig = make_sankey(
        flow_df,
        src = "Medical Condition",
        targ = "Medication",
        vals = "count",
        title = "Condition → Medication Patient Flow"
    )

    # show the sample figure
    fig.show()

if __name__ == "__main__":
    main()