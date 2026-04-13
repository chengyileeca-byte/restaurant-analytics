# Restaurant Analytics Dashboard

A POS-data-driven restaurant operations analytics dashboard built for restaurant owners (prototyped for a ramen shop). Upload your CSV sales data to generate multi-dimensional analytics: menu engineering, customer segmentation, and operations trends.

---

## Features

The dashboard is divided into three main tabs:

### Product
- Menu Engineering 4-quadrant analysis — classifies items into Stars / Plowhorses / Puzzles / Dogs by revenue and volume
- Separate analysis for main dishes and sides
- Entry-product retention ranking
- Combo mining — identifies high-frequency 2-item pairs to inform set menu design

### Customer
- New vs returning customer revenue breakdown
- Churned regulars list (configurable churn threshold)
- RFM segmentation — VIP / Potential / New / At-Risk / Lost
- VIP customer preference details
- Menu impact analysis — which items correlate with churn or retention

### Ops
- New vs returning weekly trend — stacked bar chart + revenue line chart
- Busy times heatmap — transaction volume by hour × day of week

---

## Quick Start

### Requirements

- Python 3.9+

### Install

```bash
pip install -r requirements.txt
pip install plotly
```

> `plotly` is required for chart rendering but is not included in `requirements.txt` — install it separately.

### Run (Legacy Streamlit)

```bash
streamlit run app.py
```

Open your browser at http://localhost:8501.

### Run (FastAPI + Next.js)

```bash
# Backend
cd backend
cp .env.example .env   # fill in your Supabase credentials
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend (separate terminal)
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Open your browser at http://localhost:3000.

---

## CSV Format

The uploaded CSV must include the following columns (matching the Square POS Item Sales Report export format):

| Column | Description | Example |
|--------|-------------|---------|
| Date | Transaction date | 2024/01/15 |
| Time | Transaction time | 12:30:00 |
| Item | Item name | Beef Noodle |
| Category | Category | Soup noodles |
| Qty | Quantity | 1 |
| Gross Sales | Unit price (with `$`) | $20.95 |
| Transaction ID | Order ID | ABC123 |
| Card Brand | Card type | Visa |
| PAN Suffix | Last 4 digits of card | 1234 |

**Customer tracking**: The system generates a virtual User ID from Card Brand + PAN Suffix to track return visits. Cash transactions or rows missing card info are labelled `Unknown_Guest` and can be excluded via the sidebar filter.

**Auto-cleaning rules**:
- Removes non-dish rows: containers, noodle-type modifiers, packaging items (keywords: Container, To-Go, Takeout, Noodle Type, Refill, and POS-specific modifier names)
- Removes zero-price rows (voided or complimentary items)

---

## Project Structure

```
restaurant/
├── app.py                         # Legacy Streamlit entry point
├── requirements.txt               # Root Python dependencies
├── data/
│   ├── raw/                       # Place raw CSV files here (git-ignored)
│   └── processed/
├── src/                           # Legacy Streamlit modules
│   ├── data_loader.py             # CSV loading, column cleaning, preprocessing
│   ├── modules/                   # Analytics modules
│   │   ├── menu_engineering.py
│   │   ├── combo_mining.py
│   │   ├── retention_analysis.py
│   │   ├── ltv_analysis.py
│   │   ├── churn_prediction.py
│   │   ├── new_vs_returning.py
│   │   └── daypart_migration.py
│   └── ui/                        # Streamlit UI components
│       ├── sidebar.py
│       ├── kpi_cards.py
│       ├── product_tab.py
│       ├── customer_tab.py
│       └── ops_tab.py
├── backend/                       # FastAPI + Supabase backend
│   ├── app/
│   │   ├── routers/               # API endpoints
│   │   ├── services/              # Business logic
│   │   ├── schemas/               # Pydantic models
│   │   └── utils/                 # CSV cleaning pipeline
│   ├── sql/                       # Supabase schema
│   └── .env.example               # Environment variable template
└── frontend/                      # Next.js dashboard
    ├── app/
    ├── components/dashboard/
    └── .env.example
```

---

## Analytics Modules

| Module | Purpose | Status |
|--------|---------|--------|
| menu_engineering.py | Menu Engineering 4-quadrant (Stars / Plowhorses / Puzzles / Dogs) | Done |
| combo_mining.py | High-frequency 2-item combo mining | Partial (`get_top_combos` works) |
| retention_analysis.py | Repeat-visit metrics and churned regulars list | Done |
| ltv_analysis.py | RFM segmentation and VIP preference analysis | Done |
| churn_prediction.py | Churn early warning and menu impact analysis | Partial (`analyze_menu_impact` works) |
| new_vs_returning.py | New vs returning weekly trend analysis | Done |
| daypart_migration.py | Day-part analysis and busy times heatmap | Done |

---

## Tech Stack

- **Python** — primary language
- **Streamlit** — legacy web dashboard
- **FastAPI** — REST API backend
- **Supabase** — PostgreSQL database + auth
- **Next.js** — modern React frontend
- **Pandas** — data processing
- **Plotly / Recharts** — interactive charts
- **NumPy** — numerical computation
