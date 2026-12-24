import numpy as np
import pandas as pd
from langchain_google_genai._common import GoogleGenerativeAIError

from data import load_table
from embeddings import embed_query
from segments import SEGMENTS, short_name

MAX_ROWS = 20
MONTH_FORMAT = "%Y-%m"
SALES_GROUPS = ["month", "year", "country"]
PRODUCT_RANKINGS = {"net_sales": "NetSales", "quantity": "Quantity"}
CUSTOMER_RANKINGS = {
    "net_sales": "NetSales",
    "orders": "Orders",
    "days_since_last_order": "DaysSinceLastOrder",
}


def choose(value, options, label):
    matches = {option.casefold(): option for option in options}
    choice = matches.get(str(value).strip().casefold())
    if choice is None:
        raise ValueError(f"Unknown {label} '{value}'. Available: {', '.join(options)}.")
    return choice


def match_country(country):
    return choose(country, sorted(load_table("orders")["Country"].unique()), "country")


def match_segment(segment):
    name = str(segment).strip()
    if not name.casefold().endswith(" customers"):
        name = f"{name} Customers"
    return choose(name, list(SEGMENTS), "segment")


def parse_month(month):
    try:
        return pd.to_datetime(month, format=MONTH_FORMAT)
    except ValueError:
        raise ValueError(f"Month '{month}' must look like 2011-03.") from None


def match_period(start_month, end_month):
    months = load_table("orders")["Month"]
    first, last = months.min(), months.max()
    start = parse_month(start_month) if start_month else first
    end = parse_month(end_month) if end_month else last
    if min(start, end) < first or max(start, end) > last:
        raise ValueError(f"The data covers {first:{MONTH_FORMAT}} to {last:{MONTH_FORMAT}} only.")
    if start > end:
        raise ValueError("The start month is after the end month.")
    return start, end


def describe_period(start, end):
    last_day = min(end + pd.offsets.MonthEnd(0), load_table("orders")["Date"].max())
    return {"first_day": f"{start:%Y-%m-%d}", "last_day": f"{last_day:%Y-%m-%d}"}


def limit_rows(limit):
    return max(1, min(int(limit), MAX_ROWS))


def money(value):
    return round(float(value), 2)


def product_names():
    return load_table("products").set_index("StockCode")["Description"].str.capitalize()


def summarize_sales(orders):
    purchases = orders[~orders["IsReturn"]]
    net_sales = orders["NetSales"].sum()
    return {
        "net_sales": money(net_sales),
        "orders": len(purchases),
        "customers": int(purchases["CustomerID"].nunique()),
        "average_order_value": money(net_sales / len(purchases)) if len(purchases) else None,
    }


def get_sales(country=None, start_month=None, end_month=None, group_by=None):
    start, end = match_period(start_month, end_month)
    orders = load_table("orders")
    orders = orders[orders["Month"].between(start, end)]
    if country:
        country = match_country(country)
        orders = orders[orders["Country"] == country]
    result = {
        "country": country or "All countries",
        "period": describe_period(start, end),
        "currency": "GBP",
        **summarize_sales(orders),
    }
    if group_by:
        group_by = choose(group_by, SALES_GROUPS, "group")
        labels = {
            "month": orders["Month"].dt.strftime(MONTH_FORMAT),
            "year": orders["Date"].dt.year.astype(str),
            "country": orders["Country"],
        }[group_by]
        rows = [{group_by: label, **summarize_sales(group)} for label, group in orders.groupby(labels)]
        if group_by == "country":
            rows.sort(key=lambda row: row["net_sales"], reverse=True)
        result["groups"] = rows
    return result


def get_top_products(country=None, start_month=None, end_month=None, rank_by="net_sales", limit=10):
    start, end = match_period(start_month, end_month)
    ranking = PRODUCT_RANKINGS[choose(rank_by, list(PRODUCT_RANKINGS), "ranking")]
    sales = load_table("product_sales")
    sales = sales[sales["Month"].between(start, end)]
    if country:
        country = match_country(country)
        sales = sales[sales["Country"] == country]
    totals = sales.groupby("StockCode", as_index=False)[["Quantity", "NetSales"]].sum()
    totals = totals[totals[ranking] > 0].sort_values([ranking, "StockCode"], ascending=[False, True])
    names = product_names()
    return {
        "country": country or "All countries",
        "period": describe_period(start, end),
        "currency": "GBP",
        "products": [
            {
                "stock_code": row.StockCode,
                "product": names[row.StockCode],
                "quantity": int(row.Quantity),
                "net_sales": money(row.NetSales),
            }
            for row in totals.head(limit_rows(limit)).itertuples()
        ],
    }


def get_segments(segment=None, country=None):
    customers = load_table("customers")
    if country:
        country = match_country(country)
        customers = customers[customers["Country"] == country]
    names = [match_segment(segment)] if segment else list(SEGMENTS)
    total_sales = customers["NetSales"].sum()
    rows = []
    for name in names:
        members = customers[customers["Segment"] == name]
        row = {
            "segment": short_name(name),
            "description": SEGMENTS[name]["description"],
            "suggested_actions": SEGMENTS[name]["actions"],
            "customers": len(members),
            "net_sales": money(members["NetSales"].sum()),
        }
        if len(members):
            row |= {
                "share_of_net_sales_percent": round(float(members["NetSales"].sum() / total_sales * 100), 1),
                "median_net_sales": money(members["NetSales"].median()),
                "median_orders": float(members["Orders"].median()),
                "median_days_since_last_order": float(members["DaysSinceLastOrder"].median()),
            }
        rows.append(row)
    return {"country": country or "All countries", "currency": "GBP", "segments": rows}


