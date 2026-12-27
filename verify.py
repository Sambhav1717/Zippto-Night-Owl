"""Validate the generated artifact; run after analysis.py."""
import json
from pathlib import Path
import pandas as pd
import numpy as np
R=Path(__file__).resolve().parent
d=pd.read_csv(R/'data/orders_clean.csv.gz')
s=pd.read_csv(R/'data/store_nights.csv')
z=pd.read_csv(R/'data/zero_nights.csv')
a=json.loads((R/'outputs/answers.json').read_text())
audit=json.loads((R/'outputs/audit.json').read_text())
p=d[d.since_launch]; n=p[p.hour_band=='Night']; day=p[p.hour_band=='Day']
assert d.order_id.is_unique and len(d)==a['1'][0]['delivered_orders']==316981
assert audit['raw_rows']-audit['duplicates_removed']-audit['tests_removed']-audit['cancelled_removed']-audit['refund_rows_linked']==len(d)
assert len(p)==173726 and len(n)==29343
assert np.isclose(100*len(n)/len(p),a['3'][0]['night_share_pct'],atol=.0001)
assert np.isclose(s.store_cost.sum(),2300*16*56)
assert np.isclose(n.store_cost.sum()+s.unallocated_cost.sum(),s.store_cost.sum())
assert np.isclose(s.unallocated_cost.sum(),z.unallocated_cost.sum())
assert np.isclose((n.margin.sum()-z.unallocated_cost.sum())/len(n),-21.5218,atol=.0001)
assert np.isclose(day.margin.mean(),97.1743,atol=.0001)
assert np.isclose(p.gmv.sum()-p.refund_amount.sum(),p.net_gmv.sum())
assert set(p.city)=={'Bengaluru','Mumbai','Gurugram','Hyderabad'}
assert p.week.between(9,16).all() and p[p.hour_band=='Night'].hour.lt(4).all()
assert len(n.customer_id.unique())==8968 and n.groupby('customer_id').size().ge(2).sum()==7687
assert np.isclose(len(n[n.experiment_group=='free_delivery'])/21098, a['12'][0]['free_delivery'],atol=.000001)
assert np.isclose(len(n[n.experiment_group=='control'])/20902, a['12'][0]['control'],atol=.000001)
assert np.isclose(d.margin.sum(), (d.net_revenue-d.rider_cost-d.packaging_cost-d.store_cost).sum())
print('PASS: data quality, margin spine, GMV, launch filter, repeat and experiment frequency checks.')
