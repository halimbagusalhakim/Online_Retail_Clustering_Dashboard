import streamlit as st

from components import action_list, card, headline, match_table, page_title, show_metric
from data import load_table

MATCH_LIMIT = 8

products = load_table("products")
product_sales = load_table("product_sales")
orders = load_table("orders")
rules = load_table("product_pairs")

names = products.set_index("StockCode")["Description"].str.capitalize()
prices = products.set_index("StockCode")["TypicalPrice"]
rules = rules.assign(Product=rules["StockCode"].map(names), PairedProduct=rules["PairedCode"].map(names))
rules = rules.sort_values(["Confidence", "Orders", "StockCode", "PairedCode"], ascending=[False, False, True, True])

codes = zip(rules["StockCode"], rules["PairedCode"])
pairs = rules.assign(Pair=[" ".join(sorted(pair)) for pair in codes]).drop_duplicates("Pair")
most_common = pairs.loc[pairs["Orders"].idxmax()]
strongest = pairs.loc[pairs["Lift"].idxmax()]
paired_sales = product_sales.loc[product_sales["StockCode"].isin(rules["StockCode"]), "NetSales"].sum()

page_title("Product bundling", "Products often bought in the same order, 1 Dec 2009 – 9 Dec 2011")

metrics = st.columns(4)
show_metric(
    metrics[0],
    "Product pairs",
    ":material/link:",
    f"{len(pairs):,}",
    "In at least 1% of orders",
)
show_metric(
    metrics[1],
    "Products in a pair",
    ":material/inventory_2:",
    f"{rules['StockCode'].nunique():,}",
    f"{paired_sales / product_sales['NetSales'].sum():.0%} of net sales",
)
show_metric(
    metrics[2],
    "Most common pair",
    ":material/shopping_basket:",
    f"{most_common['Orders']:,} orders",
    f"{most_common['Orders'] / (~orders['IsReturn']).sum():.1%} of all orders",
    help=f"{most_common['Product']} and {most_common['PairedProduct']}.",
)
show_metric(
    metrics[3],
    "Highest lift",
    ":material/trending_up:",
    f"{strongest['Lift']:.0f}×",
    "Compared with chance",
    help=f"{strongest['Product']} and {strongest['PairedProduct']}.",
)

options = sorted(rules["StockCode"].unique(), key=names.get)
product_column, _ = st.columns([1, 1])
code = product_column.selectbox(
    "Product", options, index=options.index(most_common["StockCode"]), format_func=names.get, key="product"
)
matches = rules[rules["StockCode"] == code]
best = matches.iloc[0]

bundle_column, match_column = st.columns([1, 2.2])

with bundle_column:
    with card("dark_bundle", "Suggested bundle", "redeem"):
        headline(f"£{prices[code] + prices[best['PairedCode']]:,.2f}", "typical price for one of each")
        action_list(
            f"{best['Product']} + {best['PairedProduct']}",
            [
                f"{best['Confidence']:.0%} of orders with the first product also include the second",
                f"Bought together in {best['Orders']:,} orders",
                f"{best['Lift']:.1f} times as often as expected by chance",
            ],
        )

with match_column:
    with card("matches", "Often bought together", "join_inner"):
        shown = matches.head(MATCH_LIMIT)
        match_table(
            shown[["PairedCode", "Orders", "Lift", "Confidence"]]
            .rename(columns={"PairedCode": "StockCode"})
            .merge(products, on="StockCode")
        )
        count = f"Top {len(shown)} of {len(matches)} matches. " if len(matches) > len(shown) else ""
        st.caption(f"{count}Also bought is the share of orders with this product that include the match.")

with card("pairs", "All product pairs", "table_chart"):
    listed = pairs[["Product", "PairedProduct", "Orders", "Confidence", "Lift"]]
    st.dataframe(
        listed.assign(Confidence=listed["Confidence"] * 100),
        hide_index=True,
        height=360,
        column_config={
            "Product": st.column_config.TextColumn("Product", width="large"),
            "PairedProduct": st.column_config.TextColumn("Bought with", width="large"),
            "Orders": st.column_config.NumberColumn("Orders together", format="localized"),
            "Confidence": st.column_config.NumberColumn("Also bought", format="%.0f%%"),
            "Lift": st.column_config.NumberColumn("Lift", format="%.1f"),
        },
    )
    st.caption("Lift is how many times as often two products are bought together as expected by chance.")
    st.download_button(
        f"Download {len(pairs):,} pairs",
        pairs.drop(columns="Pair").to_csv(index=False),
        file_name="product_pairs.csv",
        mime="text/csv",
        icon=":material/download:",
    )
