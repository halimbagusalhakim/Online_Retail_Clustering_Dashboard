import streamlit as st

from charts import format_money, share_bars, show_chart
from components import action_list, card, headline, page_title, segment_table
from data import ALL_COUNTRIES, in_country, load_table
from segments import SEGMENTS, short_name

all_customers = load_table("customers")
countries = all_customers.groupby("Country")["NetSales"].sum().sort_values(ascending=False).index

title_column, country_column = st.columns([7, 2], vertical_alignment="center")
with title_column:
    page_title("Customer segments", "Based on last order, order count and net sales")
country = country_column.selectbox("Country", [ALL_COUNTRIES, *countries], label_visibility="collapsed")

customers = in_country(all_customers, country)
totals = customers.groupby("Segment").agg(Customers=("CustomerID", "size"), NetSales=("NetSales", "sum"))
totals = totals.reindex(list(SEGMENTS), fill_value=0)
shares = totals / totals.sum()

metrics = st.columns(4)
metrics[0].metric(
    "Customers",
    f"{len(customers):,}",
    icon=":material/group:",
    help="Customers with an ID and positive net sales.",
    height="stretch",
)
metrics[1].metric(
    "Net sales",
    format_money(totals["NetSales"].sum()),
    icon=":material/currency_pound:",
    help="Sales minus returns. Orders without a customer ID are not included.",
    height="stretch",
)
metrics[2].metric(
    "High-value share of sales",
    f"{shares.loc['High-Value Customers', 'NetSales']:.1%}",
    icon=":material/percent:",
    height="stretch",
)
metrics[3].metric(
    "At-risk net sales",
    format_money(totals.loc["At-Risk Customers", "NetSales"]),
    icon=":material/schedule:",
    help="Past net sales from customers in the At-Risk segment. Days since the last order are counted to 10 Dec 2011.",
    height="stretch",
)

share_column, profile_column = st.columns([1.15, 1])

with share_column:
    with card("segment_shares", "Share by segment", "align_horizontal_left", ["Net sales", "Customers"]):
        show_chart(share_bars(shares.rename(index=short_name)), height=340, name="segment_shares")

with profile_column:
    with card("segment_profile", "Segment profile", "table_rows"):
        profile = customers.groupby("Segment")[["DaysSinceLastOrder", "Orders", "NetSales"]].median()
        profile.insert(0, "Customers", totals["Customers"])
        segment_table(profile.reindex([segment for segment in SEGMENTS if segment in profile.index]).rename(short_name))
        st.caption("Days, orders and net sales are the median per customer.")

segment = (
    st.segmented_control(
        "Segment", list(SEGMENTS), default="High-Value Customers", format_func=short_name, key="segment"
    )
    or "High-Value Customers"
)

action_column, list_column = st.columns([1, 2.2])

with action_column:
    with card("dark_actions", "Suggested actions", "checklist"):
        headline(
            format_money(totals.loc[segment, "NetSales"]),
            f"net sales from {totals.loc[segment, 'Customers']:,} customers",
        )
        action_list(**SEGMENTS[segment])

with list_column:
    with card("customer_list", segment, "group"):
        members = customers.loc[
            customers["Segment"] == segment, ["CustomerID", "Country", "LastOrder", "Orders", "NetSales"]
        ]
        if members.empty:
            st.info("No customers in this segment for the selected country.")
        else:
            st.dataframe(
                members,
                hide_index=True,
                height=300,
                column_config={
                    "CustomerID": st.column_config.NumberColumn("Customer ID", format="%d"),
                    "LastOrder": st.column_config.DateColumn("Last order", format="D MMM YYYY"),
                    "Orders": st.column_config.NumberColumn("Orders", format="localized"),
                    "NetSales": st.column_config.NumberColumn("Net sales (£)", format="localized"),
                },
            )
            st.download_button(
                f"Download {len(members):,} customers",
                members.to_csv(index=False),
                file_name=f"{segment.lower().replace(' ', '_').replace('-', '_')}.csv",
                mime="text/csv",
                icon=":material/download:",
            )