def find_customers(
    segment=None, country=None, min_days_since_last_order=None, rank_by="net_sales", limit=10
):
    ranking = CUSTOMER_RANKINGS[choose(rank_by, list(CUSTOMER_RANKINGS), "ranking")]
    customers = load_table("customers")
    if segment:
        customers = customers[customers["Segment"] == match_segment(segment)]
    if country:
        customers = customers[customers["Country"] == match_country(country)]
    if min_days_since_last_order is not None:
        customers = customers[customers["DaysSinceLastOrder"] >= min_days_since_last_order]
    ranked = customers.sort_values([ranking, "CustomerID"], ascending=[False, True])
    return {
        "matching_customers": len(customers),
        "total_net_sales": money(customers["NetSales"].sum()),
        "currency": "GBP",
        "customers": [
            {
                "customer_id": int(row.CustomerID),
                "segment": short_name(row.Segment),
                "country": row.Country,
                "net_sales": money(row.NetSales),
                "orders": int(row.Orders),
                "last_order": f"{row.LastOrder:%Y-%m-%d}",
                "days_since_last_order": int(row.DaysSinceLastOrder),
            }
            for row in ranked.head(limit_rows(limit)).itertuples()
        ],
    }


def get_customer(customer_id):
    customers = load_table("customers").set_index("CustomerID")
    try:
        customer_id = int(customer_id)
        customer = customers.loc[customer_id]
    except (KeyError, ValueError):
        raise ValueError(f"Customer '{customer_id}' is not in the data.") from None
    orders = load_table("orders")
    purchases = orders[(orders["CustomerID"] == customer_id) & ~orders["IsReturn"]]
    bought = load_table("customer_products")
    bought = bought[bought["CustomerID"] == customer_id].sort_values("NetSales", ascending=False)
    recommended = load_table("recommendations")
    recommended = recommended[recommended["CustomerID"] == customer_id].sort_values("Rank")
    names = product_names()
    return {
        "customer_id": customer_id,
        "segment": short_name(customer["Segment"]),
        "country": customer["Country"],
        "currency": "GBP",
        "net_sales": money(customer["NetSales"]),
        "orders": int(customer["Orders"]),
        "average_order_value": money(customer["NetSales"] / customer["Orders"]),
        "first_order": f"{purchases['Date'].min():%Y-%m-%d}",
        "last_order": f"{customer['LastOrder']:%Y-%m-%d}",
        "days_since_last_order": int(customer["DaysSinceLastOrder"]),
        "most_bought_products": [
            {
                "stock_code": row.StockCode,
                "product": names[row.StockCode],
                "quantity": int(row.Quantity),
                "net_sales": money(row.NetSales),
            }
            for row in bought.itertuples()
        ],
        "recommended_products": [
            {"stock_code": code, "product": names[code]} for code in recommended["StockCode"]
        ],
    }


def match_words(products, words):
    names = products["Description"].str.casefold()
    matches = pd.concat([names.str.contains(word, regex=False) for word in words], axis=1).all(axis=1)
    return products[matches].sort_values(["NetSales", "StockCode"], ascending=[False, True])


def match_meaning(products, query, limit):
    embeddings = load_table("product_embeddings")
    similarity = np.vstack(embeddings["Embedding"]).astype(np.float32) @ embed_query(query)
    scores = pd.Series(similarity, index=embeddings["Description"])
    products = products.assign(Similarity=products["Description"].map(scores))
    ranked = products.sort_values(["Similarity", "NetSales"], ascending=False).dropna(subset=["Similarity"])
    not_embedded = match_words(products[products["Similarity"].isna()], query.split()).head(limit // 2)
    return pd.concat([ranked.head(limit - len(not_embedded)), not_embedded])


def search_products(query, limit=5):
    words = str(query).casefold().split()
    if not words:
        raise ValueError("Enter a product name or stock code.")
    limit = limit_rows(limit)
    totals = load_table("product_sales").groupby("StockCode")[["Quantity", "NetSales"]].sum()
    products = load_table("products").join(totals, on="StockCode")
    found = products[products["StockCode"].str.casefold() == " ".join(words)]
    matched_by = "stock code"
    if found.empty:
        try:
            found = match_meaning(products, " ".join(words), limit)
            matched_by = "meaning"
        except (FileNotFoundError, GoogleGenerativeAIError):
            found = match_words(products, words)
            matched_by = "words"
    return {
        "matched_by": matched_by,
        "currency": "GBP",
        "products": [
            {
                "stock_code": row.StockCode,
                "product": row.Description.capitalize(),
                "typical_price": None if pd.isna(row.TypicalPrice) else money(row.TypicalPrice),
                "quantity": int(row.Quantity),
                "net_sales": money(row.NetSales),
            }
            for row in found.head(limit).itertuples()
        ],
    }


def get_bundles(stock_code, limit=5):
    names = product_names()
    code = str(stock_code).strip().upper()
    if code not in names.index:
        raise ValueError(f"Stock code '{stock_code}' is not in the data. Search for the product first.")
    prices = load_table("products").set_index("StockCode")["TypicalPrice"]
    pairs = load_table("product_pairs")
    pairs = pairs[pairs["StockCode"] == code].sort_values(
        ["Confidence", "Orders", "PairedCode"], ascending=[False, False, True]
    )
    return {
        "stock_code": code,
        "product": names[code],
        "currency": "GBP",
        "matching_products": len(pairs),
        "often_bought_with": [
            {
                "stock_code": row.PairedCode,
                "product": names[row.PairedCode],
                "orders_together": int(row.Orders),
                "also_bought_percent": round(float(row.Confidence) * 100, 1),
                "lift": round(float(row.Lift), 1),
                "typical_price_for_both": money(prices[code] + prices[row.PairedCode]),
            }
            for row in pairs.head(limit_rows(limit)).itertuples()
        ],
    }
