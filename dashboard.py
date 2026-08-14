import pandas as pd
import streamlit as st
from pathlib import Path

from visualizations.plots import (
    sales_trend,
    product_sales,
    region_donut,
    quantity_price_scatter,
    segment_bar,
    seaborn_boxplot,
    seaborn_heatmap,
)

st.set_page_config(
    page_title="Interactive Sales Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "sales_data(1).csv"


@st.cache_data
def load_data():
    df = pd.read_csv(DATA_FILE)

    df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce")
    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
    df["Price"] = pd.to_numeric(df["Price"], errors="coerce")
    df["Total_Sales"] = pd.to_numeric(df["Total_Sales"], errors="coerce")

    df = df.dropna(subset=["Date", "Total_Sales"])

    # Transaction-value customer segmentation
    q1, q2 = df["Total_Sales"].quantile([1 / 3, 2 / 3])

    df["Customer_Segment"] = pd.cut(
        df["Total_Sales"],
        bins=[-float("inf"), q1, q2, float("inf")],
        labels=["Low Spender", "Medium Spender", "High Spender"],
        include_lowest=True,
    )

    return df


df = load_data()

st.title("📊 Interactive Sales Dashboard")
st.caption(
    "Explore sales trends, customer segmentation, product performance "
    "and regional contribution."
)

# ---------------- Sidebar filters ----------------
st.sidebar.header("Dashboard Filters")

products = st.sidebar.multiselect(
    "Product",
    sorted(df["Product"].unique()),
    default=sorted(df["Product"].unique()),
)

regions = st.sidebar.multiselect(
    "Region",
    sorted(df["Region"].unique()),
    default=sorted(df["Region"].unique()),
)

min_date = df["Date"].min().date()
max_date = df["Date"].max().date()

date_range = st.sidebar.date_input(
    "Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date = pd.Timestamp(date_range[0])
    end_date = pd.Timestamp(date_range[1])
else:
    start_date = end_date = pd.Timestamp(date_range)

# ---------------- Filtering ----------------
filtered = df[
    df["Product"].isin(products)
    & df["Region"].isin(regions)
    & df["Date"].between(start_date, end_date)
].copy()

if filtered.empty:
    st.warning("No records match the selected filters.")
    st.stop()

# ---------------- KPI cards ----------------
c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Total Sales",
    f"₹{filtered['Total_Sales'].sum():,.0f}",
)

c2.metric(
    "Units Sold",
    f"{filtered['Quantity'].sum():,.0f}",
)

c3.metric(
    "Customers",
    f"{filtered['Customer_ID'].nunique():,}",
)

c4.metric(
    "Avg. Order Value",
    f"₹{filtered['Total_Sales'].mean():,.0f}",
)

st.divider()

# ---------------- Plotly charts ----------------
left, right = st.columns(2)

with left:
    st.plotly_chart(
        sales_trend(filtered),
        use_container_width=True,
    )

with right:
    st.plotly_chart(
        product_sales(filtered),
        use_container_width=True,
    )

left, right = st.columns(2)

with left:
    st.plotly_chart(
        region_donut(filtered),
        use_container_width=True,
    )

with right:
    st.plotly_chart(
        segment_bar(filtered),
        use_container_width=True,
    )

st.plotly_chart(
    quantity_price_scatter(filtered),
    use_container_width=True,
)

# ---------------- Seaborn statistical analysis ----------------
st.subheader("Statistical Analysis")

left, right = st.columns(2)

with left:
    st.pyplot(
        seaborn_boxplot(filtered),
        clear_figure=True,
    )

with right:
    st.pyplot(
        seaborn_heatmap(filtered),
        clear_figure=True,
    )

# ---------------- Download ----------------
csv_bytes = filtered.to_csv(index=False).encode("utf-8")

st.download_button(
    "⬇️ Download Filtered Data",
    data=csv_bytes,
    file_name="filtered_sales_data.csv",
    mime="text/csv",
)

# ---------------- Dashboard guide ----------------
with st.expander("Dashboard Guide & Interpretation"):

    st.markdown("""
### Sales Trend
Shows how total sales change over time. Upward movement indicates growth,
while sharp peaks or drops may represent unusual sales periods.

### Product Performance
Ranks products according to total sales. The longest bar represents the
largest revenue contributor.

### Regional Sales Share
Shows the percentage contribution of each region. A larger slice represents
a greater share of total sales.

### Customer Segmentation
Customers are grouped into Low, Medium and High Spenders using transaction-
value terciles. Because the supplied dataset contains one transaction per
customer, this is value-based segmentation rather than full RFM analysis.

### Quantity vs Sales
Shows the relationship between units sold and total sales. Hovering over
points provides additional transaction information.

### Seaborn Box Plot
Shows the sales distribution for each product. The central line represents
the median, the box represents the middle 50% of observations, and isolated
points may indicate potential outliers.

### Correlation Heatmap
Shows Pearson correlation between Quantity, Price and Total Sales.
Values near +1 indicate strong positive linear association, values near 0
indicate weak association, and negative values indicate an inverse relationship.
""")
