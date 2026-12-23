import streamlit as st

from charts import format_money, share_bars, show_chart
from components import action_list, card, headline, page_title, segment_table
from data import ALL_COUNTRIES, in_country, load_table

SEGMENTS = {
    "High-Value Customers": {
        "description": "All ordered at least nine times, and most bought in the last 30 days.",
        "actions": [
            "Give them a dedicated contact",
            "Offer new products to them first",
            "Get in touch when a regular order is late",
        ],
    },
    "Loyal Customers": {
        "description": "Most ordered at least six times and bought in the last 90 days.",
        "actions": [
            "Suggest product bundles to raise order value",
            "Offer volume discounts",
            "Move the biggest spenders to high-value service",
        ],
    },
    "At-Risk Customers": {
        "description": "Most ordered at least three times, but nearly all have been quiet for over 90 days.",
        "actions": [
            "Send a win-back offer on products they bought before",
            "Contact the biggest spenders personally",
            "Ask why they stopped ordering",
        ],
    },
    "Developing Customers": {
        "description": "Nearly all bought in the last 90 days, but most placed three orders or fewer.",
        "actions": [
            "Follow up soon after the latest order",
            "Recommend products that go with past purchases",
            "Offer an incentive for the next order",
        ],
    },
    "Dormant Customers": {
        "description": "Most ordered only once and have been quiet for more than six months.",
        "actions": [
            "Include them in low-cost email campaigns only",
            "Use seasonal offers to test interest",
            "Stop paid outreach if there is no response",
        ],
    },
}


def short_name(segment):
    return segment.removesuffix(" Customers")


all_customers = load_table("customers")
countries = all_customers.groupby("Country")["NetSales"].sum().sort_values(ascending=False).index

title_column, country_column = st.columns([7, 2], vertical_alignment="center")
with title_column:
    page_title("Customer segments", "Grouped by last order, number of orders and net sales, as of 10 Dec 2011")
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
    icon=":material/payments:",
    help="Sales minus returns. Orders without a customer ID are not included.",
    height="stretch",
)
metrics[2].metric(
    "High-value share of sales",
    f"{shares.loc['High-Value Customers', 'NetSales']:.1%}",
    icon=":material/workspace_premium:",
    height="stretch",
)
metrics[3].metric(
    "At-risk net sales",
    format_money(totals.loc["At-Risk Customers", "NetSales"]),
    icon=":material/notification_important:",
    help="Past net sales from customers in the At-Risk segment.",
    height="stretch",
)

share_column, profile_column = st.columns([1.15, 1])

with share_column:
    with card("segment_shares", "Share by segment", "bar_chart", ["Net sales", "Customers"]):
        show_chart(share_bars(shares.rename(index=short_name)), height=340, name="segment_shares")

with profile_column:
    with card("segment_profile", "Segment profile", "table_chart"):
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
    with card("dark_actions", "Suggested actions", "lightbulb"):
        headline(
            format_money(totals.loc[segment, "NetSales"]),
            f"net sales from {totals.loc[segment, 'Customers']:,} customers",
        )
        action_list(**SEGMENTS[segment])

with list_column:
    with card("customer_list", segment, "groups"):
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
