from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "processed"
TARGET = ROOT / "data" / "app"

COUNTRY_NAMES = {"EIRE": "Ireland", "RSA": "South Africa"}


def load_transactions():
    sales = pd.read_pickle(SOURCE / "sales_clean.pkl").assign(IsReturn=False)
    returns = pd.read_pickle(SOURCE / "returns_clean.pkl").assign(IsReturn=True)
    transactions = pd.concat([sales, returns], ignore_index=True)
    transactions["Country"] = transactions["Country"].replace(COUNTRY_NAMES)
    transactions["Date"] = transactions["InvoiceDate"].dt.normalize()
    transactions["Month"] = transactions["InvoiceDate"].dt.to_period("M").dt.to_timestamp()
    return transactions


def summarize_orders(transactions):
    return transactions.groupby("Invoice", as_index=False).agg(
        Date=("Date", "min"),
        Month=("Month", "min"),
        CustomerID=("Customer ID", "first"),
        Country=("Country", "first"),
        IsReturn=("IsReturn", "first"),
        NetSales=("TotalPrice", "sum"),
    )


def summarize_product_sales(transactions):
    return transactions.groupby(["StockCode", "Month", "Country"], as_index=False).agg(
        Quantity=("Quantity", "sum"),
        NetSales=("TotalPrice", "sum"),
    )


def summarize_products(transactions):
    counts = transactions.groupby(["StockCode", "IsReturn", "Description"]).size().rename("Count")
    ranked = counts.reset_index().sort_values(
        ["StockCode", "IsReturn", "Count", "Description"], ascending=[True, True, False, True]
    )
    products = ranked.drop_duplicates("StockCode")[["StockCode", "Description"]]
    products["Description"] = products["Description"].str.split().str.join(" ")
    sales = transactions[~transactions["IsReturn"]]
    prices = sales.groupby("StockCode", as_index=False).agg(TypicalPrice=("Price", "median"))
    return products.merge(prices, on="StockCode", how="left")


def summarize_customers(orders):
    segments = pd.read_pickle(SOURCE / "customer_segments.pkl").rename_axis("CustomerID").reset_index()
    purchases = orders[~orders["IsReturn"]].sort_values(["Date", "Invoice"])
    last_orders = purchases.groupby("CustomerID", as_index=False).agg(
        Country=("Country", "last"), LastOrder=("Date", "last")
    )
    customers = segments.merge(last_orders, on="CustomerID", validate="one_to_one").rename(
        columns={"Recency": "DaysSinceLastOrder", "Frequency": "Orders", "Monetary": "NetSales"}
    )
    columns = ["CustomerID", "Segment", "Country", "LastOrder", "DaysSinceLastOrder", "Orders", "NetSales"]
    return customers[columns].sort_values("NetSales", ascending=False)


def summarize_customer_products(transactions, limit=5):
    purchases = (
        transactions.rename(columns={"Customer ID": "CustomerID"})
        .dropna(subset=["CustomerID"])
        .groupby(["CustomerID", "StockCode"], as_index=False)
        .agg(Quantity=("Quantity", "sum"), NetSales=("TotalPrice", "sum"))
    )
    ranked = purchases[purchases["NetSales"] > 0].sort_values(
        ["CustomerID", "NetSales", "StockCode"], ascending=[True, False, True]
    )
    return ranked.groupby("CustomerID").head(limit)


def load_recommendations():
    recommendations = pd.read_pickle(SOURCE / "customer_recommendations.pkl")
    return recommendations.rename(columns={"Customer ID": "CustomerID"})[["CustomerID", "Rank", "StockCode"]]


def load_product_pairs(orders):
    rules = pd.read_pickle(SOURCE / "product_rules.pkl")
    rules["Orders"] = (rules["Support"] * (~orders["IsReturn"]).sum()).round().astype(int)
    pairs = rules.rename(columns={"Antecedent": "StockCode", "Consequent": "PairedCode"})
    return pairs[["StockCode", "PairedCode", "Orders", "Confidence", "Lift"]]


def main():
    transactions = load_transactions()
    orders = summarize_orders(transactions)
    tables = {
        "orders": orders,
        "product_sales": summarize_product_sales(transactions),
        "products": summarize_products(transactions),
        "customers": summarize_customers(orders),
        "customer_products": summarize_customer_products(transactions),
        "recommendations": load_recommendations(),
        "product_pairs": load_product_pairs(orders),
    }

    TARGET.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        path = TARGET / f"{name}.parquet"
        table.to_parquet(path, index=False)
        print(f"{path.name}: {len(table):,} rows, {path.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
