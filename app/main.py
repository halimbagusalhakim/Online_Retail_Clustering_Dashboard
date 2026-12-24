from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="Online Retail Dashboard",
    page_icon=":material/storefront:",
    layout="wide",
    initial_sidebar_state=240,
)
st.html(Path(__file__).with_name("style.css"))

pages = [
    st.Page("views/overview.py", title="Overview", icon=":material/home:", default=True),
    st.Page("views/customer_segments.py", title="Customer segments", icon=":material/group:"),
    st.Page("views/customer_detail.py", title="Customer detail", icon=":material/person:"),
    st.Page("views/product_bundling.py", title="Product bundling", icon=":material/shopping_basket:"),
    st.Page("views/assistant.py", title="Data assistant", icon=":material/chat:"),
]
page = st.navigation(pages, position="hidden")

with st.sidebar:
    st.html('<div class="brand">Online Retail</div>')
    for item in pages:
        state = "active" if item == page else "idle"
        with st.container(key=f"nav_{state}_{item.title.lower()}"):
            st.page_link(item, width="stretch")
    st.html(
        '<div class="source"><strong>Online Retail II</strong><br>'
        "UCI Machine Learning Repository<br>1 Dec 2009 – 9 Dec 2011</div>"
    )

page.run()
