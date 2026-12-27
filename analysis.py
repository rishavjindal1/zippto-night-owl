"""
Zippto Night Owl reproducible cleaning and dashboard-data preparation.
Run from the project root after placing the original dataset ZIP at data/source_dataset.zip.
"""
from pathlib import Path
import zipfile, json
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent
ZIP_PATH = ROOT / "data" / "source_dataset.zip"
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)
LAUNCH = pd.Timestamp("2026-09-28 00:00:00")
CITY_MAP = {
    "bengaluru":"Bengaluru", "bangalore":"Bengaluru", "blr":"Bengaluru",
    "mumbai":"Mumbai", "bombay":"Mumbai",
    "gurugram":"Gurugram", "gurgaon":"Gurugram",
    "hyderabad":"Hyderabad", "hyd":"Hyderabad"
}

with zipfile.ZipFile(ZIP_PATH) as z:
    root = next(n.split("/")[0] for n in z.namelist() if n.endswith("orders.csv"))
    def read_csv(name): return pd.read_csv(z.open(f"{root}/{name}"))
    raw = read_csv("orders.csv")
    stores = read_csv("stores.csv")
    costs = read_csv("cost_rider_by_hour.csv")
    assignment = read_csv("experiment_assignment.csv")
    cost_sheet = json.loads(z.read(f"{root}/cost_sheet.json"))

raw["is_utc"] = raw["created_at"].astype(str).str.endswith("Z")
raw["created_ist"] = pd.NaT
utc = pd.to_datetime(raw.loc[raw.is_utc, "created_at"], utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
ist = pd.to_datetime(raw.loc[~raw.is_utc, "created_at"], errors="coerce")
raw.loc[raw.is_utc, "created_ist"] = utc
raw.loc[~raw.is_utc, "created_ist"] = ist
raw["city"] = raw["city"].str.strip().str.lower().map(CITY_MAP)
raw.to_csv(ROOT/"data"/"raw_orders.csv", index=False)

# Duplicate event rows: the same order can legitimately have a delivered row and a refund row.
dedup = raw.sort_values(["order_id", "status", "source_system"]).drop_duplicates(["order_id", "status"])
delivered = dedup[(dedup.status == "DELIVERED") & (~dedup.is_test)].copy()
refunds = dedup[(dedup.status == "REFUNDED") & (~dedup.is_test)].copy()
refunds["original_order_id"] = refunds.order_id.str.replace(r"-R$", "", regex=True)
refunds["refund_gmv"] = -refunds.gmv

delivered["hour"] = delivered.created_ist.dt.hour
delivered["period"] = np.where(delivered.hour.between(0,3), "night", "day")
delivered["since_launch"] = delivered.created_ist >= LAUNCH
stores["night_enabled"] = stores.night_enabled.astype(str).str.lower().eq("true")
cost_map = costs.set_index("hour").rider_cost_per_order
delivered["rider_cost"] = delivered.hour.map(cost_map)

refund_by_order = refunds.groupby("original_order_id").refund_gmv.sum()
delivered["refund_gmv"] = delivered.order_id.map(refund_by_order).fillna(0)
delivered["net_revenue"] = .22*(delivered.gmv-delivered.discount-delivered.refund_gmv)+delivered.delivery_fee
delivered["variable_cm"] = delivered.net_revenue-delivered.rider_cost-cost_sheet["packaging_cost_per_order"]
delivered.to_csv(ROOT/"data"/"clean_delivered_orders.csv", index=False)
refunds.to_csv(ROOT/"data"/"clean_refunds.csv", index=False)
stores.to_csv(ROOT/"data"/"stores.csv", index=False)
costs.to_csv(ROOT/"data"/"cost_rider_by_hour.csv", index=False)
assignment.to_csv(ROOT/"data"/"experiment_assignment.csv", index=False)

since = delivered[delivered.since_launch].copy()
last_day = since.created_ist.max().normalize()
nights = len(pd.date_range(LAUNCH.normalize(), last_day, freq="D"))
night_stores = stores[stores.night_enabled]
fixed_cost = len(night_stores)*nights*cost_sheet["night_store_cost_per_store_per_night_inr"]
night_orders = since[since.period=="night"]
fixed_per_order = fixed_cost/len(night_orders)
since["fixed_store_cost_alloc"] = np.where(since.period=="night", fixed_per_order, 0)
since["contribution_margin"] = since.variable_cm-since.fixed_store_cost_alloc

# Outputs used by the dashboard
since["created_ist"] = since.created_ist.astype(str)
since["date"] = pd.to_datetime(since.created_ist).dt.date.astype(str)
since["week_num"] = ((pd.to_datetime(since.created_ist)-LAUNCH).dt.days//7)+1
since["on_time"] = since.delivered_minutes <= since.promised_minutes
since.to_csv(ROOT/"data"/"dashboard_orders.csv", index=False)
print(f"Clean delivered orders (all weeks): {len(delivered):,}")
print(f"Duplicate rows removed: {len(raw)-len(dedup):,}")
print(f"UTC-stamped raw rows: {int(raw.is_utc.sum()):,}")
print(f"Night fixed costs incl. zero-order store-nights: ₹{fixed_cost:,.0f}")
print("See outputs/12_answers_with_sql.csv for the answer table.")
