"""Rebuild clean analytical data, SQL answers and experiment estimates.
Run: python analysis.py --data /path/to/extracted_dataset
"""
import argparse, json, sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

ROOT=Path(__file__).resolve().parent
LAUNCH=pd.Timestamp('2026-09-28')
END=pd.Timestamp('2026-11-23') # exclusive; 8 post-launch weeks
START=pd.Timestamp('2026-08-03')
ALIASES={'bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru',
         'mumbai':'Mumbai','bombay':'Mumbai','gurugram':'Gurugram','gurgaon':'Gurugram',
         'hyderabad':'Hyderabad','hyd':'Hyderabad'}
def ratio(a,b): return a/b if b else float('nan')
def clean(data):
    x=pd.read_csv(data/'orders.csv'); customers=pd.read_csv(data/'customers.csv')
    stores=pd.read_csv(data/'stores.csv'); riders=pd.read_csv(data/'riders.csv')
    assignment=pd.read_csv(data/'experiment_assignment.csv')
    costs=json.loads((data/'cost_sheet.json').read_text()); rider=pd.read_csv(data/'cost_rider_by_hour.csv')
    audit={'raw_rows':len(x),'raw_delivered':int(x.status.eq('DELIVERED').sum()),
           'raw_cancelled':int(x.status.eq('CANCELLED').sum()),'raw_refunds':int(x.status.eq('REFUNDED').sum()),
           'raw_utc':int(x.created_at.str.endswith('Z').sum()),'raw_ist':int((~x.created_at.str.endswith('Z')).sum()),
           'raw_test':int(x.is_test.sum()),'exact_duplicates':int(x.duplicated().sum()),
           'raw_city_alias':int((x.city!=x.city.str.strip().str.lower().map(ALIASES)).sum())}
    alias=x.city.value_counts().rename_axis('raw_city').reset_index(name='rows')
    alias['canonical_city']=alias.raw_city.str.strip().str.lower().map(ALIASES)
    alias.to_csv(ROOT/'outputs/city_aliases.csv',index=False)
    assert x.created_at.str.endswith('Z').equals(x.source_system.eq('legacy_pos'))
    naive=pd.to_datetime(x.created_at.str.replace('T',' ',regex=False).str.rstrip('Z'),format='%Y-%m-%d %H:%M:%S')
    x['ist']=naive+pd.to_timedelta(x.source_system.eq('legacy_pos')*330,unit='min')
    audit['date_changed_utc']=int((naive.dt.normalize()!=x.ist.dt.normalize()).sum())
    audit['night_band_changed_utc']=int((naive.dt.hour.lt(4)!=x.ist.dt.hour.lt(4)).sum())
    x['city']=x.city.str.strip().str.lower().map(ALIASES)
    assert x.city.notna().all()
    # Conflicting aliases/source timestamps become identical after canonicalization.
    compare=[c for c in x if c not in ('created_at','source_system')]
    assert not x[x.duplicated('order_id',False)].groupby('order_id')[compare].nunique(dropna=False).gt(1).any().any()
    audit['duplicates_removed']=int(x.duplicated('order_id').sum())
    x=x.drop_duplicates('order_id').copy()
    audit['rows_after_dedup']=len(x); audit['tests_removed']=int(x.is_test.sum())
    x=x[~x.is_test].copy(); audit['rows_after_test']=len(x)
    audit['cancelled_removed']=int(x.status.eq('CANCELLED').sum())
    r=x[x.status.eq('REFUNDED')].copy(); audit['refund_rows_linked']=len(r)
    d=x[x.status.eq('DELIVERED')].copy()
    r['base_id']=r.order_id.str.replace(r'-R$','',regex=True)
    assert r.gmv.lt(0).all() and r.base_id.isin(d.order_id).all()
    refunds=r.groupby('base_id').gmv.sum().mul(-1)
    d['refund_amount']=d.order_id.map(refunds).fillna(0.)
    d['net_gmv']=d.gmv-d.refund_amount
    audit['refund_value']=float(d.refund_amount.sum()); audit['delivered_clean']=len(d)
    for col,dim in [('customer_id',customers),('store_id',stores),('rider_id',riders)]:
        assert dim[col].is_unique and d[col].isin(dim[col]).all()
    assert assignment.customer_id.is_unique and set(assignment.customer_id)==set(customers.customer_id)
    d=d.merge(assignment[['customer_id','experiment_group']],on='customer_id',validate='many_to_one')
    assert d.delivered_minutes.notna().all()
    assert d.gmv.gt(0).all() and d.refund_amount.le(d.gmv+0.01).all()
    audit['missing_delivered_minutes']=int(d.delivered_minutes.isna().sum())
    audit['missing_promo_code_delivered']=int(d.promo_code.isna().sum())
    d['date']=d.ist.dt.strftime('%Y-%m-%d'); d['hour']=d.ist.dt.hour
    d['night']=d.hour.lt(4); d['hour_band']=np.where(d.night,'Night','Day')
    d['week']=((d.ist.dt.normalize()-START).dt.days//7+1).astype(int)
    d['since_launch']=d.ist.ge(LAUNCH)&d.ist.lt(END)
    d['on_time']=d.delivered_minutes.le(d.promised_minutes)
    d['rider_cost']=d.hour.map(rider.set_index('hour').rider_cost_per_order)
    d['packaging_cost']=costs['packaging_cost_per_order']
    d['net_revenue']=costs['gross_margin_on_goods']*(d.gmv-d.discount)+d.delivery_fee
    d['variable_margin']=d.net_revenue-d.rider_cost-d.packaging_cost
    # Full date x enabled store spine; zero-order nights included.
    dates=pd.DataFrame({'date':pd.date_range(LAUNCH,END-pd.Timedelta(days=1)).strftime('%Y-%m-%d')})
    spine=stores[stores.night_enabled][['store_id','city']].merge(dates,how='cross')
    nights=d[d.night & d.since_launch]
    assert nights.store_id.isin(spine.store_id).all()
    counts=nights.groupby(['store_id','date']).size().rename('orders').reset_index()
    spine=spine.merge(counts,on=['store_id','date'],how='left'); spine.orders=spine.orders.fillna(0).astype(int)
    spine['store_cost']=costs['night_store_cost_per_store_per_night_inr']
    spine['week']=((pd.to_datetime(spine.date)-START).dt.days//7+1).astype(int)
    spine['unallocated_cost']=np.where(spine.orders.eq(0),spine.store_cost,0.)
    d=d.merge(spine[['store_id','date','orders','store_cost']],on=['store_id','date'],how='left',validate='many_to_one')
    d['store_cost']=np.where(d.night & d.since_launch,d.store_cost/d.orders,0)
    d['margin']=d.variable_margin-d.store_cost
    d['refund_adjusted_margin']=d.margin-costs['gross_margin_on_goods']*d.refund_amount
    d=d.drop(columns='orders')
    assert np.isclose(d.store_cost.sum()+spine.unallocated_cost.sum(),spine.store_cost.sum())
    audit.update({'scheduled_store_nights':len(spine),'zero_order_store_nights':int(spine.orders.eq(0).sum()),
                  'store_cost_total':float(spine.store_cost.sum()),'delivered_post_launch':int(d.since_launch.sum()),
                  'post_launch_night_orders':int((d.since_launch&d.night).sum())})
    # zero-order nights assigned to experiment groups by city assignment shares (accounting only)
    ac=customers.merge(assignment,on='customer_id',validate='one_to_one')
    shares=ac.groupby(['city','experiment_group']).size().rename('n').reset_index()
    shares['share']=shares.n/shares.groupby('city').n.transform('sum')
    zero=spine[spine.orders.eq(0)].merge(shares[['city','experiment_group','share']],on='city')
    zero['unallocated_cost']=zero.store_cost*zero.share
    zero['hour_band']='Night'; zero['hour']=-1
    return d,spine,zero,ac,audit

def effect(a,b):
    # independent randomized user units; Welch confidence interval and two-sided test
    a=np.asarray(a,dtype=float); b=np.asarray(b,dtype=float)
    diff=a.mean()-b.mean(); va=a.var(ddof=1)/len(a); vb=b.var(ddof=1)/len(b)
    se=np.sqrt(va+vb); df=(va+vb)**2/(va**2/(len(a)-1)+vb**2/(len(b)-1)) if se else np.inf
    crit=stats.t.ppf(.975,df)
    return dict(free=a.mean(),control=b.mean(),difference=diff,ci_low=diff-crit*se,ci_high=diff+crit*se,
                p_value=2*stats.t.sf(abs(diff/se),df) if se else float('nan'))
def ratio_effect(a,b,num,den):
    # Delta-method ratio of totals, clustered at randomized user level
    def calc(g):
        y=g[num].to_numpy(); n=g[den].to_numpy(); r=y.mean()/n.mean()
        influence=(y-r*n)/n.mean()
        return r,influence.var(ddof=1)/len(g)
    ra,va=calc(a);rb,vb=calc(b);se=np.sqrt(va+vb);diff=ra-rb
    return dict(free=ra,control=rb,difference=diff,ci_low=diff-1.96*se,ci_high=diff+1.96*se,p_value=2*stats.norm.sf(abs(diff/se)))
def experiment(d,ac,zero):
    post=d[d.since_launch]; night=post[post.night]; day=post[~post.night]
    users=ac[['customer_id','city','experiment_group']].copy().set_index('customer_id')
    def aggregate(df,prefix):
        z=df.groupby('customer_id').agg(orders=('order_id','size'),gmv=('gmv','sum'),margin=('margin','sum'),variable_margin=('variable_margin','sum'))
        return z.add_prefix(prefix+'_')
    users=users.join(aggregate(night,'night')).join(aggregate(day,'day')).join(aggregate(d[~d.since_launch],'pre'))
    users=users.fillna(0)
    for (city,grp),cost in zero.groupby(['city','experiment_group']).unallocated_cost.sum().items():
        mask=users.city.eq(city)&users.experiment_group.eq(grp)
        users.loc[mask,'night_margin']-=cost/mask.sum()
    users['conversion']=users.night_orders.gt(0).astype(int)
    users['total_margin']=users.night_margin+users.day_margin
    a=users[users.experiment_group.eq('free_delivery')]; b=users[users.experiment_group.eq('control')]
    metrics=[]
    for label,col in [('Night conversion','conversion'),('Night orders / assigned user','night_orders'),('Night margin / assigned user','night_margin'),('Night variable margin / assigned user','night_variable_margin'),('Day orders / assigned user','day_orders'),('Total margin / assigned user','total_margin'),('Pre-launch orders / user','pre_orders'),('Pre-launch GMV / user','pre_gmv')]:
        metrics.append(dict(metric=label,**effect(a[col],b[col])))
    for label,num in [('Night AOV','night_gmv'),('Night margin / order','night_margin')]:
        metrics.append(dict(metric=label,**ratio_effect(a,b,num,'night_orders')))
    exp=pd.DataFrame(metrics)
    exp['lift_pct']=100*exp.difference/exp.control
    weeks=[]
    for w in range(9,17):
        counts=night[night.week.eq(w)].groupby('customer_id').size().reindex(users.index,fill_value=0)
        weeks.append(dict(week=w,**effect(counts.loc[a.index],counts.loc[b.index])))
    weekly=pd.DataFrame(weeks); weekly['lift_pct']=100*weekly.difference/weekly.control
    early=night[night.week.between(9,10)].groupby('customer_id').size().reindex(users.index,fill_value=0)/2
    late=night[night.week.between(15,16)].groupby('customer_id').size().reindex(users.index,fill_value=0)/2
    novelty=effect((late-early).loc[a.index],(late-early).loc[b.index])
    contingency=pd.crosstab(users.city,users.experiment_group)
    check={'free_assigned':len(a),'control_assigned':len(b),'srm_p':float(stats.chisquare([len(a),len(b)]).pvalue),
           'city_balance_p':float(stats.chi2_contingency(contingency).pvalue),
           'free_zero_fee_share':float(night[night.experiment_group.eq('free_delivery')].delivery_fee.eq(0).mean()),
           'control_zero_fee_share':float(night[night.experiment_group.eq('control')].delivery_fee.eq(0).mean()),
           'novelty_late_minus_early':novelty,
           'observational_day_orders_adopters':float(users.loc[users.conversion.eq(1),'day_orders'].mean()),
           'observational_day_orders_nonadopters':float(users.loc[users.conversion.eq(0),'day_orders'].mean())}
    contingency.to_csv(ROOT/'outputs/city_balance.csv')
    return exp,weekly,check

def main(data):
    (ROOT/'outputs').mkdir(exist_ok=True); (ROOT/'data').mkdir(exist_ok=True)
    d,spine,zero,ac,audit=clean(data)
    (ROOT/'outputs/audit.json').write_text(json.dumps(audit,indent=2))
    # analysis and dashboard inputs; no raw names or personal attributes
    fields=['order_id','customer_id','city','store_id','date','hour','hour_band','week','since_launch','experiment_group','gmv','discount','delivery_fee','refund_amount','net_gmv','on_time','net_revenue','rider_cost','packaging_cost','store_cost','margin','variable_margin','refund_adjusted_margin']
    d[fields].to_csv(ROOT/'data/orders_clean.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    spine.to_csv(ROOT/'data/store_nights.csv',index=False)
    zero[['city','date','store_id','week','experiment_group','hour_band','hour','unallocated_cost']].to_csv(ROOT/'data/zero_nights.csv',index=False)
    exp,weekly,check=experiment(d,ac,zero)
    exp.to_csv(ROOT/'outputs/experiment.csv',index=False);weekly.to_csv(ROOT/'outputs/experiment_weekly.csv',index=False)
    (ROOT/'outputs/experiment_checks.json').write_text(json.dumps(check,indent=2))
    # Run exactly the documented SQL queries in SQLite.
    db=sqlite3.connect(':memory:'); d[fields].to_sql('orders',db,index=False);spine.to_sql('store_nights',db,index=False);ac[['customer_id','experiment_group']].to_sql('assignment',db,index=False)
    pd.DataFrame([audit]).to_sql('audit',db,index=False)
    sql=(ROOT/'queries.sql').read_text()
    answers={}
    for statement in sql.split('-- Q')[1:]:
        number=int(statement.split('\n',1)[0].split('.')[0])
        query=statement.split('\n',1)[1].strip()
        t=pd.read_sql_query(query,db); answers[str(number)]=t.to_dict('records')
    (ROOT/'outputs/answers.json').write_text(json.dumps(answers,indent=2))
    # City x band and hour band ledger with all store-nights.
    p=d[d.since_launch]
    unit=p.groupby(['city','hour_band']).agg(orders=('order_id','size'),gmv=('gmv','sum'),discount=('discount','sum'),fee=('delivery_fee','sum'),refunds=('refund_amount','sum'),net_revenue=('net_revenue','sum'),rider=('rider_cost','sum'),packaging=('packaging_cost','sum'),store=('store_cost','sum'),margin=('margin','sum'),refund_adj=('refund_adjusted_margin','sum')).reset_index()
    extras=spine.groupby('city').unallocated_cost.sum()
    ix=unit.hour_band.eq('Night'); extra=unit.loc[ix,'city'].map(extras)
    unit.loc[ix,'store']+=extra; unit.loc[ix,'margin']-=extra;unit.loc[ix,'refund_adj']-=extra
    unit['margin_per_order']=unit.margin/unit.orders;unit['refund_adj_per_order']=unit.refund_adj/unit.orders
    unit.to_csv(ROOT/'outputs/unit_economics.csv',index=False)
    hourly=p.groupby(['city','hour']).agg(orders=('order_id','size'),gmv=('gmv','sum'),discount=('discount','sum'),fee=('delivery_fee','sum'),net_revenue=('net_revenue','sum'),rider=('rider_cost','sum'),packaging=('packaging_cost','sum'),store=('store_cost','sum'),margin=('margin','sum')).reset_index()
    # Idle cost stays a separate hour=-1 row, rather than inventing hour attribution.
    idle=spine.groupby('city').unallocated_cost.sum().reset_index()
    idle=idle[idle.unallocated_cost.gt(0)].rename(columns={'unallocated_cost':'store'});idle['hour']=-1;idle['orders']=0;idle['margin']=-idle.store
    hourly=pd.concat([hourly,idle],ignore_index=True).fillna(0);hourly['margin_per_order']=hourly.margin/hourly.orders.replace(0,np.nan)
    hourly.to_csv(ROOT/'outputs/hourly_economics.csv',index=False)
    # Bonus: four-week forecasting with 6/2 holdout and prediction interval.
    demand=p[p.hour_band.eq('Night')].groupby('week').size().reindex(range(9,17))
    t=np.arange(1,9);y=demand.to_numpy()
    slope,intercept,*_=stats.linregress(t,y)
    future=np.arange(9,13);pred=intercept+slope*future
    residual=y-(intercept+slope*t);s=np.sqrt((residual**2).sum()/6)
    pi=stats.t.ppf(.975,6)*s*np.sqrt(1+1/8+(future-t.mean())**2/((t-t.mean())**2).sum())
    base_slope,base_intercept,*_=stats.linregress(t[:6],y[:6])
    linear_mae=float(np.abs(y[6:]-(base_intercept+base_slope*t[6:])).mean())
    naive_mae=float(np.abs(y[6:]-y[5]).mean())
    pd.DataFrame({'week':np.arange(17,21),'forecast':pred,'low95':np.maximum(0,pred-pi),'high95':pred+pi}).to_csv(ROOT/'outputs/forecast.csv',index=False)
    (ROOT/'outputs/forecast_checks.json').write_text(json.dumps({'actual':demand.to_dict(),'linear_holdout_mae':linear_mae,'naive_holdout_mae':naive_mae},indent=2))
    print(json.dumps({'audit':audit,'answers':answers,'checks':check},indent=2));print(exp.to_string(index=False)); print(weekly.to_string(index=False));print(unit.to_string(index=False))
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--data',type=Path,required=True);main(parser.parse_args().data)
