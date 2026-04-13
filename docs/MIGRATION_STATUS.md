# Migration Status: Streamlit → FastAPI + Next.js

> Generated: 2026-04-13  
> Project: Ramen Shop Analytics Dashboard (Project Phoenix)  
> Migration: `app.py` + `src/` → `backend/` (FastAPI/Supabase) + `frontend/` (Next.js)

---

## Section 1: Module Inventory

The "8 Pillars of Insight" plus the recommended Module 9.

| # | Streamlit module | Feature | Backend status | Frontend status | Notes |
|---|-----------------|---------|---------------|----------------|-------|
| 1 | `churn_prediction.py::analyze_menu_impact` | Entry Product Retention | ❌ Not started | ❌ Not started | Streamlit renders in `customer_tab.py`; no `/api/v1/product/entry-retention` endpoint exists |
| 2 | `churn_detection.py` *(stubs)* + `retention_analysis.py::get_churn_list` | Churned Regulars win-back list | ✅ Done | ✅ Done | `customer_service.get_churn_list` → `GET /api/v1/customer/churn`; rendered in `CustomerRadar.tsx` |
| 3 | `combo_mining.py::get_top_combos` | Basket / Combo Mining | ❌ Not started | ❌ Not started | `get_top_combos` works in Streamlit `product_tab.py`; no backend route or frontend component |
| 4 | `ltv_analysis.py` | Customer LTV / RFM — Segments + VIP | ✅ Done | ✅ Done | `customer_service.get_rfm` → `GET /api/v1/customer/rfm`; rendered in `CustomerRadar.tsx` (segments bar + VIP table + VIP favorites) |
| 5 | `churn_prediction.py` *(stubs)* | Churn Early Warning | ❌ Not started | ❌ Not started | `compute_personal_cycle` / `flag_at_risk` are TODO stubs; no backend counterpart |
| 6 | `new_vs_returning.py::get_weekly_trends` | New vs Returning (weekly) | 🚧 In progress | 🚧 In progress | Backend has `/api/v1/customer/summary` (total new/returning revenue split) but **no weekly trend**; frontend shows donut chart in `CustomerRadar.tsx` but not the stacked weekly bar |
| 7 | `menu_engineering.py` | Menu Engineering 4-quadrant | ✅ Done | ✅ Done | `product_service.get_menu_engineering` → `GET /api/v1/product/menu-engineering`; `MenuEngineering.tsx` scatter chart with median crosshairs |
| 8 | `modifier_analysis.py` *(stubs)* | Modifier / Preference Analysis | ❌ Not started | ❌ Not started | Both Streamlit functions are TODO stubs; no backend or frontend work begun |
| 9 | `daypart_migration.py::analyze_busy_times` | Busy-Times Heatmap | ✅ Done | ✅ Done | `ops_service.get_heatmap` → `GET /api/v1/ops/heatmap`; `OpsHeatmap.tsx` custom CSS-grid heatmap *(true day-part migration cross-analysis not implemented in either version)* |

**KPI Cards** (not a pillar but part of spec): ✅ Done — `summary_service` → `GET /api/v1/sales-summary`; `KpiCards.tsx`.

---

## Section 2: Orphaned / Dead Code

### Truly dead — not imported anywhere, all logic is TODO stubs

| File | Reason |
|------|--------|
| `src/modules/churn_detection.py` | Neither `identify_regulars` nor `detect_churned` is imported anywhere. Both return empty DataFrames (`# TODO`). The actually-used churn list lives in `retention_analysis.py::get_churn_list`. |
| `src/modules/modifier_analysis.py` | Neither `extract_modifiers` nor `modifier_trend` is imported anywhere. Both return empty DataFrames (`# TODO`). |

### TODO stubs inside otherwise-used files (not safe to delete, but need work)

| File | Dead stub | Used function(s) in same file |
|------|-----------|-------------------------------|
| `src/modules/combo_mining.py` | `build_basket_matrix`, `compute_association_rules` — both `return pd.DataFrame()` | `get_top_combos` — imported by `product_tab.py` |
| `src/modules/churn_prediction.py` | `compute_personal_cycle`, `flag_at_risk` — both `return pd.DataFrame()` | `analyze_menu_impact` — imported by `customer_tab.py` |
| `src/modules/daypart_migration.py` | `assign_daypart` — implemented but never imported by any UI file | `analyze_busy_times` — imported by `ops_tab.py` |

### Already fully ported (safe to delete after migration sign-off, not today)

| File | Migrated to |
|------|-------------|
| `src/modules/menu_engineering.py` | `backend/app/services/product_service.py` |
| `src/modules/retention_analysis.py` | `backend/app/services/customer_service.py` |
| `src/modules/ltv_analysis.py` | `backend/app/services/customer_service.py` |
| `src/modules/new_vs_returning.py` | Partially — `customer_service.get_customer_summary` (summary only) |
| `src/modules/daypart_migration.py::analyze_busy_times` | `backend/app/services/ops_service.py` |
| `src/ui/kpi_cards.py` | `frontend/components/dashboard/KpiCards.tsx` |
| `src/ui/product_tab.py` | `frontend/components/dashboard/MenuEngineering.tsx` (partial) |
| `src/ui/customer_tab.py` | `frontend/components/dashboard/CustomerRadar.tsx` |
| `src/ui/ops_tab.py` | `frontend/components/dashboard/OpsHeatmap.tsx` |

