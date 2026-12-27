import pandas as pd, streamlit as st
st.set_page_config(page_title="Zippto Night Owl", layout="wide")
d = pd.read_csv("data/daily.csv", parse_dates=["order_date"])
s = pd.read_csv("data/store_cost.csv", parse_dates=["order_date"])
st.title("Zippto Night Owl: are late-night orders making money?")

cities = st.sidebar.multiselect("City", sorted(d.city.unique()), default=sorted(d.city.unique()))
lo, hi = d.order_date.min().date(), d.order_date.max().date()
start = st.sidebar.date_input("From", pd.Timestamp("2026-09-28").date(), min_value=lo, max_value=hi)
end = st.sidebar.date_input("To", hi, min_value=lo, max_value=hi)
periods = st.sidebar.multiselect("Period", ["day", "night"], default=["day", "night"])

def cut(x):
    return x[x.city.isin(cities) & (x.order_date >= pd.Timestamp(start)) & (x.order_date <= pd.Timestamp(end))]
f, sc = cut(d), cut(s)
f = f[f.period.isin(periods)]
if f.empty:
    st.warning("No data for these filters."); st.stop()

def kpis(g, store):
    n = g.orders.sum()
    cm = g.net_revenue.sum() - g.rider_cost.sum() - g.packaging.sum() - store
    return {"Orders": int(n), "Net GMV (Rs)": round(g.gmv.sum() - g.refund.sum()),
            "AOV (Rs)": round(g.gmv.sum() / n, 2), "On-time %": round(100 * g.on_time.sum() / n, 2),
            "Refund %": round(100 * g.refund.sum() / g.gmv.sum(), 2),
            "Contribution margin / order (Rs)": round(cm / n, 2)}

for p in periods:
    g = f[f.period == p]
    if g.empty:
        continue
    st.subheader(p.title())
    for col, (k, v) in zip(st.columns(6), kpis(g, sc.store_cost.sum() if p == "night" else 0).items()):
        col.metric(k, f"{v:,}")

st.subheader("By city")
rows = [{"City": c, "Period": p, **kpis(g, sc[sc.city == c].store_cost.sum() if p == "night" else 0)}
        for (c, p), g in f.groupby(["city", "period"])]
st.dataframe(pd.DataFrame(rows), hide_index=True)

st.subheader("Weekly orders")
week = f.order_date - pd.to_timedelta(f.order_date.dt.weekday, unit="D")
for p in periods:
    st.caption(p.title())
    st.line_chart(f[f.period == p].groupby(week[f.period == p]).orders.sum())

if "night" in periods and not sc.empty:
    st.subheader("Weekly night contribution margin (Rs, after store cost)")
    n = f[f.period == "night"]
    margin = n.assign(m=n.net_revenue - n.rider_cost - n.packaging).groupby("order_date").m.sum()
    daily = margin.sub(sc.groupby("order_date").store_cost.sum(), fill_value=0)
    st.bar_chart(daily.groupby(daily.index - pd.to_timedelta(daily.index.weekday, unit="D")).sum())

st.subheader("Free night delivery experiment (since launch, all cities; filters do not apply)")
st.dataframe(pd.read_csv("data/experiment.csv"), hide_index=True)
