# Online Retail Customer Dashboard

Customer segmentation, product recommendations and a data assistant for a UK online gift shop, built on two years of real transactions.

![Sales overview](docs/images/overview.png)

## Key findings

- **449 customers (8%) generate 55% of net sales.** They order often and most recently.
- **1,342 customers are at risk.** They have spent £1.88M in total, but half of them have not ordered for more than eight months.
- **28% of customers ordered only once.**
- **Sales are highest from September to November** in both years, ahead of Christmas.
- **533 product pairs appear together in at least 1% of orders,** which makes them candidates for bundles.

## Dashboard

| Page | What it answers |
|---|---|
| Overview | How are sales doing compared with the year before? |
| Customer segments | Who are the most valuable customers, and who is drifting away? |
| Customer detail | What does this customer buy, and what should we offer next? |
| Product bundling | Which products sell together? |
| Data assistant | Any other question about the data, in English or Indonesian |

### Customer segments

![Customer segments](docs/images/customer_segments.png)

### Customer detail

![Customer detail](docs/images/customer_detail.png)

### Product bundling

![Product bundling](docs/images/product_bundling.png)

### Data assistant

![Data assistant](docs/images/data_assistant.png)

## Method

### Data

[Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) has 1,067,371 rows from 1 December 2009 to 9 December 2011. Cleaning removed duplicate rows, non-product codes such as postage and bank charges, and sales with an invalid quantity or price. Returns are kept separately and subtracted from sales.

### Segmentation

Customers are grouped with K-Means on three features: days since the last order, number of orders and net sales. The features are log-transformed and scaled because a few customers spend far more than the rest.

| Segment | Customers | Days since last order | Orders | Net sales per customer | Share of sales |
|---|---:|---:|---:|---:|---:|
| High-Value | 449 | 9 | 24 | £9,696 | 54.8% |
| Loyal | 1,282 | 30 | 8 | £2,775 | 26.7% |
| At-Risk | 1,342 | 258 | 4 | £1,074 | 11.5% |
| Developing | 1,135 | 30 | 2 | £557 | 4.4% |
| Dormant | 1,624 | 416 | 1 | £233 | 2.6% |

Days, orders and net sales are medians.

**Why five groups?** Two groups score best on silhouette (0.44, against 0.35 for five), but they are too broad to act on. Five groups separate the small high-value group from other loyal customers and stay stable when the model is trained on random 70% samples (adjusted Rand index 0.92).

With five groups, K-Means also scored higher than hierarchical clustering (0.27) and a Gaussian mixture (0.20). Methods from three published papers are compared in [notebook 05](notebooks/05_clustering_experiments.ipynb).

### Recommendations

A gradient boosting model ranks products each customer has not bought yet. Its candidates come from item similarity, [EASE](https://arxiv.org/abs/1905.03375) and recent sales trends. It was tested on three later 90-day periods that it had not been trained on.

The table covers customers who bought something new in each period. It shows how many of them bought at least one of their ten recommended products:

| Test period starts | Best sellers | EASE | Ranking model |
|---|---:|---:|---:|
| 14 March 2011 | 40.3% | 49.6% | **50.2%** |
| 12 June 2011 | 41.7% | 45.2% | **51.2%** |
| 10 September 2011 | 27.4% | 46.0% | **53.6%** |

### Data assistant

The assistant is a LangGraph workflow that uses Gemini to understand the question and choose a tool. The numbers come from the data, not from the model.

```mermaid
flowchart LR
    Q[Question] --> S{Sort question}
    S -->|greeting, unclear or off topic| R[Short reply]
    S -->|about the data| C[Choose tool]
    C --> T[Run tool]
    T --> C
    C --> N{Check numbers}
    N -->|supported| A[Answer]
    N -->|not supported| C
    N -->|still not supported| F[Say it cannot answer]
```

- Ready-made tools cover sales, products, segments, customers and bundles.
- Other questions use a read-only SQL query. The page shows the query and asks the user to check it.
- Every number in an answer must match a tool result or the conversation. If not, the assistant rewrites the answer once, then says it cannot answer reliably.

**Evaluation:** 30 questions in English and Indonesian cover correct numbers, tool choice, follow-up questions, missing data and off-topic requests. The first run passed 28. After clarifying one tool description and correcting one answer key that was too strict, all 30 passed. The same questions were used to find these problems, so this is a regression test and not an estimate of accuracy on new questions. The median response took 2.8 seconds and the slowest 26.6 seconds.

## Run it locally

Tested with Python 3.11.

```bash
git clone https://github.com/halimbagusalhakim/Online_Retail_Clustering_Dashboard.git
cd Online_Retail_Clustering_Dashboard
python -m venv .venv
```

Activate the environment with `.venv\Scripts\activate` on Windows or `source .venv/bin/activate` on macOS and Linux, then:

```bash
pip install -r requirements.txt
streamlit run app/main.py
```

The prepared data is included, so the four dashboard pages work straight away. The data assistant needs a [Gemini API key](https://aistudio.google.com/apikey) in a `.env` file in the project folder:

```
GOOGLE_API_KEY=your_key
```

Optional scripts:

- `python scripts/evaluate_chatbot.py` runs the 30 evaluation questions.
- `python scripts/build_product_embeddings.py` adds embeddings for product search. The included file covers 1,600 of 4,699 product names, which make up 89% of sales. The rest are matched by words.

To rerun the notebooks, put `online_retail_II.xlsx` in `data/raw/` and install `jupyter matplotlib openpyxl scikit-learn scipy torch`. Run them in order, then run `python scripts/build_app_data.py`. The notebook headings are in Indonesian.

## Project structure

```
app/           Streamlit dashboard and data assistant
data/app/      Prepared tables used by the dashboard
evaluation/    Test questions and results for the assistant
notebooks/     Cleaning, analysis, clustering and recommendations
scripts/       Data preparation and evaluation
```

## Limitations

- About 23% of sales rows have no customer ID. They count towards total sales but not towards the segments.
- The data has no costs or stock levels, so profit cannot be measured.
- The suggested actions are ideas based on each segment's behaviour and have not been tested in a campaign.

## Data source

Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D. Licensed under CC BY 4.0.
