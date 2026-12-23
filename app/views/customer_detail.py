import pandas as pd
import streamlit as st

from charts import format_date, format_money, monthly_bars, show_chart
from components import (
    action_list,
    activity_table,
    card,
    headline,
    page_title,
    product_table,
    recommendation_table,
)
from data import load_table
from segments import SEGMENTS, short_name

customers = load_table("customers").set_index("CustomerID")
customers["AverageOrder"] = customers["NetSales"] / customers["Orders"]
all_orders = load_table("orders")
products = load_table("products")

title_column, customer_column = st.columns([7, 2], vertical_alignment="center")
customer_id = customer_column.selectbox(
    "Customer", customers.index, format_func=lambda number: f"Customer {number}", label_visibility="collapsed"
)
customer = customers.loc[customer_id]
segment = customers[customers["Segment"] == customer["Segment"]]
typical = segment[["NetSales", "Orders", "AverageOrder"]].median()
orders = all_orders[all_orders["CustomerID"] == customer_id].sort_values(["Date", "Invoice"], ascending=False)
first_order = orders.loc[~orders["IsReturn"], "Date"].min()

with title_column:
    page_title("Customer detail", f"{customer['Country']}, customer since {format_date(first_order)}")


def show_metric(column, label, icon, value, note, help=None):
    column.metric(
        label, value, delta=note, delta_color="off", delta_arrow="off", icon=icon, help=help, height="stretch"
    )


days = customer["DaysSinceLastOrder"]
metrics = st.columns(4)
show_metric(
    metrics[0],
    "Net sales",
    ":material/payments:",
    format_money(customer["NetSales"]),
    f"Segment median {format_money(typical['NetSales'])}",
    help="Sales minus returns.",
)
show_metric(
    metrics[1],
    "Orders",
    ":material/receipt_long:",
    f"{customer['Orders']:,}",
    f"Segment median {typical['Orders']:,.0f}",
)
show_metric(
    metrics[2],
    "Average order value",
    ":material/shopping_bag:",
    format_money(customer["AverageOrder"]),
    f"Segment median {format_money(typical['AverageOrder'])}",
    help="Net sales divided by orders.",
)
show_metric(
    metrics[3],
    "Last order",
    ":material/event:",
    format_date(customer["LastOrder"]),
    f"{days:,} {'day' if days == 1 else 'days'} ago",
    help="Counted from 10 Dec 2011, the day after the data ends.",
)

sales_column, segment_column = st.columns([2.2, 1])

with sales_column:
    with card("customer_sales", "Net sales by month", "bar_chart"):
        months = pd.date_range(all_orders["Month"].min(), all_orders["Month"].max(), freq="MS")
        monthly = orders.groupby("Month")["NetSales"].sum().reindex(months, fill_value=0)
        show_chart(monthly_bars(monthly), height=300, name="customer_sales")
        st.caption("December 2011 covers 1–9 December only.")

with segment_column:
    with card("dark_segment", "Segment", "groups"):
        headline(short_name(customer["Segment"]), f"{len(segment):,} customers in this segment")
        action_list(**SEGMENTS[customer["Segment"]])

recommendation_column, history_column = st.columns(2)

with recommendation_column:
    with card("recommendations", "Recommended products", "recommend"):
        recommendations = load_table("recommendations")
        recommendations = recommendations[recommendations["CustomerID"] == customer_id]
        if recommendations.empty:
            st.caption("No recommendations for this customer.")
        else:
            st.caption("Products this customer has not bought yet, best match first.")
            recommendation_table(recommendations.sort_values("Rank").merge(products, on="StockCode"))

with history_column:
    with card("customer_products", "Most bought products", "inventory_2"):
        purchased = load_table("customer_products")
        purchased = purchased[purchased["CustomerID"] == customer_id]
        product_table(purchased.merge(products, on="StockCode"))
    with card("customer_orders", "Recent orders and returns", "history"):
        activity_table(orders.head(5))
