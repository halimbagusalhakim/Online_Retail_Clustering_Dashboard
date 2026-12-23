from pathlib import Path

import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "app"


@st.cache_data
def load_table(name):
    return pd.read_parquet(DATA_DIR / f"{name}.parquet")
