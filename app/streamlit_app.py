"""Explore FDA food recall reporting patterns using dbt tables in Snowflake."""

import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import snowflake.connector
import streamlit as st
from dotenv import load_dotenv
from cryptography.hazmat.primitives import serialization


PROJECT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_DIR / '.env')
st.set_page_config(page_title='Food Recall Patterns', page_icon='🥗', layout='wide')

# A small amount of styling keeps the native Streamlit layout easy to maintain.
st.markdown('''
<style>
.stApp {background: #f7faf8; color: #172b42;}
[data-testid="stSidebar"] {background: #eaf2ed;}
.block-container {max-width: 1720px; padding: 2.5rem 2rem;}
h1, h2, h3 {color: #16364c; letter-spacing: -0.025em;}
[data-testid="stMetric"] {
    background: white; border: 1px solid #dce6ee;
    border-top: 4px solid #168b8b; border-radius: 12px; padding: 20px;
}
[data-testid="stExpander"] {background: white; border-radius: 12px;}
</style>
''', unsafe_allow_html=True)


def show_chart(fig, fixed_map=False):
    fig.update_layout(
        template='plotly_white', paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)', font=dict(color='#24445b', size=13),
        margin=dict(l=15, r=20, t=20, b=20),
    )
    config = {'displayModeBar': False, 'scrollZoom': False, 'doubleClick': False} if fixed_map else {}
    st.plotly_chart(fig, width='stretch', config=config)


def snowflake_settings():
    """Prefer deployment secrets; use the existing .env settings locally."""
    try:
        cloud = st.secrets.get('snowflake')
    except FileNotFoundError:
        cloud = None

    if cloud is not None:
        passphrase = cloud.get('private_key_passphrase') or None
        key = serialization.load_pem_private_key(
            cloud['private_key'].encode('utf-8'),
            password=passphrase.encode('utf-8') if passphrase else None,
        )
        return dict(
            account=cloud['account'], user=cloud['user'], role=cloud['role'],
            warehouse=cloud['warehouse'], database='FOOD_RECALL_DB', schema='ANALYTICS',
            private_key=key.private_bytes(
                serialization.Encoding.DER, serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            ),
            login_timeout=20,
        )

    return dict(
        account=os.environ['SNOWFLAKE_ACCOUNT'], user=os.environ['SNOWFLAKE_USER'],
        role=os.environ['SNOWFLAKE_ROLE'], warehouse=os.environ['SNOWFLAKE_WAREHOUSE'],
        database='FOOD_RECALL_DB', schema='ANALYTICS',
        private_key_file=os.environ['SNOWFLAKE_PRIVATE_KEY_PATH'],
        private_key_file_pwd=os.getenv('SNOWFLAKE_PRIVATE_KEY_PASSPHRASE') or None,
        login_timeout=20,
    )


@st.cache_data(ttl=600)
def load_data():
    """Cache query results for ten minutes; close the connection after reading."""
    with snowflake.connector.connect(**snowflake_settings()) as connection:
        with connection.cursor() as cursor:
            cursor.execute('''
                SELECT f.*, d.distribution_group
                FROM FOOD_RECALL_DB.ANALYTICS.FCT_FOOD_RECALLS f
                JOIN FOOD_RECALL_DB.ANALYTICS.INT_RECALL_DISTRIBUTION d
                    ON f.recall_number = d.recall_number
            ''')
            facts = pd.DataFrame(cursor.fetchall(), columns=[c[0].lower() for c in cursor.description])
            cursor.execute('SELECT * FROM FOOD_RECALL_DB.ANALYTICS.MONTHLY_RECALL_SUMMARY')
            monthly = pd.DataFrame(cursor.fetchall(), columns=[c[0].lower() for c in cursor.description])
            cursor.execute('''
                SELECT COUNT(*), COUNT_IF(IS_MISSING_RECALL_NUMBER)
                FROM FOOD_RECALL_DB.ANALYTICS.STG_FOOD_RECALLS
            ''')
            raw_count, missing_ids = cursor.fetchone()
            cursor.execute('SELECT RECALL_NUMBER, STATE_CODE FROM FOOD_RECALL_DB.ANALYTICS.BRIDGE_RECALL_STATES')
            bridge = pd.DataFrame(cursor.fetchall(), columns=['recall_number', 'state_code'])
    facts['report_date'] = pd.to_datetime(facts['report_date'])
    facts['report_month'] = pd.to_datetime(facts['report_month'])
    monthly['report_month'] = pd.to_datetime(monthly['report_month'])
    return facts, monthly, raw_count, missing_ids, bridge


st.caption('MLDS 430 · FOOD RECALL ANALYTICS')
st.title('🥗 Food Recall Patterns')
st.write('Explore food recall records reported to FDA from 2020 onward.')

if st.sidebar.button('Refresh data'):
    load_data.clear()

try:
    facts, monthly, raw_count, missing_ids, bridge = load_data()
except Exception:
    st.error('Could not read the Snowflake tables. Check your local connection settings and run dbt build.')
    st.stop()

