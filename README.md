<p align="center">
  <img src="docs/assets/retail.gif" width="100%" alt="Retail Sales Intelligence by Suheb Khan. Monthly sales in 2014 peaked in November." />
</p>

<h1 align="center">AI-Powered Retail Sales Intelligence<br>&amp; Real-Time Business Automation Platform</h1>

<p align="center">
  <img src="https://img.shields.io/badge/Python-15344B?style=flat-square&logo=python&logoColor=FFD653" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-007D73?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/PostgreSQL-305977?style=flat-square&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/n8n-B83E55?style=flat-square&logo=n8n&logoColor=white" alt="n8n" />
  <img src="https://img.shields.io/badge/Docker-1365B4?style=flat-square&logo=docker&logoColor=white" alt="Docker" />
  <img src="https://img.shields.io/badge/Ollama-152B3A?style=flat-square&logo=ollama&logoColor=white" alt="Ollama" />
  <img src="https://img.shields.io/badge/Power%20BI-F4C952?style=flat-square&logoColor=black" alt="Power BI" />
</p>

<p align="center"><a href="#explore-the-data">Interactive demo</a> · <a href="#business-findings">Findings</a> · <a href="#system-design">Architecture</a> · <a href="#run-locally">Setup</a> · <a href="#verification">Tests</a></p>

A retail manager needs to know where sales are losing money and which orders deserve a closer look. I built a reporting system that accepts order lines through a webhook, updates a Power BI report and emails a management summary at 9 AM India time.

**The most actionable finding** was in Tables. Lines discounted by at least 30% lost 30,698.22 in total, more than offsetting the 12,972.74 earned on lines with smaller discounts.

## Explore the data

[![PostgreSQL export · Superstore dashboard preview showing sales, profit, monthly trends, region and category margins](docs/assets/overview.png)](docs/demo.html)

**[Open the demo file](docs/demo.html)** · On GitHub, choose **Download raw file**, then open it in a browser. The self-contained HTML demo uses embedded aggregates and works offline. Select **2014 → West**, click a month, then compare the lowest-profit sub-categories with **East**.

<details>
<summary>View product profitability and order review</summary>

![Profit by sub-category, region and discount](docs/assets/products.png)
![Flagged orders and losses by region](docs/assets/orders.png)

</details>

**Export snapshot** · 5,064 orders across 10,049 lines including 55 test orders in December 2026. The charts show only recorded months. There are no records for 2015–2025. These previews were rendered from the PostgreSQL export. The order review flags 497 orders, including 88 at a loss. The historical findings below exclude the test orders and use separately calculated IQR thresholds. [Download the three-tab viewer](docs/viewer.html) and open it locally to load your own CSV. Use the [read-only export](docs/export_dashboard.sql) in pgAdmin and save the results with headers. The viewer reads files locally and resets on reload.

 The [Power BI project](dashboard/Retail.pbip) connects to PostgreSQL. Its three pages cover executive performance, product profitability and order review.

## Business findings

Historical dataset · 2011–2014 · 9,994 line items · amounts in source units

| Question | Finding | Management action |
|---|---|---|
| Where is profit strongest? | Copiers led sub-categories with 55,617.82 in profit. | Check regional demand and available stock before expanding inventory. |
| Where are losses concentrated? | Tables recorded a net loss of 17,725.48. | Review the largest discounted orders by product mix and cost before changing discount limits. |
| Which orders need review? | 459 of 5,009 orders fell outside the sales fences (9.16%). | Check quantities and negotiated terms against order records. |
| How common were losses? | 1,022 orders had negative total profit. | Prioritize orders with the largest losses and examine line-level margins. |

The discount comparison alone cannot establish why those sales lost money. An unusual order can still be profitable.

## System design

```mermaid
flowchart LR
  A["Order line"] --> B["n8n webhook"]
  B --> C{"Valid?"}
  C -->|No| D["Return validation result"]
  C -->|Yes| E[("PostgreSQL")]
  E --> F["Power BI DirectQuery"]
  G["Daily at 09:00 IST"] --> H["Read sales view"]
  E --> H
  H --> I["FastAPI analysis"]
  I --> J["Check alert history"]
  J --> K["Ollama summary"]
  K --> L["HTML email"]
  L -->|New flags| M[("Alert history")]
```

The webhook and the report run independently. New orders can appear in an open Power BI page before the next daily email. A separate error workflow handles failed executions when configured.

