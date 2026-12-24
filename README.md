<p align="center">
  <img src="docs/assets/retail.gif" width="100%" alt="Retail Sales Intelligence by Suheb Khan. Monthly sales in 2014 peaked in November." />
</p>

<h1 align="center">AI-Powered Retail Sales Intelligence<br>&amp; Real-Time Business Automation Platform</h1>

<p align="center">
  <a href="https://suheb1231.github.io/AI-Retail-Sales-Intelligence/"><img src="docs/assets/open-dashboard.svg" width="220" alt="Live Dashboard" /></a>
  <a href="https://suheb1231.github.io/AI-Retail-Sales-Intelligence/report.html"><img src="docs/assets/open-email.svg" width="220" alt="Email Report" /></a>
  <a href="#n8n-workflow-gallery"><img src="docs/assets/open-workflows.svg" width="220" alt="n8n Workflows" /></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-15344B?style=flat-square&logo=python&logoColor=FFD653" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-007D73?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/PostgreSQL-305977?style=flat-square&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/n8n-B83E55?style=flat-square&logo=n8n&logoColor=white" alt="n8n" />
  <img src="https://img.shields.io/badge/Docker-1365B4?style=flat-square&logo=docker&logoColor=white" alt="Docker" />
  <img src="https://img.shields.io/badge/Ollama-152B3A?style=flat-square&logo=ollama&logoColor=white" alt="Ollama" />
  <img src="https://img.shields.io/badge/Power%20BI-F4C952?style=flat-square&logoColor=black" alt="Power BI" />
</p>

<p align="center">
  <a href="#executive-overview">Overview</a> &nbsp;·&nbsp;
  <a href="#product-profitability">Products</a> &nbsp;·&nbsp;
  <a href="#order-review">Orders</a> &nbsp;·&nbsp;
  <a href="#system-design">Architecture</a> &nbsp;·&nbsp;
  <a href="#run-locally">Setup</a>
</p>

Which orders deserve a closer look, and where are discounts eating into profit? This project connects an order webhook to PostgreSQL, gives managers three Power BI views, and emails a daily sales brief at 09:00 IST.

**[Power BI project](dashboard/Retail.pbip)** · **[Download workflow files](workflows/public/)**

## Executive overview

![Power BI executive overview showing net sales of 3.06M, profit of 438.47K, a 14.34% margin and 5,064 orders](docs/assets/overview.png)

**West led regional profit at 164,748.45.** Technology earned an 18.30% margin, compared with 6.38% for Furniture. Use the region and category slicers in Power BI to see how the sales mix changes.

> All three screenshots show the same PostgreSQL snapshot. It combines 5,009 historical orders from 2011–2014 with 55 test orders from December 2026. There are no records for 2015–2025. The 2026 figures demonstrate the automation and should be excluded from historical trend analysis.

## Product profitability

![Power BI product profitability showing 17 sub-categories, two discount bands and regional sales, profit and units](docs/assets/products.png)

**The sales mix changes the story.** Phones lead the combined snapshot at about 99K in profit. In the historical data alone, Copiers lead at 55,617.82. Select a sub-category to see its regional breakdown, then compare the two discount bands.

## Order review

![Power BI order review with 497 flagged orders, 1,022 loss orders and 88 orders in both groups](docs/assets/orders.png)

**88 orders were both unusual in value and unprofitable.** In Power BI, select **Review** under IQR Status and **Loss** under Profit Status. Start with the largest losses in the detail table. A flag alone does not establish a loss or fraud.

## Explore the data

The screenshots above come directly from Power BI Desktop. Select any image for a larger view. To interact with the data, choose a format below.

