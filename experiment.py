import duckdb, numpy as np, pandas as pd
from scipy import stats
con = duckdb.connect('zippto.duckdb', read_only=True)
u = con.execute("""
SELECT a.customer_id, a.experiment_group g,
 count(*) FILTER (WHERE post_launch AND period='night') night_orders,
 coalesce(sum(gmv) FILTER (WHERE post_launch AND period='night'),0) night_gmv,
 coalesce(sum(net_revenue-rider_cost-packaging) FILTER (WHERE post_launch AND period='night'),0) night_cm,
 coalesce(sum(net_revenue-rider_cost-packaging) FILTER (WHERE post_launch),0) total_cm,
 count(*) FILTER (WHERE post_launch AND period='day') day_orders,
 count(*) FILTER (WHERE NOT post_launch) pre_orders
FROM assignment a LEFT JOIN orders o USING(customer_id) GROUP BY 1,2""").df()
u['converted'] = (u.night_orders > 0).astype(float)
n = u.g.value_counts()
print('Group sizes', n.to_dict(), 'SRM p =', round(stats.chisquare(n.values).pvalue, 4))
def compare(col):
    t, c = u[u.g=='free_delivery'][col], u[u.g=='control'][col]
    d = t.mean()-c.mean(); se = np.sqrt(t.var()/len(t)+c.var()/len(c))
    print(f"{col:13s} control={c.mean():.4f} free={t.mean():.4f} diff={d:.4f} CI95=[{d-1.96*se:.4f},{d+1.96*se:.4f}] p={stats.ttest_ind(t,c,equal_var=False).pvalue:.3g}")
for col in ['pre_orders','converted','night_orders','day_orders','night_cm','total_cm']: compare(col)
# AOV is a ratio of two user totals: delta method
def ratio(x):
    a, b = x.night_gmv, x.night_orders; r = a.sum()/b.sum()
    return r, (a-r*b).var()/(len(x)*b.mean()**2)
(rt,vt),(rc,vc) = ratio(u[u.g=='free_delivery']), ratio(u[u.g=='control'])
d, se = rt-rc, np.sqrt(vt+vc)
print(f"night AOV control={rc:.2f} free={rt:.2f} diff={d:.2f} CI95=[{d-1.96*se:.2f},{d+1.96*se:.2f}] p={2*stats.norm.sf(abs(d/se)):.3g}")
w = con.execute("""SELECT date_diff('day', DATE '2026-09-28', day)//7+1 wk, experiment_group g, count(*) n
 FROM orders JOIN assignment USING(customer_id) WHERE post_launch AND period='night' GROUP BY 1,2""").df()
w = w.pivot(index='wk', columns='g', values='n')
w['lift_pct'] = 100*((w.free_delivery/n['free_delivery'])/(w.control/n['control'])-1)
print(w.round(2).to_string())

print('\nRandomisation balance')
b = con.execute("""SELECT a.experiment_group g, c.city, c.signup_date FROM assignment a
  JOIN read_csv_auto('data/customers.csv') c USING(customer_id)""").df()
print('city p =', round(stats.chi2_contingency(pd.crosstab(b.g, b.city)).pvalue, 3))
days = pd.to_datetime(b.signup_date).map(pd.Timestamp.toordinal)
print('signup date p =', round(stats.ttest_ind(days[b.g=='control'], days[b.g=='free_delivery'], equal_var=False).pvalue, 3))