| Workflow | Nodes | Responsibility |
|---|---:|---|
| [Order ingestion](workflows/public/order_ingestion.json) | 6 | Authenticate, validate, preview or save an order line and respond to the caller |
| [Sales analytics](workflows/public/sales_analytics.json) | 10 | Calculate KPIs, identify new flags, generate commentary and deliver the report |
| [Failure alerts](workflows/public/failure_alerts.json) | 2 | Send an email when a linked production workflow fails |

<details>
<summary><strong>How the metrics and alerts work</strong></summary>

- Sales and profit are sums of line amounts. The sales column already includes quantity.
- Orders count distinct order IDs. An order can span multiple categories.
- Margin is total profit divided by total sales. Average order value is sales divided by distinct orders.
- PostgreSQL totals each order before computing Q1 and Q3. Orders outside the interval from Q1 − 1.5 × IQR to Q3 + 1.5 × IQR are flagged for review. Fewer than five orders gives a small-sample status.
- The alert history distinguishes a previously reported order from a newly flagged one. A first alert can refer to a historical order.
- Python and SQL calculate the metrics. Qwen 2.5 1.5B runs locally through Ollama to draft commentary. Review AI recommendations against the numbers.

</details>

## Verification

| Snapshot | Distinct orders | Sales | Profit | Margin |
|---|---:|---:|---:|---:|
| Historical baseline | 5,009 | 2,297,200.86 | 286,397.02 | 12.47% |
| Before the 50-order test | 5,014 | 2,557,700.86 | 338,467.02 | 13.21% |
| After the 50-order test | 5,064 | 3,057,700.86 | 438,467.02 | 14.34% |

**Test result** · The 50 synthetic orders added 500,000 in sales and 100,000 in profit. The open report updated automatically. These test totals describe a local automation run and are excluded from the historical findings.

<details>
<summary><strong>What was tested on Windows</strong></summary>

- A dry run returned a preview without writing a record. A conflicting order date was rejected.
- A production webhook accepted test orders without the n8n editor open.
- The Power BI report refreshed through DirectQuery with automatic page refresh enabled.
- A short test schedule delivered an updated report by email. The schedule was returned to 9 AM.
- The n8n SQLite snapshot passed its integrity check. Full n8n disaster recovery and unattended backup runs still need separate verification.

</details>

## Run locally

Start with the [offline demo](docs/demo.html) if you only want to explore the results. For the full setup, use a test environment and credentials you control.

<details>
<summary><strong>1 · Prepare Python and the data</strong></summary>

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

</details>

<details>
<summary><strong>2 · Load a test database and start the API</strong></summary>

Create an empty PostgreSQL database named `ai_sales_demo` first. These examples use port 5433. Adjust the port and user for your installation. Put `psql` on PATH or provide its path with `--psql`.

**The apply command writes to PostgreSQL.** [load.sql](database/load.sql) updates matching row IDs and replaces the reporting view. Use a separate test database.

```powershell
.\.venv\Scripts\python.exe scripts/load.py ai_sales_demo --port 5433 --apply
.\.venv\Scripts\python.exe -m uvicorn combined_api:app --app-dir backend --host 127.0.0.1 --port 8000
```

Check `GET /health` and review `POST /superstore` at `http://127.0.0.1:8000/docs`. The [configuration template](.env.example) documents settings. It does not automatically configure n8n or load a dotenv file.

</details>

<details>
<summary><strong>3 · Connect n8n, Ollama and Power BI</strong></summary>

1. Start n8n in Docker with persistent storage. Install Ollama and run `ollama pull qwen2.5:1.5b`.
2. Import the three [sanitized workflows](workflows/public/). Keep them inactive during configuration.
3. Set up PostgreSQL, SMTP and webhook header authentication using your own n8n credentials. Point database connections at the test database. Replace all example email addresses.
4. Verify that n8n can reach FastAPI and Ollama. Docker Desktop on Windows uses `host.docker.internal` for host services. Check ports 8000 and 11434. Keep unauthenticated services off the public internet.
5. Assign the failure-alert workflow in both primary workflows. Verify the Asia/Kolkata timezone and daily schedule. Test with your own inbox before publishing.
6. Open `dashboard/Retail.pbip` with both adjacent project directories intact. Update the PostgreSQL connection to your test database and enable automatic page refresh on each required DirectQuery page.

</details>

<details>
<summary><strong>4 · Preview a webhook order without saving it</strong></summary>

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

</details>

## Operating limits

The tested system runs locally. Scheduled reports require an awake host, running services and email connectivity. Power BI Desktop refreshes the active report page. An always-on cloud deployment is planned.

---

**[Suheb Khan](https://github.com/suheb1231)** · Data analytics, business intelligence and automation
