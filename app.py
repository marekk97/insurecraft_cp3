"""Pagila Rentals: the entrypoint, and the router between pages.

Run from this folder:  python -m streamlit run app.py
"""
import streamlit as st
import plotly.express as px

from db import run_query

st.markdown("""
<style>
[data-testid="stMetric"] {
    background-color: #0F172A;
    border-radius: 12px;
    padding: 16px;
}
[data-testid="stMetric"] * { color: #FFFFFF !important; }
</style>
""", unsafe_allow_html=True)

st.set_page_config(page_title="Claims Summary", layout="wide")

px.defaults.width = 800
px.defaults.height = 450

st.image('Images/Logo.png')

# Filter queries
REGIONS = """
    SELECT DISTINCT region 
    FROM w5_g2.claims_summary cs
    WHERE region IS NOT NULL
    ORDER BY region ASC;
"""
PERILS = """
    SELECT DISTINCT peril 
    FROM w5_g2.claims_summary cs
    WHERE peril IS NOT NULL
    ORDER BY peril ASC;
"""
DATE_RANGE = """
    SELECT 
        MIN(reported_date) AS first_day, 
        MAX(reported_date) AS last_day
    FROM w5_g2.claims_summary cs;
"""

# Headline queries
KPIS_TOTAL_PAID = """
    SELECT SUM(total_paid) AS total_paid 
    FROM w5_g2.claims_summary
    WHERE region = ANY(:regions)
    AND peril = ANY(:perils)
    AND loss_date BETWEEN :start_day AND :end_day
"""
KPIS_AVG_DAYS_OPEN = """
    SELECT Avg(days_open) AS average_days_open 
    FROM w5_g2.claims_summary cs 
    WHERE status IN ('Settled', 'Declined', 'Closed')
    AND region = ANY(:regions)
    AND peril = ANY(:perils)
    AND loss_date BETWEEN :start_day AND :end_day
"""

KPI_AVG_PAID_PER_CLAIM = """
    SELECT AVG(total_paid) AS avg_paid_per_claim
    FROM w5_g2.claims_summary cs
    WHERE region = ANY(:regions)
    AND peril = ANY(:perils)
    AND loss_date BETWEEN :start_day AND :end_day
"""

# Visualisations queries
CLAIMS_BY_YEAR = """
    SELECT 
        EXTRACT(YEAR FROM cs.loss_date::date) AS year_number,
        peril,
        COUNT(*) AS number_of_claims
    FROM w5_g2.claims_summary cs
    WHERE region = ANY(:regions)
    AND peril = ANY(:perils)    
    GROUP BY year_number, peril
    ORDER BY year_number ASC;
"""

DAYS_OPEN_BP = """
    SELECT 
        cs.peril,
        cs.days_open
    FROM w5_g2.claims_summary cs
    WHERE status IN ('Settled', 'Declined', 'Closed')
    AND region = ANY(:regions)
    AND loss_date BETWEEN :start_day AND :end_day	
"""




#filters
regions = run_query(REGIONS)["region"].to_list()
perils = run_query(PERILS)["peril"].to_list()
date_range = run_query(DATE_RANGE)
first_day, last_day = date_range["first_day"][0], date_range["last_day"][0]

with st.sidebar.form("filters"):
    st.header("Filters")
    regions_select = st.multiselect("Regions", regions, placeholder="All Regions")
    perils_select = st.multiselect("Perils", perils, placeholder="All Perils")
    start_day = st.date_input("From", first_day, min_value=first_day, max_value=last_day)
    end_day = st.date_input("To", last_day, min_value=first_day, max_value=last_day) 
    st.form_submit_button("Apply filters")

if start_day > end_day:
    st.error("The From date is after the To date.")
    st.stop()  

params = {
    "regions": regions_select or regions,  
    "perils": perils_select or perils,
    "start_day": start_day,
    "end_day": end_day,    
}


