import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"

st.set_page_config(page_title="Zippto Night Owl | Analytics", page_icon="🌙", layout="wide")
st.title("🌙 Zippto Night Owl")
st.caption("Are late-night orders making or losing money? | Data Analyst project")

@st.cache_data
def load():
    d = pd.read_csv(DATA/"dashboard_orders.csv.gz", compression="gzip", parse_dates=["created_ist"])
    city = pd.read_csv(OUT/"net_gmv_by_city.csv")
    city_cm = pd.read_csv(OUT/"night_margin_by_city.csv")
    period = pd.read_csv(OUT/"day_night_metrics.csv")
    exp = pd.read_csv(OUT/"experiment_summary.csv")
    weekly = pd.read_csv(OUT/"experiment_weekly.csv")
    audit = pd.read_csv(OUT/"data_quality_audit.csv")
    forecast = pd.read_csv(OUT/"night_demand_forecast.csv")
    bonus = pd.read_csv(OUT/"daytime_cross_shopping_bonus.csv")
    return d, city, city_cm, period, exp, weekly, audit, forecast, bonus

d, city, city_cm, period, exp, weekly, audit, forecast, bonus = load()

with st.sidebar:
    st.header("Dashboard filters")
    cities = sorted(d.city.dropna().unique())
    selected_cities = st.multiselect("City", cities, default=cities)
    periods = st.multiselect("Order period", ["night","day"], default=["night","day"])
    weeks = sorted(d.week_num.dropna().unique())
    selected_weeks = st.slider("Launch week", int(min(weeks)), int(max(weeks)), (int(min(weeks)), int(max(weeks))))
    st.caption("Night = 00:00–03:59 IST. Since launch = 28 Sep 2026 onward.")

f = d[d.city.isin(selected_cities) & d.period.isin(periods) & d.week_num.between(selected_weeks[0], selected_weeks[1])].copy()
night = f[f.period=="night"]
day = f[f.period=="day"]

orders = len(f)
gmv = f.gmv.sum()
aov = f.gmv.mean() if orders else 0
cm = f.contribution_margin.sum()/orders if orders else 0
on_time = f.on_time.mean()*100 if orders else 0
refund_rate = f.refund_gmv.sum()/f.gmv.sum()*100 if f.gmv.sum() else 0

k1,k2,k3,k4,k5 = st.columns(5)
k1.metric("Delivered orders", f"{orders:,}")
k2.metric("Gross GMV", f"₹{gmv/100000:.2f}L")
k3.metric("Average order value", f"₹{aov:,.0f}")
k4.metric("Contribution / order", f"₹{cm:,.2f}")
k5.metric("On-time delivery", f"{on_time:.1f}%")

tab1,tab2,tab3,tab4,tab5 = st.tabs(["Overview","Unit economics","Experiment","Data quality & forecast","Bonus: daytime cross-shopping"])

with tab1:
    left,right = st.columns(2)
    with left:
        by_period = f.groupby("period",as_index=False).agg(orders=("order_id","count"),gmv=("gmv","sum"))
        fig=px.bar(by_period,x="period",y="orders",color="period",title="Delivered orders: night vs day",text_auto=True)
        st.plotly_chart(fig,use_container_width=True)
    with right:
        by_city=f.groupby("city",as_index=False).agg(gmv=("gmv","sum"))
        fig=px.bar(by_city,x="city",y="gmv",title="Gross GMV by city",text_auto=".2s")
        st.plotly_chart(fig,use_container_width=True)
    trend=f.groupby(["week_num","period"],as_index=False).agg(orders=("order_id","count"))
    st.plotly_chart(px.line(trend,x="week_num",y="orders",color="period",markers=True,title="Weekly delivered-order trend"),use_container_width=True)
    city_gmv=city.copy()
    st.subheader("Net GMV by city since launch")
    st.dataframe(city_gmv.style.format({"gross_gmv_inr":"₹{:,.0f}","refund_gmv_inr":"₹{:,.0f}","net_gmv_inr":"₹{:,.0f}"}),use_container_width=True,hide_index=True)

