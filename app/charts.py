import pandas as pd
import plotly.graph_objects as go
import streamlit as st

NAVY = "#1F3A5F"
SURFACE = "#FCFBF8"
TEXT = "#22303F"
MUTED = "#6B7480"
GRID = "#E9E5DC"
FONT = "Source Sans, Source Sans Pro, sans-serif"


def format_money(value):
    sign = "-" if value < 0 else ""
    value = abs(value)
    if value >= 999_500:
        return f"{sign}£{value / 1e6:,.2f}M"
    if value >= 10_000:
        return f"{sign}£{value / 1e3:,.0f}k"
    return f"{sign}£{value:,.0f}"


def show_chart(figure, height):
    figure.update_layout(
        height=height,
        margin=dict(l=0, t=8, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, color=MUTED, size=14),
        showlegend=False,
        hoverlabel=dict(bgcolor="white", bordercolor=GRID, font=dict(family=FONT, color=TEXT, size=14)),
    )
    st.plotly_chart(figure, theme=None, width="stretch", config={"displayModeBar": False})


def monthly_line(monthly, partial_month):
    complete = monthly[monthly.index != partial_month]
    figure = go.Figure()
    if partial_month in monthly.index:
        tail = monthly.iloc[-2:]
        figure.add_scatter(
            x=tail.index,
            y=tail,
            mode="lines",
            line=dict(color=NAVY, width=2, dash="dot"),
            hoverinfo="skip",
        )
        figure.add_scatter(
            x=[partial_month],
            y=[monthly[partial_month]],
            mode="markers",
            marker=dict(size=9, color=SURFACE, line=dict(color=NAVY, width=2)),
            customdata=[format_money(monthly[partial_month])],
            hovertemplate="1–9 Dec 2011<br><b>%{customdata}</b><extra></extra>",
        )
    figure.add_scatter(
        x=complete.index,
        y=complete,
        mode="lines+markers",
        line=dict(color=NAVY, width=2),
        marker=dict(size=8, color=NAVY),
        customdata=[format_money(value) for value in complete],
        hovertemplate="%{x|%b %Y}<br><b>%{customdata}</b><extra></extra>",
    )
    figure.update_layout(margin_r=0)
    padding = pd.Timedelta(days=15)
    figure.update_xaxes(
        range=[monthly.index[0] - padding, monthly.index[-1] + padding],
        dtick="M1" if len(monthly) <= 13 else "M3",
        tickformat="%b\n%Y",
        showgrid=False,
        linecolor=GRID,
        automargin=True,
        fixedrange=True,
    )
    figure.update_yaxes(
        tickprefix="£",
        tickformat="~s",
        ticksuffix="  ",
        nticks=5,
        gridcolor=GRID,
        zeroline=False,
        rangemode="tozero",
        automargin=True,
        fixedrange=True,
    )
    return figure


def ranked_bars(values):
    values = values.iloc[::-1]
    positions = list(range(len(values)))
    figure = go.Figure(
        go.Bar(
            x=values,
            y=positions,
            orientation="h",
            width=0.6,
            marker=dict(color=NAVY, cornerradius=4),
            text=[format_money(value) for value in values],
            textposition="outside",
            textfont=dict(color=TEXT),
            cliponaxis=False,
            customdata=values.index,
            hovertemplate="%{customdata}<br><b>%{text}</b><extra></extra>",
        )
    )
    figure.update_layout(margin_r=56)
    figure.update_xaxes(visible=False, range=[min(0, values.min() * 1.25), values.max()], fixedrange=True)
    figure.update_yaxes(
        tickvals=positions,
        ticktext=[f"{name}  " for name in values.index],
        tickfont=dict(color=TEXT),
        showgrid=False,
        zeroline=False,
        automargin=True,
        fixedrange=True,
    )
    return figure
