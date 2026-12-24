import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from langchain_google_genai._common import GoogleGenerativeAIError

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "app"))

from embeddings import embed_names

DATA_DIR = ROOT / "data" / "app"
TARGET = DATA_DIR / "product_embeddings.parquet"
NAMES_PER_MINUTE = 100
MAX_ATTEMPTS = 4


def load_names():
    products = pd.read_parquet(DATA_DIR / "products.parquet")
    sales = pd.read_parquet(DATA_DIR / "product_sales.parquet").groupby("StockCode")["NetSales"].sum()
    ranked = products.assign(NetSales=products["StockCode"].map(sales)).sort_values(
        ["NetSales", "StockCode"], ascending=[False, True]
    )
    return ranked["Description"].drop_duplicates()


def embed_batch(names):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return embed_names([name.capitalize() for name in names]).astype(np.float16)
        except GoogleGenerativeAIError as error:
            if "PerDay" in str(error):
                sys.exit("Daily limit reached. Run the script again tomorrow to continue.")
            if attempt == MAX_ATTEMPTS:
                raise
            time.sleep(60)


def main():
    names = load_names()
    table = pd.DataFrame({"Description": [], "Embedding": []})
    if TARGET.exists():
        table = pd.read_parquet(TARGET)
        table = table[table["Description"].isin(names)]
    missing = names[~names.isin(table["Description"])].tolist()
    for start in range(0, len(missing), NAMES_PER_MINUTE):
        if start:
            time.sleep(60)
        batch = missing[start : start + NAMES_PER_MINUTE]
        rows = pd.DataFrame({"Description": batch, "Embedding": list(embed_batch(batch))})
        table = pd.concat([table, rows], ignore_index=True)
        table.to_parquet(TARGET, index=False)
        print(f"{len(table):,} of {len(names):,} names", flush=True)
    print(f"{TARGET.name}: {len(table):,} rows, {TARGET.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