with tab2:
    st.subheader("Contribution margin by city")
    st.caption("Night fixed store costs include every night-enabled store-night, including nights with zero orders.")
    cm_city=city_cm.sort_values("night_contribution_per_order_inr")
    fig=px.bar(cm_city,x="city",y="night_contribution_per_order_inr",color="night_contribution_per_order_inr",title="Night contribution margin per order by city",text_auto=".2f")
    st.plotly_chart(fig,use_container_width=True)
    period_view=period.copy()
    st.dataframe(period_view,use_container_width=True,hide_index=True)
    st.markdown("**Margin formula:** 22% × (GMV − discount − linked refunded GMV) + delivery fee − rider cost − ₹7 packaging − allocated night-store fixed cost.")

with tab3:
    st.subheader("Free delivery experiment")
    st.dataframe(exp,use_container_width=True,hide_index=True)
    w=weekly.copy()
    fig=px.line(w,x="week_num",y="orders_per_assigned_user",color="experiment_group",markers=True,title="Night orders per assigned user by week")
    st.plotly_chart(fig,use_container_width=True)
    st.metric("Overall night-order lift", "+14.85%")
    st.warning("Free delivery increased frequency but reduced contribution margin per order. The weekly lift faded to approximately zero in week 8.")
    st.caption("Exploratory analysis: group assignment is balanced by city (chi-square p=0.492). Conversion difference is not statistically significant; order-frequency difference is significant.")

with tab4:
    st.subheader("Data quality audit")
    st.dataframe(audit,use_container_width=True,hide_index=True)
    st.subheader("Four-week directional night-demand forecast")
    st.dataframe(forecast,use_container_width=True,hide_index=True)
    st.caption("Forecast is a simple linear trend over eight post-launch weeks; use as a directional planning aid, not a high-confidence prediction.")

st.divider()
st.subheader("Ask the data")
question=st.text_input("Ask a question",placeholder="e.g. Which city has the worst night margin?")
if question:
    q=question.lower()
    if "worst" in q or "negative" in q or "city" in q:
        worst=city_cm.sort_values("night_contribution_per_order_inr").iloc[0]
        st.info(f"{worst.city} has the most negative night contribution margin at ₹{worst.night_contribution_per_order_inr:.2f} per order.")
    elif "repeat" in q:
        st.info("Night repeat rate is 85.72%: 7,687 of 8,968 customers with at least one night order placed two or more.")
    elif "experiment" in q or "free delivery" in q or "lift" in q:
        st.info("Free delivery produced 0.7467 night orders per assigned user versus 0.6501 for control (+14.85%), but contribution per order was ₹24.70 lower.")
    elif "profit" in q or "margin" in q:
        st.info("Night contribution is -₹24.36 per order versus +₹94.88 for day orders, after including all night-store fixed costs.")
    else:
        st.info("Try asking about night margin, the worst city, repeat rate, or free-delivery experiment.")
    st.caption("This is a rule-based project demo, not a connected generative-AI service.")


with tab5:
    st.subheader("Do night customers also order during the day?")
    night_customers = int(bonus.loc[bonus.metric.eq("Customers with at least one night order"), "value"].iloc[0])
    cross_shoppers = int(bonus.loc[bonus.metric.eq("Night customers who also ordered during day"), "value"].iloc[0])
    share = float(bonus.loc[bonus.metric.eq("Share of night customers who also ordered during day"), "value"].iloc[0])
    st.metric("Night customers who also order during daytime", f"{share:.1f}%", f"{cross_shoppers:,} of {night_customers:,} customers")
    st.dataframe(bonus, use_container_width=True, hide_index=True)
    st.info("Most night customers also place daytime orders. This indicates night users are not exclusively late-night customers; daytime cross-shopping can support broader retention and basket-building strategies.")
