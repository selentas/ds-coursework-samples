'''
Selen Tasatmaz and Sophia Hughes
Homework 3
20 Feb 2026
healthcare_ui.py

Notes on what the app will have:
    - Two interactive diagrams
    - First interactive diagram: bar chart of medical condition and billing cost
        Purpose: show deviation of each medical condition's average billing amount from the selected insurance providers
         average billing amount across all conditions.
        Side Bar:
            - Age slider: allow the user to pick a specific age range to explore whether billing deviations vary across
                    different life stages
            - Insurance provider checkbox: allow the user to choose which insurance provider(s) to include,
                to explore whether insurance provider influences how much patients are billed for the
                same medical condition. Default will show all providers, and user can select one or more providers
                for more focused observation
            - Admission type multiselect: allow the user to choose which admission type(s) to include
                (Emergency, Elective, Urgent), to explore whether the circumstances under which a patient is
                admitted influences billing deviations across medical conditions. Selecting multiple allows for a
                broader view of billing deviations across a combined pool of admission circumstances, rather than
                isolating any one type.
    - Second interactive diagram: sankey diagram showing flow from medical condition to prescribed medication
        Purpose: visualize the relationship between medical conditions and the medications prescribed to treat them,
            allowing users to explore which medications are most commonly associated with each condition and how patient
            flow is distributed across treatment options.
        Side Bar:
            - Condition multiselct: allows the user to focus in on a certain condition (left layer), or multiple.
                The default will show all condition. Choosing multiple allows for comparison.
            - Medication multiselct: allows the user to focus in on a certain medication (right layer), or multiple.
                The default will show all medication. Choosing multiple allows for comparison.
            - Gender Select: allows the user to see the flow of medical conditions to medications filtered by gender,
             to explore whether treatment patterns differ between male and female patients. The default shows both.
'''

# import libraries
import panel as pn
import healthcare_api as healthcare_api
import hw3_sankey as sankey
import hw3_bar_chart as bargraph

# specify card width
CARD_WIDTH = 320

# call the api
api = healthcare_api.HealthcareAPI(healthcare_api.FILEPATH)

# CALLBACK FUNCTIONS
def get_bargraph(age_range, insurance, admission_type):
    '''
    Callback function that filters the data and returns a grouped bar chart
    showing billing deviation from the overall average by medical condition.
    :param age_range: tuple of (minimum age, maximum age), selected by user
    :param insurance: list of insurance providers, selected by user
    :param admission_type: list of admission types, selected by user
    :return fig: the rendered bar chart
    '''

    # filtering the data with specified parameters, extract difference, render visualization
    df = api.get_filtered_data(age_range = age_range,
                               insurance = insurance,
                               admission_type = admission_type)
    diff = api.billing_condition(df)

    # call the function that makes the bargraph in the bargraph file
    fig = bargraph.make_bar_chart(diff)
    return fig

def get_sankey(gender, medical_conditions, medications):
    '''
    Callback function that filters the data and returns a sankey diagram
    :param gender: string of selected gender ('All', 'Male', 'Female')
    :param medical_conditions: list of medication conditions, selected by user
    :param medications: list of medication providers, selected by user
    :return fig: the rendered sankey diagram
    '''

    # filtering the data with selections, extract the condition-medication flow
    df = api.get_filtered_data(gender = gender,
                               conditions = medical_conditions,
                               medications = medications)
    flow = api.flow_condition_medication(df)

    # use function from sankey file to build diagram
    fig = sankey.make_sankey(flow,
                             src = healthcare_api.CONDITION_COL,
                             targ = healthcare_api.MEDICATION_COL,
                             vals = "count",
                             title = "Condition → Medication Patient Flow",
                             width = 900,
                             height = 600)
    return fig

def get_sidebar(active_tab, bar_card, sankey_card):
    '''
    Callback function that displays the sidebar for the selected tab
    :param active_tab: integer index of the currently active tab (0 for bar chart, 1 for sankey)
    :param bar_card: panel Card containing the bar chart controls
    :param sankey_card: panel Card containing the sankey chart controls
    :return: the sidebar card corresponding to the active tab
    '''

    # show only the controls relevant to the active tab
    if active_tab == 0:
        return bar_card
    elif active_tab == 1:
        return sankey_card

def main():
    '''
    Main function designated to build and launch the healthcare dashboard, including all widgets, plots, and
    layout configuration.
    '''

    # initialize the panel extension with plotly support
    pn.extension("plotly")

    # checkbox for insurance
    insurance_lst = api.get_dropdown(healthcare_api.INSURANCE_COL)[1:]
    insurance_checkbox = pn.widgets.CheckBoxGroup(name = 'Insurance',
                                             options = insurance_lst,
                                             value = [])

    # slider for age
    min_age, max_age = api.get_slider_bounds(healthcare_api.AGE_COL)
    age_slider = pn.widgets.RangeSlider(name = 'Age Slider',
                                        start = min_age,
                                        end = max_age,
                                        step = 1,
                                        value = (min_age, max_age))

    # multiselect for admission type
    admission_lst = api.get_dropdown(healthcare_api.ADMISSION_COL)[1:]
    admission_multi_select = pn.widgets.MultiSelect(name = 'Admission Type',
                                                    value = [],
                                                    options = admission_lst)

    # select for gender
    gender_lst = api.get_dropdown(healthcare_api.GENDER_COL)
    gender_select = pn.widgets.Select(name = 'Gender', options=gender_lst)

    # multiselect for medical condition
    condition_lst = api.get_dropdown(healthcare_api.CONDITION_COL)[1:]
    condition_multi_select = pn.widgets.MultiSelect(name = 'Condition',
                                                  value = [],
                                                  options = condition_lst)

    # multiselect for medication
    medication_lst = api.get_dropdown(healthcare_api.MEDICATION_COL)[1:]
    medication_multi_select = pn.widgets.MultiSelect(name = 'Medication',
                                                     value = [],
                                                     options = medication_lst)

    # bind bar plot and sankey chart so it updates with the user selections
    bar_plot = pn.bind(get_bargraph, age_slider, insurance_checkbox, admission_multi_select)
    sankey_plot = pn.bind(get_sankey, gender_select, condition_multi_select, medication_multi_select)

    # creating the bar card, with the selection options in a column, with column titled "Billing Deviations"
    bar_card = pn.Card(
        pn.Column(
            age_slider,
            insurance_checkbox,
            admission_multi_select
        ),
        title = "Billing Deviations", width = CARD_WIDTH, collapsed = False
    )

    # creating the sankey card, with selection options in a column, with column titled "Condition to Medication Flow"
    sankey_card = pn.Card(
        pn.Column(
            condition_multi_select,
            medication_multi_select,
            gender_select
        ),
        title = "Condition to Medication Flow", width = CARD_WIDTH, collapsed = False
    )

    # creating the tabs: one tab to display the bar chart and another to display the sankey. Default is bar chart
    tabs = pn.Tabs(
                ("Bar Chart", bar_plot),
                ("Sankey Diagram", sankey_plot),
                active = 0
            )

    # creating the sidebar, making it dynamic (so the sidebar will show the options specific to the tab)
    sidebar_dynamic = pn.bind(get_sidebar,
                              active_tab = tabs.param.active,
                              bar_card = bar_card,
                              sankey_card = sankey_card)

    # assemble the dashboard layout and launch it in the browser
    layout = pn.template.FastListTemplate(
        title = "Healthcare Data Dashboard",
        sidebar = [sidebar_dynamic],
        theme_toggle = False,
        main = [tabs],
        header_background = "steelblue"
    ).servable()

    layout.show()

if __name__ == '__main__':
    main()