kpis_total_paid = run_query(KPIS_TOTAL_PAID, params)
kpis_avg_days_open = run_query(KPIS_AVG_DAYS_OPEN, params)
avg_paid_per_claim = run_query(KPI_AVG_PAID_PER_CLAIM, params)

claims_by_year = run_query(CLAIMS_BY_YEAR, params)

days_open_peril = run_query(DAYS_OPEN_BP, params)

#avg_paid_per_claim_region = run_query(AVG_PAID_PER_CLAIM_REGION)

 

st.title("InsuranceCraft Claims Dashboard")

st.subheader("Headline Numbers")

col1, col2, col3 = st.columns(3)
col1.metric("Total Paid", f"£{kpis_total_paid['total_paid'][0]:,.2f}", border=True)
col2.metric("Average Days Open for a claim", f"{kpis_avg_days_open['average_days_open'][0]:,.2f}", border=True)
col3.metric("Average Paid per a claim", f"{avg_paid_per_claim['avg_paid_per_claim'][0]:,.2f}", border=True)

st.divider()

fig_claims_year = px.bar(
    claims_by_year,
    x="year_number",
    y="number_of_claims",
    color="peril",
    barmode="stack",
    height=450,
)
fig_claims_year.update_xaxes(type="category")

st.subheader("Number of claims per year")
st.plotly_chart(fig_claims_year, theme=None, use_container_width=True)

st.divider()

fig_days = px.box(days_open_peril, x="peril", y="days_open")
st.subheader("Days to close a claim by peril")
st.plotly_chart(fig_days, use_container_width=True)





# st.dataframe(avg_paid_per_claim_region)

# fig = px.scatter_geo(
#     avg_paid_per_claim_region,
#     lat="lat",
#     lon="long",
#     hover_name="region",
#     size="total_paid",
#     color="total_paid", 
#     projection="natural earth",
# )

# fig.update_geos(
#     fitbounds="locations",
#     resolution=50,
# )

# fig.show()



# st.write(claims_by_year.dtypes)

# st.plotly_chart(fig, theme=None)

# st.write(claims_by_year.dtypes)
# st.dataframe(claims_by_year.head(15))

# import streamlit as st

# from db import run_query

# st.set_page_config(page_title="Pagila Rentals", page_icon="🎬", layout="wide")

# page = st.navigation([
#     st.Page("app_pages/overview.py", title="Overview", icon="📊", default=True),
#     st.Page("app_pages/films.py", title="Films", icon="🎞️"),
#     st.Page("app_pages/rental_gaps.py", title="Rental gaps", icon="⏱️"),
#     st.Page("app_pages/pipeline_health.py", title="Pipeline health", icon="🩺"),
# ])

# # Filters drawn here appear on every page and keep their values when you switch pages.
# bounds = run_query("""
#     SELECT LEAST((SELECT MIN(payment_date) FROM main.payment),
#                  (SELECT MIN(rental_date)  FROM main.rental))::date    AS first_day,
#            GREATEST((SELECT MAX(payment_date) FROM main.payment),
#                     (SELECT MAX(rental_date)  FROM main.rental))::date AS last_day
# """)
# first_day, last_day = bounds["first_day"][0], bounds["last_day"][0]
# store_ids = run_query("SELECT store_id FROM main.store ORDER BY store_id")["store_id"].tolist()

# with st.sidebar:
#     st.header("Filters")
#     picked_stores = st.multiselect("Stores", store_ids, placeholder="All stores")
#     start_day = st.date_input("From", first_day, min_value=first_day, max_value=last_day)
#     end_day = st.date_input("To", last_day, min_value=first_day, max_value=last_day)

# if start_day > end_day:
#     st.error("The From date is after the To date.")
#     st.stop()

# # Pages read the filters from session state
# st.session_state["filters"] = {
#     "stores": picked_stores or store_ids,  # nothing picked means all
#     "start_day": start_day,
#     "end_day": end_day,
# }

#page.run()
