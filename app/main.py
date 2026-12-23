import streamlit as st

st.set_page_config(page_title="Online Retail Dashboard", layout="wide")

pages = [
    st.Page("views/overview.py", title="Overview", default=True),
]

st.navigation(pages, position="top").run()
