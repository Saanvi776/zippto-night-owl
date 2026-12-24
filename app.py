import duckdb
import streamlit as st

st.set_page_config(page_title='Zippto Night Owl', layout='wide')

@st.cache_resource
def db():
    con = duckdb.connect()
    for t in ['orders', 'store_nights', 'assignment']:
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM 'outputs/{t}.parquet'")
    con.execute("""CREATE TABLE f AS SELECT o.*, a.experiment_group AS grp,
      date_diff('day', DATE '2026-08-03', o.day)//7+1 AS wk,
      CASE WHEN hr<4 THEN '00-04' WHEN hr<12 THEN '06-12' WHEN hr<18 THEN '12-18'
           WHEN hr<22 THEN '18-22' ELSE '22-24' END AS band
      FROM orders o LEFT JOIN assignment a USING(customer_id)""")
    return con

def q(sql, params=None):
    return db().cursor().execute(sql, params or []).df()

CITIES = ['Bengaluru', 'Gurugram', 'Hyderabad', 'Mumbai']
BANDS = ['00-04', '06-12', '12-18', '18-22', '22-24']
GROUPS = ['control', 'free_delivery']

st.title('Zippto Night Owl')
sb = st.sidebar
cities = sb.multiselect('City', CITIES, CITIES)
bands = sb.multiselect('Hour band (IST)', BANDS, BANDS)
w1, w2 = sb.slider('Week (night launch = week 9)', 1, 16, (9, 16))
groups = sb.multiselect('Experiment group', GROUPS, GROUPS)
if not (cities and bands and groups):
    st.warning('Select at least one value in every filter.')
    st.stop()

def inlist(values):
    return ','.join(f"'{v}'" for v in values)

store = 'All'
if len(cities) == 1:
    names = q('SELECT DISTINCT store_id FROM f WHERE city=? ORDER BY 1', [cities[0]]).store_id.tolist()
    store = sb.selectbox('Drill down to store', ['All'] + names)
else:
    sb.caption('Pick one city to drill down to a store.')

base = f"city IN ({inlist(cities)}) AND wk BETWEEN {w1} AND {w2}"
if store != 'All':
    base += f" AND store_id='{store}'"
where = f"{base} AND band IN ({inlist(bands)}) AND grp IN ({inlist(groups)})"

def summary(by):
    """Metrics per value of `by`, with night store cost charged to the 00-04 band."""
    df = q(f"""SELECT {by} AS k, count(*) orders, sum(gmv) gmv, avg(gmv) aov,
      sum(net_revenue-rider_cost-packaging) cm,
      100*avg((delivered_minutes<=promised_minutes)::INT) on_time
      FROM f WHERE {where} GROUP BY 1 ORDER BY 1""")
    cost = {}
    if '00-04' in bands:
        key = {'wk': "date_diff('day', DATE '2026-08-03', day)//7+1", 'city': 'city',
               'store_id': 'store_id', "'all'": "'all'"}[by]
        sc = f"city IN ({inlist(cities)}) AND date_diff('day', DATE '2026-08-03', day)//7+1 BETWEEN {w1} AND {w2}"
        if store != 'All':
            sc += f" AND store_id='{store}'"
        cost = dict(q(f"SELECT {key} k, sum(store_cost) c FROM store_nights WHERE {sc} GROUP BY 1").values)
        # if one experiment group is selected, it carries its share of night orders
        share = q(f"SELECT avg((grp IN ({inlist(groups)}))::INT) s FROM f WHERE {base} AND band='00-04'").s[0]
        cost = {k: float(v) * (0 if share != share else share) for k, v in cost.items()}
    df['margin_per_order'] = (df.cm - df.k.map(cost).fillna(0)) / df.orders
    return df.drop(columns='cm').round(2)

total = summary("'all'")
if total.empty:
    st.info('No orders match these filters.')
    st.stop()
t = total.iloc[0]
repeat = q(f"""SELECT 100*avg((n>=2)::INT) r FROM
  (SELECT customer_id, count(*) n FROM f WHERE {where} GROUP BY 1)""").r[0]
cards = [('Orders', f'{int(t.orders):,}'), ('GMV', f'₹{t.gmv/1e7:.2f} Cr'), ('AOV', f'₹{t.aov:.2f}'),
         ('Margin per order', f'₹{t.margin_per_order:.2f}'), ('Repeat rate', f'{repeat:.2f}%'),
         ('On-time', f'{t.on_time:.2f}%')]
for col, (label, value) in zip(st.columns(6), cards):
    col.metric(label, value)
if len(groups) < 2 and '00-04' in bands:
    st.caption('Night store cost is allocated to the group by its share of night orders.')

tab1, tab2, tab3 = st.tabs(['Trends', 'Drill-down', 'Experiment'])
with tab1:
    weekly = summary('wk').set_index('k')
    for col, label in [('orders', 'Orders'), ('gmv', 'GMV'), ('margin_per_order', 'Margin per order'), ('on_time', 'On-time %')]:
        st.subheader(label)
        st.line_chart(weekly[col])
with tab2:
    level = 'store_id' if len(cities) == 1 else 'city'
    st.subheader('By store' if level == 'store_id' else 'By city')
    st.dataframe(summary(level).rename(columns={'k': level}), hide_index=True)
    st.subheader('By week')
    st.dataframe(summary('wk').rename(columns={'k': 'week'}), hide_index=True)
with tab3:
    st.caption('Night orders per assigned user since launch, all cities. Sidebar filters do not apply here.')
    e = q("""WITH n AS (SELECT grp, count(*) users FROM (SELECT experiment_group grp FROM assignment) GROUP BY 1),
      o AS (SELECT wk, grp, count(*) orders FROM f WHERE post_launch AND period='night' GROUP BY 1,2)
      SELECT wk, grp, orders*1.0/users per_user FROM o JOIN n USING(grp) ORDER BY 1,2""")
    p = e.pivot(index='wk', columns='grp', values='per_user')
    st.subheader('Night orders per user by week')
    st.line_chart(p)
    st.subheader('Lift of free delivery over control (%)')
    st.line_chart(100 * (p.free_delivery / p.control - 1))
