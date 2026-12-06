'''
Selen Tasatmaz and Sophia Hughes
Homework 3
20 Feb 2026
healthcare_api.py

Notes on what we should do with the API:
- Clean the data: make sure that critical columns have no null values, and if there is a null value for non-critical
    columns, set as 'Unknown'
        - Critical columns: Medical Condition, Medication, Billing Amount, Age
        - Non-critical: Gender, Admission, Insurance
- Build a function that gives each unique value for a given column, or all options for widgets
- Get the filtered data based on user specifications
- Get minimum and maximum values for a given numeric column to avoid hard coding
- Build a function that computes the deviation of each medical condition's average billing amount from the overall
    average, grouped by insurance provider, and returns a sorted DataFrame with the deviations.
- Build a function that computes the number of patients flowing from each medical condition to each prescribed
    medication, and returns a sorted DataFrame with the counts.
'''

# import the necessary libraries
import pandas as pd

# store file as global variable, initialize constants
FILEPATH = 'healthcare_dataset.csv'
INSURANCE_COL = 'Insurance Provider'
AGE_COL = 'Age'
ADMISSION_COL = 'Admission Type'
GENDER_COL = 'Gender'
CONDITION_COL = 'Medical Condition'
MEDICATION_COL = 'Medication'
BILLING_COL = 'Billing Amount'

# initialize the columns that cannot be null (critical) and ones that can be imputable
CRITICAL_COLS = [CONDITION_COL, MEDICATION_COL, BILLING_COL, AGE_COL]
IMPUTABLE_COLS = [GENDER_COL, ADMISSION_COL, INSURANCE_COL]


class HealthcareAPI:
    '''
    API Class that loads, cleans, filters, and aggregates through the healthcare dataset.
    '''

    def __init__(self, filename):
        '''
        This function loads the dataset from a csv file and reads it into a dataframe
        :param filename: string of the csv file name
        '''

        # read into dataframe, and automatically clean the data
        self.healthcare_data = pd.read_csv(filename)
        self.process_data()

    def process_data(self, critical_columns = CRITICAL_COLS, imputable_columns = IMPUTABLE_COLS):
        '''
        This function cleans the dataset by dropping rows that have null values in the critical columns, or imputes
        'unknown' when there are null values in non-critical columns.
        :param critical_columns: a list of the critical columns
        :param imputable_columns: a list of the non-critical columns
        :return: none - cleans data
        '''

        # drop null values for critical columns
        self.healthcare_data.dropna(subset = critical_columns, inplace = True)

        # for each column in the imputable columns, impute unknown if there is no value
        for column in imputable_columns:
            self.healthcare_data[column].fillna('Unknown', inplace = True)

    def get_dropdown(self, column):
        '''
        This function returns a dropdown menu based on the given column (showing all unique values in the column,
        appended by 'All' for use in widgets)
        :param column: string of column name to extract values from
        :return: a list of the unique values, appended by 'All'
        '''

        # extract the unique values in given column, store in sorted list
        info = self.healthcare_data[column].unique().tolist()
        info.sort()

        # return list, appended by 'All'
        return ['All'] + info

    def get_filtered_data(self, age_range = None, gender = 'All', insurance = None, admission_type = None,
                          conditions = None, medications = None):
        '''
        This function filters the dataset in order to extract the information that the user selects via the widgets
        :param age_range: tuple of (minimum age, maximum age). The default is None (gives the min and max of dataset)
        :param gender: string of the selected gender ('All', 'Female', 'Male'). The default is 'All' (showing both)
        :param insurance: list of insurance providers. The default is None
        :param admission_type: list of admission types. The default is None
        :param conditions: list of condition types. The default is None
        :param medications: List of medication providers. The default is None
        :return: a filtered DataFrame
        '''

        # work on a copy reference to avoid modifying the original data
        df = self.healthcare_data

        # if age range given, extract the given minimum and maximum age
        if age_range:
            df = df[(df[AGE_COL] >= age_range[0]) & (df[AGE_COL] <= age_range[1])]

        # if gender is not 'All', extract information just on the given gender
        if gender != 'All':
            df = df[df[GENDER_COL] == gender]

        # if insurance list is given, extract information just on the given insurance(s)
        if insurance:
            df = df[df[INSURANCE_COL].isin(insurance)]

        # if admission type list is given, extract information just on the given admission types(s)
        if admission_type:
            df = df[df[ADMISSION_COL].isin(admission_type)]

        # if conditions list is given, extract information just on the given condition(s)
        if conditions:
            df = df[df[CONDITION_COL].isin(conditions)]

        # if medication list is given, extract information just on the given medication(s)
        if medications:
            df = df[df[MEDICATION_COL].isin(medications)]

        # return filtered df
        return df

    def get_slider_bounds(self, column):
        '''
        This function finds the minimum and maximum values of a given numeric column in order to define the lower
        and upper bounds of the slider
        :param column: string of the name of a numeric column
        :return min_value, max_value: the minimum and maximum value for the given numeric column
        '''

        # find the min and max value, ensure it is stored as an integer
        min_value = int(self.healthcare_data[column].min())
        max_value = int(self.healthcare_data[column].max())
        return min_value, max_value

    def billing_condition(self, df, x=CONDITION_COL, z=BILLING_COL, group=INSURANCE_COL):
        '''
        This function computes the deviation of each medical condition's average billing amount from the overall
        average, grouped by insurance providers.
        :param df: a filtered pandas dataframe
        :param x: column to group by. The default is CONDITION_COL
        :param z: column to compute the average billing from. The default is BILLING_COL
        :param group: column to group by for comparison. The default is INSURANCE_COL
        :return: sorted dataframe with columns [condition, insurance provider, deviation]
        '''

        # compute the overall mean
        overall = df[z].mean()

        # calculate the average based on condition and insurance provider
        grouped = df.groupby([x, group])[z].mean()

        # calculate the deviation, rename deviation column, and sort
        diff = (grouped - overall).reset_index()
        diff.columns = [x, group, 'deviation']
        return diff.sort_values('deviation')

    def flow_condition_medication(self, df, left_layer = CONDITION_COL, right_layer = MEDICATION_COL):
        '''
        This calculation calculates the "flow" (number of partients) from each medical condition to each medication
        :param df: a filtered pandas dataframe
        :param left_layer: source column for sankey diagram. The default is CONDITION_COL
        :param right_layer: target column for sankey diagram. The default is MEDICATION_COL
        :return: sorted dataframe with columns [condition, medication, count]
        '''

        # create the dataframe with the counts of condition to medication
        flow = (
            df.groupby([left_layer, right_layer]).size().reset_index(name = "count").sort_values("count")
        )
        return flow


def main():
    '''
    Main function to test the HealthcareAPI class by loading the data, filtering it, and printing sample outputs for
    each API method.
    '''

    # create api object with health care file
    api = HealthcareAPI(FILEPATH)

    # Test the dropdown: see the insurance and conditions
    print("Insurance:", api.get_dropdown(INSURANCE_COL))
    print("Conditions:", api.get_dropdown(CONDITION_COL))

    # test the filtered data with sample parameters
    filtered = api.get_filtered_data(
        age_range=(30, 60),
        gender="All",
        insurance=None,
        admission_type=None,
        conditions=None,
        medications=None
    )
    print('Filtered Sample Data:', filtered.head())

    # test the billing condition function
    print(api.billing_condition(filtered).head())

    # test the flow condition
    print(api.flow_condition_medication(filtered).head())

if __name__ == "__main__":
    main()