---

## Section 3: Parity Gaps

Features that ARE migrated but behave differently between Streamlit and FastAPI.

### 1. Menu Engineering — median scope

**Streamlit** `product_tab.py:31–38` and `:53–58`: calls `compute_menu_metrics(df_main, dish_type="Main")` and `classify_quadrant(metrics_main)` separately for Main and Side dishes. Each dish type gets its **own** median split, so a Star in Main is ranked against other mains only.

**Backend** `product_service.py:84–85`: computes a **single global median** across all requested dish types combined (`statistics.median(volumes)`, `statistics.median(revenues)`). A low-volume Side dish could be classified differently when mains dominate the pool.

Also: Streamlit renders **two separate charts** (Main + Side); backend/frontend return one unified list, frontend renders one chart.

### 2. Churned Regulars — regular definition and churn threshold

**Spec**: regular = ≥ 3 visits AND ≥ $50 total spend; churn threshold = 45 days.

**`churn_detection.py`** (stub, lines 9–28): matches spec (params `min_visits=3, min_spend=50.0`).

**`retention_analysis.py::get_churn_list`** (the actually-used Streamlit path, line 64): uses `visit_count >= 2` only, no spend filter.

**Backend** `customer_service.py:120` / `routers/customer.py:46`: uses `>= 2` visits, no spend filter, default threshold **90 days** (vs spec's 45 days). Backend churn response also omits `favorite_item` (required by spec).

### 3. New vs Returning — revenue basis

**Streamlit** `customer_tab.py:84`: groups by `df["Price"]` (unit price × 1, ignoring Qty multiplier).

**Backend** `customer_service.py:95`: uses `r["revenue"]` (the generated column `price * qty`). For multi-quantity line items the backend figure is larger/correct.

### 4. New vs Returning — no weekly trend in backend/frontend

**Streamlit** `ops_tab.py:29–46`: renders a stacked weekly bar chart (new vs returning users per week) + revenue line, using `new_vs_returning.get_weekly_trends`.

**Backend/frontend**: only a total-period donut chart (`CustomerRadar.tsx:43–50`). The time-series breakdown (which week gained/lost regulars) is absent.

### 5. Busy Times — day-of-week extraction method

**Streamlit** `daypart_migration.py:56`: `dt.day_name()` returns full English names (Monday…Sunday).

**Backend** `ops_service.py:47` / SQL: `EXTRACT(ISODOW)` → integers 1–7, then mapped to `["Mon"…"Sun"]` abbreviations. Functionally equivalent but label format differs.

---

## Section 4: Recommended Next Migration Steps

1. **Weekly trend API (Module 6 weekly breakdown)** — Add `GET /api/v1/customer/weekly-trend` returning `{week_start, new_users, returning_users, total_revenue}[]`. Mirror `new_vs_returning.get_weekly_trends`. Add a stacked bar to `CustomerRadar.tsx`. High ROI: logic is already written in Python, just needs a new endpoint + simple Recharts `<BarChart>`.

2. **Entry retention API (Module 1)** — Add `GET /api/v1/product/entry-retention`. Port `analyze_menu_impact` from `churn_prediction.py`. This is the highest-business-value missing feature: tells the owner which dish loses new customers. Add horizontal bar chart to `MenuEngineering.tsx` or a new `EntryRetention.tsx`.

3. **Combo mining API (Module 3)** — Add `GET /api/v1/product/combos`. Port `get_top_combos`. Straightforward: no ML, just co-occurrence counting. Add a horizontal bar chart in the Product tab. Directly actionable (set-menu design).

4. **Fix churn definition parity** — Backend churn endpoint should add `min_visits=3` and `min_spend` filters to match the spec, and lower the default threshold from 90 → 45 days. Also add `favorite_item` to `ChurnedCustomer` schema (requires joining `item_name` on last transaction).

5. **Churn Early Warning (Module 5)** — Implement `compute_personal_cycle` and `flag_at_risk` (currently stubs). Add `GET /api/v1/customer/at-risk`. More complex (needs per-user interval stats) but high retention value — this is the proactive early-warning before the churn list.

6. **Modifier Analysis (Module 8)** — Only add if POS data has a `Modifiers` column. Check the data first; if modifiers exist, implement `extract_modifiers` and add backend + frontend. If not, close the module.

7. **Menu Engineering per-dish-type medians** — Fix the parity gap: backend should support `split_by_dish_type=true` query param that returns two separate result sets (Main, Side) each with independent medians, matching Streamlit behaviour.

---

## Section 5: Deletion Candidates

```bash
# src/modules/churn_detection.py
# Reason: not imported anywhere in app.py, src/ui/, or any other module.
# Both identify_regulars() and detect_churned() are TODO stubs returning empty DataFrames.
# The working churn list lives in retention_analysis.py::get_churn_list (ported to backend).

# src/modules/modifier_analysis.py
# Reason: not imported anywhere. Both extract_modifiers() and modifier_trend() are TODO
# stubs returning empty DataFrames. No Streamlit UI renders them.
```
