# DataMind AI - SaaS CSV Analyzer Chatbot

`DataMind AI` is a full-stack, production-style Streamlit SaaS app with:

- Premium marketing homepage
- User authentication (signup/login)
- Persistent SQLite database
- AI-style CSV chatbot analysis
- Visual analytics workspace
- Saved analysis history per user

## Core Features

- High-converting landing page with CTAs, pricing, and testimonials
- Auth system with secure password hashing
- User dashboard with account analytics
- CSV analyzer workspace with:
  - Chat analysis assistant
  - Dataset preview and export
  - Interactive Plotly visualizations
- Persistent analysis history tracking
- Optional OpenAI-powered free-form prompt understanding with fallback engine

## Tech Stack

- Python
- Streamlit
- Pandas
- Plotly
- SQLite

## Project Structure

```bash
.
├── app.py
├── core/
│   ├── __init__.py
│   ├── analytics.py
│   ├── auth.py
│   └── db.py
├── requirements.txt
└── README.md
```

## Run Locally

```bash
cd "/Users/rasikkatoch/Desktop/chatbot"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## SaaS Flow

1. Open marketing homepage
2. Click `Start Free`
3. Create account and login
4. Upload CSV in Analyzer
5. Chat with AI and review visuals
6. Check saved query history in `History`

## OpenAI Mode (Optional)

1. In app sidebar, enable `OpenAI free-form chat`
2. Paste your OpenAI API key (`sk-...`)
3. Ask natural prompts (including complex phrasing)
4. If OpenAI fails, DataMind AI automatically uses local analytics fallback

## Free AI Options

- `Local (Free)`: Works without any API key or billing (built-in analytics engine)
- `Ollama (Free Local)`: Run an LLM on your own machine
  1. Install [Ollama](https://ollama.com/download)
  2. Run `ollama pull llama3.1:8b`
  3. Run `ollama serve`
  4. In app sidebar, choose `Ollama (Free Local)`

## CSV Operations Supported

- Overview, schema, missing values, descriptive stats
- Row operations: all rows preview, head/tail/sample, row/column count
- Filtering: numeric and text conditions (`where sales > 1000`, `where status = active`)
- Sorting and top/bottom N records
- Group-by aggregations (`sum revenue by region`, `mean profit by category`)
- Correlation and quantile/percentile requests
- Duplicate row detection
- Date trend summary (monthly grouping when date columns exist)
- Direct SQL mode:
  - `sql: select * from data limit 20`
  - `sql: select category_column, sum(numeric_column) total from data group by category_column order by total desc`
