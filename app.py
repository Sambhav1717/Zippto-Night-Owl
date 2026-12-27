"""Streamlit dashboard. Run: streamlit run app.py"""
from pathlib import Path
import pandas as pd
import streamlit as st
import numpy as np

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title="Zippto | Night Owl",page_icon="🌙",layout="wide")
@st.cache_data
def load():
    return (pd.read_csv(ROOT/'data/orders_clean.csv.gz'),pd.read_csv(ROOT/'data/zero_nights.csv'),
            pd.read_csv(ROOT/'outputs/experiment.csv'), pd.read_csv(ROOT/'outputs/experiment_weekly.csv'))
orders,zero,experiments,weekly=load()
st.title("🌙 Zippto Night Owl")
st.caption("28 Sep – 22 Nov 2026 • IST • Delivered orders only")
st.sidebar.header("Explore the launch")
cities=st.sidebar.multiselect("City",sorted(orders.city.unique()),default=sorted(orders.city.unique()))
bands=st.sidebar.multiselect("Hour band",["Day","Night"],default=["Day","Night"])
weeks=st.sidebar.multiselect("Week",list(range(9,17)),default=list(range(9,17)))
groups=st.sidebar.multiselect("Experiment group",["control","free_delivery"],default=["control","free_delivery"])
def restrict(x):
    return x[x.city.isin(cities)&x.hour_band.isin(bands)&x.week.isin(weeks)&x.experiment_group.isin(groups)]
d=restrict(orders[orders.since_launch]); z=restrict(zero)
n=len(d);gmv=d.gmv.sum();margin=d.margin.sum()-z.unallocated_cost.sum()
repeat=d[d.hour_band.eq('Night')].groupby('customer_id').size()
def fmt(v,kind='num'):
    if pd.isna(v):return "—"
    if kind=='money':return ('−' if v<0 else '')+f"₹{abs(v):,.2f}"
    if kind=='pct':return f"{v:.2f}%"
    return f"{v:,.0f}"
def safe(a,b):return a/b if b else np.nan
cols=st.columns(3)
for c,label,value in zip(cols,["Orders","GMV","AOV"],[fmt(n),fmt(gmv,'money'),fmt(safe(gmv,n),'money')]):c.metric(label,value)
cols=st.columns(3)
for c,label,value in zip(cols,["Contribution / order","Night repeat rate","On-time"],[fmt(safe(margin,n),'money'),fmt(100*safe(repeat.ge(2).sum(),len(repeat)),'pct'),fmt(100*d.on_time.mean(),'pct')]):c.metric(label,value)
st.caption("Repeat = 2+ night orders among customers with ≥1 night order within the selected filters. No night orders → not applicable. GMV is gross; net GMV subtracts linked refunds.")
if n==0:
    st.warning("No delivered orders match this selection. Scheduled idle costs, if any, remain in the ledger.")
def ledger(key):
    k=[key] if isinstance(key,str) else key
    g=d.groupby(k,dropna=False).agg(orders=('order_id','size'),gmv=('gmv','sum'),net_gmv=('net_gmv','sum'),net_revenue=('net_revenue','sum'),rider=('rider_cost','sum'),packaging=('packaging_cost','sum'),store=('store_cost','sum'),margin=('margin','sum'),on_time=('on_time','sum')).reset_index()
    if len(z):
        extra=z.groupby(k,dropna=False).unallocated_cost.sum().reset_index()
        g=g.merge(extra,on=k,how='outer').fillna(0)
        g['store']+=g.unallocated_cost;g['margin']-=g.unallocated_cost
    g['AOV']=g.gmv/g.orders.replace(0,np.nan);g['margin_per_order']=g.margin/g.orders.replace(0,np.nan)
    g['on_time_pct']=100*g.on_time/g.orders.replace(0,np.nan)
    return g
tab1,tab2,tab3=st.tabs(["Performance","Unit economics","Experiment"])
with tab1:
    if len(d):
        c1,c2=st.columns(2)
        with c1:
            st.subheader("Orders by city")
            st.bar_chart(ledger(['city','hour_band']).pivot(index='city',columns='hour_band',values='orders').fillna(0))
        with c2:
            st.subheader("Weekly demand")
            st.line_chart(ledger(['week','hour_band']).pivot(index='week',columns='hour_band',values='orders'))
        st.subheader("Drill-down")
        breakdown=st.selectbox("Break down by",["city","week","hour","store_id","experiment_group","hour_band"])
        table=ledger(breakdown)
        st.dataframe(table,hide_index=True,width='stretch')
        st.download_button("Export selected breakdown",table.to_csv(index=False),"zippto_breakdown.csv","text/csv")
        st.caption("For night-hour detail: an hour of -1 means unallocated fixed cost from a store-night with no orders, should any exist.")
with tab2:
    st.subheader("Margin build-up by city and hour band")
    table=ledger(['city','hour_band'])
    st.dataframe(table,hide_index=True,width='stretch')
    if len(table):st.bar_chart(table.pivot(index='city',columns='hour_band',values='margin_per_order'))
    st.markdown("**Contribution = 22% × (gross GMV − discount) + delivery fee − rider − packaging − scheduled night-store cost.**")
    st.caption("Fixed cost allocated per store-night to its actual orders. Idle-night costs appear separately, allocated to experiment groups by their city assignment shares when needed. Refund impact is shown in net GMV; the supplied margin formula excludes refunds.")
with tab3:
    st.subheader("Randomized experiment • Full population")
    st.caption("This ITT panel deliberately ignores interactive filters: all 42,000 assigned users (including non-buyers) over all eight launch weeks. 95% confidence intervals are user-level.")
    st.dataframe(experiments[['metric','free','control','difference','ci_low','ci_high','p_value','lift_pct']],hide_index=True,width='stretch')
    st.line_chart(weekly.set_index('week')[['free','control']])
    st.dataframe(weekly,hide_index=True,width='stretch')