if facts.empty:
    st.info('The fact table is empty. Run extraction, loading, and dbt first.')
    st.stop()

latest_date = facts['report_date'].max()
st.caption(
    f"Report dates: {facts['report_date'].min():%b %d, %Y}–{latest_date:%b %d, %Y}. "
    f"Snapshot extracted: {facts['extracted_at'].max()}. "
    'The latest year and month are incomplete. Historical analysis, not a live safety-alert service.'
)

st.sidebar.header('Filters')
year_options = sorted(facts['report_date'].dt.year.unique().tolist())
class_options = sorted(facts['classification'].dropna().unique().tolist())
reason_options = sorted(facts['reason_category'].dropna().unique().tolist())
years = st.sidebar.multiselect('Report year', year_options, default=year_options)
classes = st.sidebar.multiselect('FDA classification', class_options, default=class_options)
reasons = st.sidebar.multiselect('Reason category', reason_options, default=reason_options)

selected = facts[
    facts['report_date'].dt.year.isin(years)
    & facts['classification'].isin(classes)
    & facts['reason_category'].isin(reasons)
].copy()
selected_monthly = monthly[
    monthly['report_month'].dt.year.isin(years)
    & monthly['classification'].isin(classes)
    & monthly['reason_category'].isin(reasons)
]

st.sidebar.caption(
    f'{raw_count:,} source records; {missing_ids:,} missing recall number(s) excluded from analytics. '
    'Reason categories use project-defined keyword rules.'
)

if selected.empty:
    st.info('No records match these filters. Select at least one value in each filter.')
    st.stop()

left, right, third = st.columns(3)
left.metric('Product recall records', f'{len(selected):,}')
right.metric('Distinct recall events', f"{selected['event_id'].nunique():,}")
third.metric('Recalling firms', f"{selected['recalling_firm'].nunique():,}")
st.caption('One event can include multiple product recall records. Event counts are deduplicated within the selection.')

st.subheader('Monthly product recalls reported')
trend = selected_monthly.groupby('report_month')['product_recall_count'].sum()
# Include zero-count months in selected years, without inventing future coverage.
month_range = pd.date_range(f'{min(year_options)}-01-01', latest_date.to_period('M').start_time, freq='MS')
trend = trend.reindex(month_range, fill_value=0)
trend.loc[~trend.index.year.isin(years)] = float('nan')
trend = trend.loc[f'{min(years)}-01-01':f'{max(years)}-12-31']
trend = trend.rename_axis('Report month').reset_index()
fig = px.line(trend, x='Report month', y='product_recall_count', markers=True,
              labels={'product_recall_count': 'Product recall records'})
# Separate nonconsecutive selected years rather than drawing across excluded years.
fig.update_traces(connectgaps=False, line=dict(color='#168b8b', width=3), marker=dict(size=5))
show_chart(fig)

left, right = st.columns(2)
with left:
    st.subheader('Reported recall reasons')
    counts = selected.groupby('reason_category').size().reset_index(name='Records')
    counts = counts.sort_values('Records')
    fig = px.bar(counts, x='Records', y='reason_category', orientation='h',
                 labels={'reason_category': 'Reason category'}, color_discrete_sequence=['#168b8b'])
    show_chart(fig)
with right:
    st.subheader('FDA recall classifications')
    counts = selected.groupby('classification').size().reset_index(name='Records')
    fig = px.bar(counts, x='classification', y='Records',
                 labels={'classification': 'FDA classification'}, color_discrete_sequence=['#168b8b'])
    show_chart(fig)

st.subheader('Recall records with reported distribution in each state')
st.caption('States extracted from distribution descriptions, not firm addresses. Nationwide and uncertain descriptions are counted separately.')
distribution_groups = ['Explicit U.S. states', 'Reported nationwide', 'Needs review', 'State detail unavailable']
group_counts = selected['distribution_group'].value_counts()
for column, group in zip(st.columns(4), distribution_groups):
    column.metric(group, f'{group_counts.get(group, 0):,}')

state_codes = 'AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC'.split()
selected_bridge = bridge[bridge['recall_number'].isin(selected['recall_number'])]
state_counts = selected_bridge.groupby('state_code')['recall_number'].nunique()
state_counts = state_counts.reindex(state_codes, fill_value=0).rename_axis('State').reset_index(name='Records')
if selected_bridge.empty:
    st.info('No explicitly listed states are available for this selection. See the distribution groups above.')
else:
    fig = px.choropleth(state_counts, locations='State', locationmode='USA-states',
                        color='Records', scope='usa', color_continuous_scale='Teal',
                        range_color=(0, max(1, int(state_counts['Records'].max()))))
    fig.update_traces(hovertemplate='State: %{location}<br>Recall records: %{z:,}<extra></extra>')
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=450)
    fig.update_geos(projection_scale=1, bgcolor='rgba(0,0,0,0)')
    fig.update_layout(geo=dict(domain=dict(x=[0, 1], y=[0, 1])), dragmode=False)
    show_chart(fig, fixed_map=True)
