from pathlib import Path

import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "app"
ALL_COUNTRIES = "All countries"


@st.cache_data
def load_table(name):
    return pd.read_parquet(DATA_DIR / f"{name}.parquet")


def in_country(table, country):
    return table if country == ALL_COUNTRIES else table[table["Country"] == country]
