from typing import Literal

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from query import run_query
from tools import (
    find_customers,
    get_bundles,
    get_customer,
    get_sales,
    get_segments,
    get_top_products,
    search_products,
)

Segment = Literal["High-Value", "Loyal", "At-Risk", "Developing", "Dormant"]
Country = Field(None, description="Country name in English, such as United Kingdom or Germany. Leave out for all countries.")
StartMonth = Field(None, description="First month, like 2011-01. Leave out for the start of the data.")
EndMonth = Field(None, description="Last month, like 2011-12. Leave out for the end of the data.")
Limit = Field(10, description="How many rows to return, at most 20.")


class SalesInput(BaseModel):
    country: str | None = Country
    start_month: str | None = StartMonth
    end_month: str | None = EndMonth
    group_by: Literal["month", "year", "country"] | None = Field(None, description="Also split the totals.")


class TopProductsInput(BaseModel):
    country: str | None = Country
    start_month: str | None = StartMonth
    end_month: str | None = EndMonth
    rank_by: Literal["net_sales", "quantity"] = "net_sales"
    limit: int = Limit


class SegmentsInput(BaseModel):
    segment: Segment | None = Field(None, description="Leave out for all five segments.")
    country: str | None = Country


class FindCustomersInput(BaseModel):
    segment: Segment | None = None
    country: str | None = Country
    min_days_since_last_order: int | None = Field(None, description="Only customers quiet for at least this many days.")
    rank_by: Literal["net_sales", "orders", "days_since_last_order"] = "net_sales"
    limit: int = Limit


class CustomerInput(BaseModel):
    customer_id: int


class SearchProductsInput(BaseModel):
    query: str = Field(description="Product name or description in English, or a stock code.")
    limit: int = Field(5, description="How many products to return, at most 20.")


class BundlesInput(BaseModel):
    stock_code: str = Field(description="Stock code from search_products or another result.")
    limit: int = Field(5, description="How many matches to return, at most 20.")


class QueryInput(BaseModel):
    sql: str = Field(description="One SQLite SELECT statement that returns at most 20 rows.")


DEFINITIONS = [
    (get_sales, SalesInput, "Net sales, orders, customers and average order value for a country and period."),
    (get_top_products, TopProductsInput, "Best-selling products for a country and period."),
    (get_segments, SegmentsInput, "Size, sales, typical behaviour and suggested actions of customer segments."),
    (find_customers, FindCustomersInput, "Rank, count and list customers, such as the biggest or most frequent buyers, by segment, country and time since their last order."),
    (get_customer, CustomerInput, "One customer's profile, most bought products and recommended products."),
    (search_products, SearchProductsInput, "Find products by meaning, with price, quantity sold and net sales."),
    (get_bundles, BundlesInput, "Products often bought in the same order as one product."),
    (run_query, QueryInput, "Run a read-only SQL query. Only for questions that no other tool can answer."),
]

TOOLS = [
    StructuredTool.from_function(function, args_schema=schema, description=description)
    for function, schema, description in DEFINITIONS
]