st.caption(
    f"{selected_bridge['recall_number'].nunique():,} distinct recall records mapped. "
    'A recall distributed to multiple states is counted once in each state. Adding state counts will double-count some recalls. '
    'Zero means no extracted mentions among eligible records, not no distribution.'
)
with st.expander('How distribution groups are assigned'):
    st.write('Exclusions and unknown wording go to Needs review first. Explicit nationwide wording is counted separately. Mixed-country lists are withheld for review. Remaining clear state mentions are mapped; other records have State detail unavailable.')
    st.caption('Rules are conservative text matching, not validated geographic coverage. Original descriptions are available in the record details below. All distribution counts follow the sidebar filters.')

st.divider()
st.subheader('Explore matching records')
st.caption('Choose a distribution group or state, then search within those records. These controls affect the record explorer only; sidebar filters still apply.')


def set_record_geography(value):
    st.session_state['record_geography'] = value


all_button, nationwide_button, _ = st.columns([1, 1, 3])
all_button.button('All records', on_click=set_record_geography, args=('All records',))
nationwide_button.button('Nationwide records', on_click=set_record_geography, args=('Reported nationwide',))
geo_options = ['All records'] + distribution_groups + [f'State: {code}' for code in sorted(state_codes)]
geography = st.selectbox('Reported distribution', geo_options, key='record_geography')
if geography.startswith('State: '):
    st.caption('State results include explicit state mentions only; nationwide and uncertain descriptions are excluded.')
st.caption('Click any cell in a record to read the full details below. The first record is shown by default.')
search = st.text_input('Search firm, product, recall number, or reason', placeholder='For example: milk, Listeria, or a firm name')
records = selected.copy()
if geography.startswith('State: '):
    state = geography.removeprefix('State: ')
    state_recall_numbers = bridge.loc[bridge['state_code'] == state, 'recall_number']
    records = records[records['recall_number'].isin(state_recall_numbers)]
elif geography != 'All records':
    records = records[records['distribution_group'] == geography]
records = records.sort_values(['report_date', 'recall_number'], ascending=[False, True])
if search:
    search_columns = ['recall_number', 'recalling_firm', 'product_description', 'reason_for_recall']
    matches = records[search_columns].fillna('').apply(
        lambda column: column.str.contains(search, case=False, regex=False)
    ).any(axis=1)
    records = records[matches]
records = records.reset_index(drop=True)
st.caption(f'{len(records):,} matching product recall records · {geography}')

if records.empty:
    st.info('No records match this geography and search. Change the search, choose another geography, or select All records.')
else:
    # Keep long text out of the table; show complete text in the detail panel.
    preview = records[['recall_number', 'report_date', 'recalling_firm', 'classification', 'reason_category', 'firm_state']]
    table_key = str((tuple(years), tuple(classes), tuple(reasons), geography, search))
    # The clicked cell identifies the record; shade all cells in that row.
    saved_cells = st.session_state.get(table_key, {}).get('selection', {}).get('cells', [])
    highlighted_row = saved_cells[0][0] if saved_cells else 0
    styled_preview = preview.style.apply(
        lambda row: ['background-color: #cce9e2; color: #123e37; font-weight: 600'
                     if row.name == highlighted_row else '' for _ in row],
        axis=1,
    )
    event = st.dataframe(
        styled_preview, hide_index=True, height=340, width='stretch', row_height=42,
        on_select='rerun', selection_mode='single-cell', key=table_key,
        column_config={
            'recall_number': st.column_config.TextColumn('Recall number', width=135),
            'report_date': st.column_config.DateColumn('Report date', format='YYYY-MM-DD', width=115),
            'recalling_firm': st.column_config.TextColumn('Recalling firm', width=280),
            'classification': st.column_config.TextColumn('FDA class', width=100),
            'reason_category': st.column_config.TextColumn('Reason category', width=225),
            'firm_state': st.column_config.TextColumn('Firm state', width=95),
        },
    )
    chosen_cells = event.selection.cells
    row_number = chosen_cells[0][0] if chosen_cells else 0
    record = records.iloc[row_number]
    with st.container(border=True):
        st.subheader(f"Recall {record['recall_number']}")
        st.caption(f"{record['recalling_firm']} · Reported {record['report_date']:%b %d, %Y}")
        st.write(f"**FDA classification:** {record['classification']} · **Reason category:** {record['reason_category']} · **Event ID:** {record['event_id']}")
        st.markdown('**Product description**')
        st.text(record['product_description'] or 'Not provided', wrap=True, width='stretch')
        st.markdown('**Reason for recall**')
        st.text(record['reason_for_recall'] or 'Not provided', wrap=True, width='stretch')
        st.markdown('**Distribution reported by the firm**')
        st.caption(f"Distribution group: {record['distribution_group']}")
        st.text(record['distribution_pattern'] or 'Not provided', wrap=True, width='stretch')

st.caption('Source: openFDA Food Enforcement API. Reason categories are analytical groupings, not official FDA classifications.')
