import pandas as pd
import streamlit as st

from charts import format_money, monthly_line, ranked_bars, show_chart
from data import load_table

HOME_COUNTRY = "United Kingdom"
ALL_COUNTRIES = "All countries"
PARTIAL_MONTH = pd.Timestamp("2011-12-01")

orders = load_table("orders")
product_sales = load_table("product_sales")
products = load_table("products").set_index("StockCode")["Description"]

months = sorted(orders["Month"].unique())
countries = orders.groupby("Country")["NetSales"].sum().sort_values(ascending=False).index

st.title("Sales Overview")

period_column, country_column = st.columns([3, 1], gap="large")
start, end = period_column.select_slider(
    "Period",
    options=months,
    value=(months[0], months[-1]),
    format_func=lambda month: f"{month:%b %Y}",
)
country = country_column.selectbox("Country", [ALL_COUNTRIES, *countries])

orders = orders[orders["Month"].between(start, end)]
product_sales = product_sales[product_sales["Month"].between(start, end)]
if country != ALL_COUNTRIES:
    orders = orders[orders["Country"] == country]
    product_sales = product_sales[product_sales["Country"] == country]

purchases = orders[~orders["IsReturn"]]
if purchases.empty:
    st.info("No sales for this selection.")
    st.stop()

net_sales = orders["NetSales"].sum()
order_count = len(purchases)

metrics = st.columns(4)
metrics[0].metric("Net sales", format_money(net_sales), help="Sales minus returns.")
metrics[1].metric("Orders", f"{order_count:,}")
metrics[2].metric(
    "Customers",
    f"{purchases['CustomerID'].nunique():,}",
    help="Customers with an ID. Guest orders are not counted.",
)
metrics[3].metric(
    "Average order value",
    format_money(net_sales / order_count),
    help="Net sales divided by orders.",
)

st.subheader("Monthly net sales")
monthly = orders.groupby("Month")["NetSales"].sum()
monthly = monthly.reindex(pd.date_range(start, end, freq="MS"), fill_value=0)
show_chart(monthly_line(monthly, PARTIAL_MONTH), height=320)
if end == PARTIAL_MONTH:
    st.caption("December 2011 covers 1–9 December only.")

top_products = product_sales.groupby("StockCode")["NetSales"].sum().nlargest(10)
top_products.index = top_products.index.map(products).str.capitalize()

if country == ALL_COUNTRIES:
    product_column, abroad_column = st.columns(2, gap="large")
else:
    product_column, abroad_column = st.container(), None

with product_column:
    st.subheader("Top 10 products")
    show_chart(ranked_bars(top_products), height=380)

if abroad_column:
    with abroad_column:
        by_country = orders.groupby("Country")["NetSales"].sum()
        st.subheader("Top 10 countries outside the UK")
        show_chart(ranked_bars(by_country.drop(HOME_COUNTRY).nlargest(10)), height=380)
        st.caption(f"The United Kingdom makes up {by_country[HOME_COUNTRY] / net_sales:.0%} of net sales.")
