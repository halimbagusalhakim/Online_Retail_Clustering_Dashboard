from contextlib import contextmanager
from html import escape

import streamlit as st

from charts import format_date, format_money


@contextmanager
def card(key, title, icon, legend=()):
    entries = "".join(f"<span>{escape(entry)}</span>" for entry in legend)
    with st.container(key=f"card_{key}", height="stretch"):
        st.html(
            f'<div class="card-head"><span class="icon" aria-hidden="true">{icon}</span>{escape(title)}'
            f'<div class="legend">{entries}</div></div>'
        )
        yield


def page_title(title, note=None):
    subtitle = f'<div class="page-note">{escape(note)}</div>' if note else ""
    st.html(f'<h1 class="page-title">{escape(title)}</h1>{subtitle}')


def headline(value, note):
    st.html(f'<div class="headline">{escape(value)}<small>{escape(note)}</small></div>')


def show_metric(column, label, icon, value, note, help=None):
    column.metric(
        label, value, delta=note, delta_color="off", delta_arrow="off", icon=icon, help=help, height="stretch"
    )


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


def render_table(columns, rows):
    head = "".join(f'<th class="{style}">{title}</th>' for title, style in columns)
    body = "".join(
        "<tr>" + "".join(f'<td class="{style}">{cell}</td>' for cell, (_, style) in zip(row, columns)) + "</tr>"
        for row in rows
    )
    st.html(f'<table class="table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')


def product_cell(product):
    return f"<strong>{escape(product.Description.capitalize())}</strong><small>{escape(product.StockCode)}</small>"


def product_table(products):
    largest = products["NetSales"].max()
    render_table(
        [("Product", "text"), ("Units", "number"), ("Net sales", "number"), ("", "share")],
        [
            (
                product_cell(product),
                f"{product.Quantity:,}",
                f"<strong>{format_money(product.NetSales)}</strong>",
                track(product.NetSales, largest),
            )
            for product in products.itertuples()
        ],
    )


def recommendation_table(products):
    render_table(
        [("", "rank"), ("Product", "text"), ("Typical price", "number")],
        [
            (product.Rank, product_cell(product), f"<strong>£{product.TypicalPrice:,.2f}</strong>")
            for product in products.itertuples()
        ],
    )


def match_table(products):
    largest = products["Confidence"].max()
    render_table(
        [
            ("Product", "text"),
            ("Orders<br>together", "number"),
            ("Lift", "number"),
            ("Also<br>bought", "number"),
            ("", "share"),
        ],
        [
            (
                product_cell(product),
                f"{product.Orders:,}",
                f"{product.Lift:.1f}",
                f"<strong>{product.Confidence:.0%}</strong>",
                track(product.Confidence, largest),
            )
            for product in products.itertuples()
        ],
    )


def activity_table(orders):
    render_table(
        [("Date", "text"), ("Invoice", "text"), ("Type", "text"), ("Amount", "number")],
        [
            (
                format_date(order.Date),
                escape(order.Invoice),
                "Return" if order.IsReturn else "Order",
                f"<strong>{format_money(order.NetSales)}</strong>",
            )
            for order in orders.itertuples()
        ],
    )


def segment_table(profile):
    render_table(
        [
            ("Segment", "text"),
            ("Customers", "number"),
            ("Days since<br>last order", "number"),
            ("Orders", "number"),
            ("Net sales", "number"),
        ],
        [
            (
                f"<strong>{escape(segment.Index)}</strong>",
                f"{segment.Customers:,}",
                f"{segment.DaysSinceLastOrder:,.0f}",
                f"{segment.Orders:,.0f}",
                f"<strong>{format_money(segment.NetSales)}</strong>",
            )
            for segment in profile.itertuples()
        ],
    )


def action_list(description, actions):
    items = "".join(f"<li>{escape(action)}</li>" for action in actions)
    st.html(f'<div class="actions"><p>{escape(description)}</p><ul>{items}</ul></div>')
