"""Usage: python run.py <folder with the unzipped dataset>. Writes answers.md and data/daily.csv."""
import sqlite3, sys, re, pandas as pd
from pathlib import Path
src, here = Path(sys.argv[1]), Path(__file__).parent
db = sqlite3.connect(":memory:")
for table, f in {"raw_orders":"orders","stores":"stores","experiment":"experiment_assignment","cost_rider":"cost_rider_by_hour"}.items():
    pd.read_csv(src/f"{f}.csv").to_sql(table, db, index=False)
db.executescript((here/"sql/01_clean.sql").read_text())
db.execute("CREATE INDEX i ON orders(customer_id)")
out = ["# Answer table"]
for block in re.split(r"(?m)^-- (?=Q\d)", (here/"sql/02_questions.sql").read_text())[1:]:
    title, q = block.split("\n",1)
    res = pd.read_sql(q, db)
    out += [f"\n## {title}", "```", res.to_string(index=False), "```", "```sql", q.strip(), "```"]
    print(title, "\n", res.to_string(index=False))
(here/"answers.md").write_text("\n".join(out)+"\n")
pd.read_sql("""SELECT order_date, city, period, COUNT(*) orders, SUM(gmv) gmv, SUM(refund) refund,
  SUM(on_time) on_time, SUM(net_revenue) net_revenue, SUM(rider_cost) rider_cost, SUM(packaging) packaging
  FROM orders GROUP BY 1,2,3""", db).round(2).to_csv(here/"data/daily.csv", index=False)
pd.read_sql("SELECT order_date, city, SUM(store_cost) store_cost FROM store_nights GROUP BY 1,2", db).to_csv(here/"data/store_cost.csv", index=False)

# Experiment readout: per assigned user, free_delivery vs control, with 95% CI of the difference
u = pd.read_sql("""SELECT e.experiment_group grp, e.customer_id,
  COALESCE(SUM(o.since_launch AND o.period='night'),0) night_orders,
  COALESCE(SUM(o.since_launch AND o.period='day'),0) day_orders,
  COALESCE(SUM(o.since_launch),0) total_orders,
  COALESCE(SUM(CASE WHEN o.since_launch THEN o.net_revenue-o.rider_cost-o.packaging END),0) margin_before_store_cost_rs,
  COALESCE(SUM(o.since_launch=0),0) prelaunch_orders
  FROM experiment e LEFT JOIN orders o USING(customer_id) GROUP BY 1,2""", db)
rows = []
for m in u.columns[2:]:
    f, c = u[u.grp=="free_delivery"][m], u[u.grp=="control"][m]
    d, se = f.mean()-c.mean(), (f.var()/len(f)+c.var()/len(c))**0.5
    rows.append([m, c.mean(), f.mean(), d, d-1.96*se, d+1.96*se])
ex = pd.DataFrame(rows, columns=["metric_per_user","control","free_delivery","difference","ci_low","ci_high"]).round(4)
ex.to_csv(here/"data/experiment.csv", index=False); print(ex.to_string(index=False))
