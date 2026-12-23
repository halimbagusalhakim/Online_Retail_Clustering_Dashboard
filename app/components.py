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


def page_title(title, note):
    st.html(f'<h1 class="page-title">{escape(title)}</h1><div class="page-note">{escape(note)}</div>')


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
        '<table class="table"><thead><tr><th>Product</th><th class="number">Units</th>'
        f'<th class="number">Net sales</th><th class="share"></th></tr></thead><tbody>{rows}</tbody></table>'
    )


def segment_table(profile):
    rows = "".join(
        f"<tr><td><strong>{escape(segment.Index)}</strong></td>"
        f'<td class="number">{segment.Customers:,}</td>'
        f'<td class="number">{segment.DaysSinceLastOrder:,.0f}</td>'
        f'<td class="number">{segment.Orders:,.0f}</td>'
        f'<td class="number"><strong>{format_money(segment.NetSales)}</strong></td></tr>'
        for segment in profile.itertuples()
    )
    st.html(
        '<table class="table"><thead><tr><th>Segment</th><th class="number">Customers</th>'
        '<th class="number">Days since<br>last order</th><th class="number">Orders</th>'
        f'<th class="number">Net sales</th></tr></thead><tbody>{rows}</tbody></table>'
    )


def action_list(description, actions):
    items = "".join(f"<li>{escape(action)}</li>" for action in actions)
    st.html(f'<div class="actions"><p>{escape(description)}</p><ul>{items}</ul></div>')
