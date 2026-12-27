# Zippto Night Owl — Data Analyst Project

## Business question
Are late-night orders (00:00–04:00 IST) making or losing money?

## Project contents
- `app.py` — Streamlit dashboard.
- `analysis.py` — reproducible data cleaning and dashboard-data preparation pipeline.
- `sql/answers.sql` — SQL answer queries for all 12 business questions.
- `data/dashboard_orders.csv.gz` — gzip-compressed cleaned delivered orders since launch, dashboard-ready.
- `outputs/12_answers_with_sql.csv` — answer table with SQL for all 12 questions.
- `outputs/` — data-quality audit, city/day-night/experiment summaries, forecast and daytime cross-shopping bonus analysis.

## Key results
- Clean delivered orders (all 16 weeks): 316,981.
- Night share since launch: 16.89%.
- Night contribution margin: -₹24.36/order; day: ₹94.88/order.
- Night repeat rate: 85.72%.
- Daytime cross-shopping bonus: 86.31% of customers with a night order also placed at least one daytime order (7,740 of 8,968).
- Free delivery increased night orders per assigned user by 14.85%, but reduced contribution margin/order by about ₹24.70 versus control.
- Hyderabad had the most negative night contribution margin/order (-₹54.67).

## Definitions and methodology
- Night = order created from 00:00 through 03:59 IST.
- Since launch = 28 Sep 2026 00:00 IST onward.
- Delivered-order analysis excludes test orders and cancelled/refund event rows.
- Duplicate event rows are removed using `(order_id, status)`; refund rows have an `-R` suffix and are linked to the original delivered order.
- UTC timestamps ending in `Z` are converted to Asia/Kolkata; naive timestamps are treated as IST.
- City spellings are standardized to Bengaluru, Mumbai, Gurugram and Hyderabad.
- Contribution margin/order = [22% × (GMV − discount − linked refunded GMV) + delivery fee − rider cost − ₹7 packaging − applicable night-store cost] / delivered orders.
- Night-store fixed cost includes all night-enabled store-nights since launch, including store-nights with zero orders: 16 stores × 56 nights × ₹2,300 = ₹2,060,800.
- The experiment denominator is every assigned customer, including customers with zero night orders.

## Run locally
1. Install Python 3.10+.
2. Install dependencies: `pip install -r requirements.txt`
3. Run dashboard: `streamlit run app.py`

## Publish
Create a public GitHub repository, upload the project files, then deploy `app.py` using Streamlit Community Cloud. Set the repository root as the app directory. The report PDF is in the project folder.

## Limitations
- The 4-week forecast is a simple linear trend from eight post-launch weeks, intended as a directional planning aid rather than a high-confidence prediction.
- Statistical tests are exploratory. Order frequency is measured at assigned-customer level; order-level AOV and margin tests do not fully model repeated orders per customer.

## Submission description
See `submission_description.txt` for the three-line description to paste into the project form. `CFO_memo.pdf` is the standalone one-page memo and `12_answers.pdf` is the one-page answer sheet.

## GitHub and dashboard publishing checklist
1. Create a **public** GitHub repository after the brief unlock date requirement is satisfied.
2. Upload the contents of this project folder (keep the `data/`, `outputs/` and `sql/` folders).
3. Open Streamlit Community Cloud, connect GitHub, choose this repository, set the main file to `app.py`, and deploy.
4. Test the deployed dashboard in a private/incognito browser window. The app should open without login.
5. Use the public repository URL, the deployed Streamlit URL, and the public `report.pdf` link in the submission form. The standalone `CFO_memo.pdf` and `12_answers.pdf` are supporting documents.