| Format | How to use it |
|---|---|
| [Live Dashboard](https://suheb1231.github.io/AI-Retail-Sales-Intelligence/) | Explore three interactive dashboard pages with Year, Region, Segment and Category filters. Includes light and dark themes. No installation required. |
| [Three-page viewer](docs/viewer.html) | Download the HTML file, then load your own CSV with headers from the [read-only export](docs/export_dashboard.sql). Data stays in your browser session. |
| [Power BI Desktop](dashboard/Retail.pbip) | Keep the report and semantic model folders together. Connect to PostgreSQL to use DirectQuery, slicers and cross-filtering. |

## Business findings

**Historical baseline** · 2011–2014 · 9,994 line items · 5,009 orders · amounts in source units

The review below excludes all test orders. Recalculating the IQR thresholds on this smaller population gives 459 flags. The combined snapshot above has 497.

| Question | Finding | Management action |
|---|---|---|
| Where is profit strongest? | Copiers led sub-categories with 55,617.82 in profit. | Check regional demand and available stock before expanding inventory. |
| Where are losses concentrated? | Tables recorded a net loss of 17,725.48. | Review the largest discounted orders by product mix and cost before changing discount limits. |
| Which orders need review? | 459 of 5,009 orders fell outside the sales fences (9.16%). | Check quantities and negotiated terms against order records. |
| How common were losses? | 1,022 orders had negative total profit. | Prioritize orders with the largest losses and examine line-level margins. |

The discount comparison alone cannot establish why those sales lost money. An unusual order can still be profitable.

## System design

![Retail automation architecture showing the n8n webhook, PostgreSQL, Power BI and the daily sales report](docs/assets/architecture.png)

The webhook and scheduled report run independently. New orders can appear in an open Power BI page before the next daily email. A separate error workflow handles failed executions when configured.

| Workflow | Nodes | Responsibility |
|---|---:|---|
| [Order ingestion](workflows/public/order_ingestion.json) | 6 | Authenticate, validate, preview or save an order line and respond to the caller |
| [Sales analytics](workflows/public/sales_analytics.json) | 10 | Calculate KPIs, identify new flags, generate commentary and deliver the report |
| [Failure alerts](workflows/public/failure_alerts.json) | 2 | Send an email when a linked production workflow fails |

## n8n workflow gallery

These diagrams follow the exported workflows. Select a workflow title to inspect its sanitized JSON.

### 01 · [Real-time order ingestion](workflows/public/order_ingestion.json)

The webhook checks each order line before it reaches PostgreSQL. Invalid requests return a validation result. A database error has its own response.

![Order validation, database write and response paths](docs/assets/order_ingestion.png)

### 02 · [Sales intelligence and alert history](workflows/public/sales_analytics.json)

A scheduled or manual run reads sales, calculates metrics and checks for previously reported orders. The email goes out before the final decision to record new alerts.

![Daily and manual reporting paths through PostgreSQL, FastAPI, Ollama and email](docs/assets/sales_analytics.png)

### 03 · [Failure alerts](workflows/public/failure_alerts.json)

Both primary workflows can use this shared error workflow. When a linked production run fails, it sends a separate notification for investigation.

![Error trigger connected to the failure email](docs/assets/failure_alerts.png)

## Automated email report

[Read the full email snapshot](https://suheb1231.github.io/AI-Retail-Sales-Intelligence/report.html) · [Explore the dashboard](https://suheb1231.github.io/AI-Retail-Sales-Intelligence/)

The 09:00 IST workflow sends a management summary even when there are no new alerts. In the 23 December 2026 snapshot, 497 orders fell outside the sales thresholds. All had already appeared in alert history. Of those orders, 88 lost money.

[![Email report highlights with sales, regional profit and order review](docs/assets/email-report.png)](https://suheb1231.github.io/AI-Retail-Sales-Intelligence/report.html)

The preview summarizes the email. The linked copy preserves the report tables and management actions, with email headers removed and order IDs replaced by ranks. Totals include 55 test orders from 2026.

## How the metrics and alerts work

- Sales and profit are sums of line amounts. The sales column already includes quantity.
- Orders count distinct order IDs. An order can span multiple categories.
- Margin is total profit divided by total sales. Average order value is sales divided by distinct orders.
- PostgreSQL totals each order before computing Q1 and Q3. Orders outside the interval from Q1 − 1.5 × IQR to Q3 + 1.5 × IQR are flagged for review. Fewer than five orders gives a small-sample status.
- The alert history distinguishes a previously reported order from a newly flagged one. A first alert can refer to a historical order.
- Python and SQL calculate the metrics. Qwen 2.5 1.5B runs locally through Ollama to draft commentary. Review AI recommendations against the numbers.

## Verification

| Snapshot | Distinct orders | Sales | Profit | Margin |
|---|---:|---:|---:|---:|
| Historical baseline | 5,009 | 2,297,200.86 | 286,397.02 | 12.47% |
| Before the 50-order test | 5,014 | 2,557,700.86 | 338,467.02 | 13.21% |
| After the 50-order test | 5,064 | 3,057,700.86 | 438,467.02 | 14.34% |

**Test result** · The 50 synthetic orders added 500,000 in sales and 100,000 in profit. The open report updated automatically. These test totals describe a local automation run and are excluded from the historical findings.

### What was tested on Windows

- A dry run returned a preview without writing a record. A conflicting order date was rejected.
- A production webhook accepted test orders without the n8n editor open.
- The Power BI report refreshed through DirectQuery with automatic page refresh enabled.
- A short test schedule delivered an updated report by email. The schedule was returned to 9 AM.
- The n8n SQLite snapshot passed its integrity check. Full n8n disaster recovery and unattended backup runs still need separate verification.

## Run locally

Start with the [offline demo](docs/demo.html) if you only want to explore the results. For the full setup, use a test environment and credentials you control.

### 1 · Prepare Python and the data

Local development used Python 3.14.7 and PostgreSQL 18. Run from the repository root in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Supply your own authorized CSV at `data/Superstore.csv`. The source CSV is excluded pending redistribution permission. The loader reads these headers.

```text
Row ID,Order ID,Order Date,Region,Segment,Category,Sub-Category,Sales,Quantity,Discount,Profit
```

Use a unique integer row ID and one date per order ID. Dates use DD/MM/YY and discounts range from 0 to 1. Check the file before any database write.

```powershell
.\.venv\Scripts\python.exe scripts/load.py --check
```

### 2 · Load a test database and start the API

Create an empty PostgreSQL database named `ai_sales_demo` first. These examples use port 5433. Adjust the port and user for your installation. Put `psql` on PATH or provide its path with `--psql`.

**The apply command writes to PostgreSQL.** [load.sql](database/load.sql) updates matching row IDs and replaces the reporting view. Use a separate test database.

```powershell
.\.venv\Scripts\python.exe scripts/load.py ai_sales_demo --port 5433 --apply
.\.venv\Scripts\python.exe -m uvicorn combined_api:app --app-dir backend --host 127.0.0.1 --port 8000
```

Check `GET /health` and review `POST /superstore` at `http://127.0.0.1:8000/docs`. The [configuration template](.env.example) documents settings. It does not automatically configure n8n or load a dotenv file.

### 3 · Connect n8n, Ollama and Power BI

1. Start n8n in Docker with persistent storage. Install Ollama and run `ollama pull qwen2.5:1.5b`.
2. Import the three [sanitized workflows](workflows/public/). Keep them inactive during configuration.
3. Set up PostgreSQL, SMTP and webhook header authentication using your own n8n credentials. Point database connections at the test database. Replace all example email addresses.
4. Verify that n8n can reach FastAPI and Ollama. Docker Desktop on Windows uses `host.docker.internal` for host services. Check ports 8000 and 11434. Keep unauthenticated services off the public internet.
5. Assign the failure-alert workflow in both primary workflows. Verify the Asia/Kolkata timezone and daily schedule. Test with your own inbox before publishing.
6. Open `dashboard/Retail.pbip` with both adjacent project directories intact. Update the PostgreSQL connection to your test database and enable automatic page refresh on each required DirectQuery page.

### 4 · Preview a webhook order without saving it

After configuring header authentication and publishing ingestion, use `POST /webhook/superstore-order` with `Content-Type: application/json` and your private `X-API-Key` header. Choose unused identifiers.

```json
{
  "row_id": 9000001,
  "order_id": "DEMO-9000001",
  "order_date": "2026-12-01",
  "region": "West",
  "segment": "Corporate",
  "category": "Technology",
  "subcategory": "Phones",
  "sales": 500,
  "qty": 2,
  "discount": 0.1,
  "profit": 70,
  "dry_run": true
}
```

Verify `status = preview` and `written = false` before testing any write.

## Operating limits

The tested system runs locally. Scheduled reports require an awake host, running services and email connectivity. Power BI Desktop refreshes the active report page. An always-on cloud deployment is planned.

---

**[Suheb Khan](https://github.com/suheb1231)** · Data analytics, business intelligence and automation
