from contextlib import contextmanager
from html import escape

import streamlit as st

from charts import format_money


@contextmanager
def card(key, title, icon, legend=()):
    entries = "".join(f"<span>{escape(entry)}</span>" for entry in legend)
    with st.container(key=f"card_{key}", height="stretch"):
        st.html(
            f'<div class="card-head"><span class="icon" aria-hidden="true">{icon}</span>{escape(title)}'
            f'<div class="legend">{entries}</div></div>'
        )
        yield


def headline(value, note):
    st.html(f'<div class="headline">{escape(value)}<small>{escape(note)}</small></div>')


def track(value, largest):
    width = max(value, 0) / largest * 100 if largest > 0 else 0
    return f'<span class="track"><i style="width:{width:.1f}%"></i></span>'


def market_list(title, sales):
    rows = "".join(
        f'<div class="market"><span>{escape(country)}</span><strong>{format_money(value)}</strong>'
        f"{track(value, sales.max())}</div>"
        for country, value in sales.items()
    )
    st.html(f'<div class="markets-title">{escape(title)}</div>{rows}')


def product_table(products):
    largest = products["NetSales"].max()
    rows = "".join(
        f"<tr><td><strong>{escape(product.Description)}</strong><small>{escape(product.StockCode)}</small></td>"
        f'<td class="number">{product.Quantity:,}</td>'
        f'<td class="number"><strong>{format_money(product.NetSales)}</strong></td>'
        f'<td class="share">{track(product.NetSales, largest)}</td></tr>'
        for product in products.itertuples()
    )
    st.html(
        '<table class="products"><thead><tr><th>Product</th><th class="number">Units</th>'
        f'<th class="number">Net sales</th><th class="share"></th></tr></thead><tbody>{rows}</tbody></table>'
    )
