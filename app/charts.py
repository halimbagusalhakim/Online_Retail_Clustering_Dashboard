import pandas as pd
import plotly.graph_objects as go
import streamlit as st

INK = "#151C33"
MUTED = "#66708A"
GRID = "#E9ECF4"
ACCENT = "#3350C4"
TINT = "#A9B7EC"
WASH = "#E6EAF8"
FONT = "Plus Jakarta Sans, sans-serif"
CONFIG = {"displayModeBar": False, "locales": {"en": {"format": {"currency": ["£", ""]}}}}


def format_money(value):
    sign = "-" if value < 0 else ""
    value = abs(value)
    if value >= 999_500:
        return f"{sign}£{value / 1e6:,.2f}M"
    if value >= 10_000:
        return f"{sign}£{value / 1e3:,.0f}k"
    return f"{sign}£{value:,.0f}"


def format_date(date):
    return f"{date.day} {date:%b %Y}"


def show_chart(figure, height, name):
    figure.update_layout(
        height=height,
        margin=dict(l=0, r=0, t=8, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, color=MUTED, size=12),
        showlegend=False,
        hoverlabel=dict(bgcolor=INK, bordercolor=INK, font=dict(family=FONT, color="white", size=13)),
    )
    figure.update_xaxes(fixedrange=True)
    figure.update_yaxes(fixedrange=True)
    st.plotly_chart(figure, theme=None, width="stretch", key=name, config=CONFIG)


def month_axis(figure, months):
    padding = pd.Timedelta(days=16)
    within_year = len(months) <= 13
    figure.update_xaxes(
        range=[months[0] - padding, months[-1] + padding],
        dtick="M1" if within_year else "M3",
        tickformat="%b" if within_year else "%b\n%Y",
        showgrid=False,
        automargin=True,
    )


def monthly_bars(current, previous=None):
    notes = [f"{month:%b %Y}  <b>{format_money(value)}</b>" for month, value in current.items()]
    figure = go.Figure()
    if previous is not None:
        notes = [
            f"{note}<br>{month - pd.DateOffset(years=1):%b %Y}  {format_money(value)}"
            for note, (month, value) in zip(notes, previous.items())
        ]
        figure.add_bar(x=previous.index, y=previous, marker=dict(color=TINT, cornerradius=5))
    figure.add_bar(x=current.index, y=current, marker=dict(color=ACCENT, cornerradius=5))
    figure.update_traces(customdata=notes, hovertemplate="%{customdata}<extra></extra>")
    figure.update_layout(barmode="group", bargap=0.32, bargroupgap=0.1)
    month_axis(figure, current.index)
    figure.update_yaxes(
        tickformat="$~s", ticksuffix="  ", nticks=5, gridcolor=GRID, zeroline=False, automargin=True
    )
    return figure


def share_donut(name, share):
    share = min(max(share, 0), 1)
    figure = go.Figure(
        go.Pie(
            values=[share, 1 - share],
            labels=[name, "Other countries"],
            hole=0.8,
            sort=False,
            direction="clockwise",
            textinfo="none",
            marker=dict(colors=[ACCENT, WASH], line=dict(color="white", width=2)),
            hovertemplate="%{label}<br><b>%{percent}</b><extra></extra>",
        )
    )
    figure.add_annotation(
        text=f"<span style='font-size:26px;color:{INK}'><b>{share:.0%}</b></span><br>{name}", showarrow=False
    )
    return figure


def weekday_bars(orders):
    peak = orders.max()
    figure = go.Figure(
        go.Bar(
            x=[day[:3] for day in orders.index],
            y=orders,
            marker=dict(color=[ACCENT if value == peak else TINT for value in orders], cornerradius=5),
            text=[f"{value:,}" if value == peak else "" for value in orders],
            textposition="outside",
            textfont=dict(color=INK, size=13),
            constraintext="none",
            cliponaxis=False,
            customdata=orders.index,
            hovertemplate="%{customdata}<br><b>%{y:,} orders</b><extra></extra>",
        )
    )
    figure.update_layout(bargap=0.3)
    figure.update_xaxes(showgrid=False, automargin=True)
    figure.update_yaxes(visible=False, range=[0, peak * 1.12])
    return figure


def customer_line(customers):
    figure = go.Figure(
        go.Scatter(
            x=customers.index,
            y=customers,
            mode="lines+markers",
            line=dict(color=TINT, width=2.5),
            marker=dict(size=7, color="white"),
            hoverlabel=dict(bgcolor="white", bordercolor="white", font=dict(color=INK)),
            hovertemplate="%{x|%b %Y}<br><b>%{y:,} customers</b><extra></extra>",
        )
    )
    month_axis(figure, customers.index)
    figure.update_xaxes(dtick="M6" if len(customers) > 13 else "M3", tickfont=dict(color="#B4BEDC"))
    figure.update_yaxes(visible=False, rangemode="tozero")
    return figure


def share_bars(shares):
    shares = shares.iloc[::-1]
    figure = go.Figure()
    for column, color in [("Customers", TINT), ("NetSales", ACCENT)]:
        figure.add_bar(
            x=shares[column],
            y=shares.index,
            orientation="h",
            marker=dict(color=color, cornerradius=5),
            text=[f"{value:.0%}" for value in shares[column]],
            textposition="outside",
            textfont=dict(color=INK, size=13),
            constraintext="none",
            cliponaxis=False,
            hovertemplate=f"%{{y}}<br><b>%{{x:.1%}}</b> of {'customers' if column == 'Customers' else 'net sales'}"
            "<extra></extra>",
        )
    figure.update_layout(barmode="group", bargap=0.32, bargroupgap=0.12)
    figure.update_xaxes(visible=False, range=[0, max(shares.max().max() * 1.22, 0.01)])
    figure.update_yaxes(tickfont=dict(color=INK, size=13), ticksuffix="   ", showgrid=False, automargin=True)
    return figure
