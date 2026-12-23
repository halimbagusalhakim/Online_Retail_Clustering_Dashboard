import pandas as pd
import streamlit as st

from charts import (
    customer_line,
    format_money,
    monthly_bars,
    share_donut,
    show_chart,
    weekday_bars,
)
from components import card, headline, market_list, product_table
from data import load_table

HOME_COUNTRY = "United Kingdom"
ALL_COUNTRIES = "All countries"
PARTIAL_MONTH = pd.Timestamp("2011-12-01")
LAST_12_MONTHS = (pd.Timestamp("2010-12-01"), pd.Timestamp("2011-11-01"))
ONE_YEAR = pd.DateOffset(years=1)
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def format_month(month):
    return f"{month:%b %Y}"


def format_period(start, end):
    return format_month(start) if start == end else f"{format_month(start)} – {format_month(end)}"


def set_period(start, end):
    st.session_state.update(start_month=start, end_month=end)


def in_country(table, country):
    return table if country == ALL_COUNTRIES else table[table["Country"] == country]


def summarize(orders):
    purchases = orders[~orders["IsReturn"]]
    net_sales = orders["NetSales"].sum()
    return {
        "net_sales": net_sales,
        "orders": len(purchases),
        "customers": purchases["CustomerID"].nunique(),
        "average_order": net_sales / len(purchases) if len(purchases) else 0,
    }


all_orders = load_table("orders")
all_product_sales = load_table("product_sales")
months = [pd.Timestamp(month) for month in sorted(all_orders["Month"].unique())]
countries = all_orders.groupby("Country")["NetSales"].sum().sort_values(ascending=False).index

if "start_month" not in st.session_state:
    set_period(*LAST_12_MONTHS)
start = st.session_state.start_month
end = max(start, st.session_state.end_month)
set_period(start, end)
last_day = min(end + pd.offsets.MonthEnd(0), all_orders["Date"].max())
has_previous = start - ONE_YEAR >= months[0]

title_column, country_column, period_column = st.columns([5, 2, 2], vertical_alignment="center")
with title_column:
    note = (
        f"Compared with {format_period(start - ONE_YEAR, end - ONE_YEAR)}"
        if has_previous
        else "No year-earlier data for the full period"
    )
    st.html(f'<h1 class="page-title">Sales overview</h1><div class="page-note">{note}</div>')
country = country_column.selectbox("Country", [ALL_COUNTRIES, *countries], label_visibility="collapsed")
with period_column.popover(
    format_period(start, end), icon=":material/calendar_month:", width="stretch", key="period_menu"
):
    with st.container(horizontal=True):
        st.selectbox("From", months, key="start_month", format_func=format_month)
        st.selectbox(
            "To",
            [month for month in months if month >= start],
            key="end_month",
            format_func=format_month,
        )
    with st.container(horizontal=True):
        st.button("Last 12 months", on_click=set_period, args=LAST_12_MONTHS)
        st.button("All data", on_click=set_period, args=(months[0], months[-1]))

period_orders = all_orders[all_orders["Date"].between(start, last_day)]
orders = in_country(period_orders, country)
purchases = orders[~orders["IsReturn"]]
if purchases.empty:
    st.info("No sales for this selection.")
    st.stop()

previous_orders = None
if has_previous:
    previous_orders = in_country(
        all_orders[all_orders["Date"].between(start - ONE_YEAR, last_day - ONE_YEAR)], country
    )

current = summarize(orders)
previous = summarize(previous_orders) if has_previous else {}


def show_metric(column, key, label, icon, value, help=None):
    baseline = previous.get(key, 0)
    column.metric(
        label,
        value,
        delta=f"{current[key] / baseline - 1:+.1%}" if baseline > 0 else None,
        delta_description="vs last year" if baseline > 0 else None,
        icon=icon,
        help=help,
        height="stretch",
    )


metrics = st.columns(4)
show_metric(
    metrics[0],
    "net_sales",
    "Net sales",
    ":material/payments:",
    format_money(current["net_sales"]),
    help="Sales minus returns.",
)
show_metric(metrics[1], "orders", "Orders", ":material/receipt_long:", f"{current['orders']:,}")
show_metric(
    metrics[2],
    "customers",
    "Customers",
    ":material/group:",
    f"{current['customers']:,}",
    help="Customers with an ID. Guest orders are not counted.",
)
show_metric(
    metrics[3],
    "average_order",
    "Average order value",
    ":material/shopping_bag:",
    format_money(current["average_order"]),
    help="Net sales divided by orders.",
)

selected_months = pd.date_range(start, end, freq="MS")
sales_column, country_card_column = st.columns([2.6, 1])

with sales_column:
    legend = [format_period(start, end), format_period(start - ONE_YEAR, end - ONE_YEAR)] if has_previous else []
    with card("monthly_sales", "Net sales by month", "bar_chart", legend):
        monthly = orders.groupby("Month")["NetSales"].sum().reindex(selected_months, fill_value=0)
        previous_monthly = None
        if has_previous:
            previous_monthly = previous_orders.groupby("Month")["NetSales"].sum()
            previous_monthly.index = previous_monthly.index + ONE_YEAR
            previous_monthly = previous_monthly.reindex(selected_months, fill_value=0)
        show_chart(monthly_bars(monthly, previous_monthly), height=370, name="monthly_sales")
        if end == PARTIAL_MONTH:
            st.caption("December 2011 covers 1–9 December only.")

with country_card_column:
    with card("countries", "Sales by country", "public"):
        by_country = period_orders.groupby("Country")["NetSales"].sum()
        focus = HOME_COUNTRY if country == ALL_COUNTRIES else country
        show_chart(share_donut(focus, by_country[focus] / by_country.sum()), height=170, name="country_share")
        market_list("Largest markets outside the UK", by_country.drop(HOME_COUNTRY).nlargest(4))

product_column, weekday_column, customer_column = st.columns([2, 1.3, 1.3])

with product_column:
    with card("products", "Top products", "inventory_2"):
        product_sales = in_country(all_product_sales, country)
        product_sales = product_sales[product_sales["Month"].between(start, end)]
        top_products = (
            product_sales.groupby("StockCode", as_index=False)[["Quantity", "NetSales"]]
            .sum()
            .nlargest(5, "NetSales")
            .merge(load_table("products"), on="StockCode")
        )
        top_products["Description"] = top_products["Description"].str.capitalize()
        product_table(top_products)

with weekday_column:
    with card("weekdays", "Orders by weekday", "calendar_view_week"):
        by_weekday = purchases["Date"].dt.day_name().value_counts().reindex(WEEKDAYS, fill_value=0)
        show_chart(weekday_bars(by_weekday), height=330, name="weekday_orders")

with customer_column:
    with card("dark_customers", "Active customers", "group"):
        customers = purchases.groupby("Month")["CustomerID"].nunique().reindex(selected_months, fill_value=0)
        complete = customers[customers.index != PARTIAL_MONTH]
        average = (complete if len(complete) else customers).mean()
        headline(f"{average:,.0f}", "average per month")
        show_chart(customer_line(customers), height=250, name="monthly_customers")
