#!/usr/bin/env python3
"""Offline replay of the frozen R15/R16 predictive comparison.
Only selected EIA-derived fields are needed; no private archive URLs or raw
workbook paths are used. Original fit, split, prediction and scoring rules
are retained. Expected predictions are used for verification only.
"""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
import pandas as pd
import scipy,sklearn
from sklearn.preprocessing import OneHotEncoder,StandardScaler
from sklearn.linear_model import LogisticRegression
from scipy.sparse import hstack,csr_matrix
ROOT=Path(__file__).resolve().parents[1]
def month(s):
    y,m=map(int,s.split('-'));return y*12+m-1
def write(df,path):
    df.to_csv(path,index=False,float_format='%.12g',lineterminator='\n')
def wmean(x,w):return np.dot(x,w)/w.sum()
def methods(tr,te,weight):
    def w(d):return d.mw.to_numpy(float) if weight=='mw' else np.ones(len(d))
    def rate(d):return wmean(d.y.to_numpy(float),w(d))
    base=rate(tr);out={};fallback={}
    def tab(keys):
        return {k:rate(g) for k,g in tr.groupby(keys[0] if len(keys)==1 else keys,sort=True) if len(g)>=30 and w(g).sum()>0}
    st=tab(['status']);sg=tab(['status','group']);sl=tab(['status','lead_bin']);g=tab(['group']);gl=tab(['group','lead_bin'])
    out['historical_pooled']=np.repeat(base,len(te));out['historical_technology']=np.array([g.get(x,base) for x in te.group]);out['historical_technology_lead']=np.array([gl.get((x,l),g.get(x,base)) for x,l in zip(te.group,te.lead_bin)])
    out['fixed_50']=np.repeat(.5,len(te));out['plan_100']=np.ones(len(te))
    out['last_eligible_pooled']=np.repeat(rate(tr[tr.start==tr.start.max()]),len(te))
    vint=[rate(x) for _,x in tr.groupby('start')];out['equal_vintage_mean']=np.repeat(np.mean(vint),len(te));out['equal_vintage_median']=np.repeat(np.median(vint),len(te))
    out['status_only']=np.array([st.get(s,base) for s in te.status]);fallback['status_only']=sum(s not in st for s in te.status)
    out['status_technology']=np.array([sg.get((s,x),st.get(s,base)) for s,x in zip(te.status,te.group)]);fallback['status_technology']=sum((s,x) not in sg for s,x in zip(te.status,te.group))
    out['status_lead']=np.array([sl.get((s,l),st.get(s,base)) for s,l in zip(te.status,te.lead_bin)]);fallback['status_lead']=sum((s,l) not in sl for s,l in zip(te.status,te.lead_bin))
    # fixed ridge logistic; fit categories and scaling on eligible training data only
    cols=['status','group','lead_bin'];enc=OneHotEncoder(handle_unknown='ignore');A=enc.fit_transform(tr[cols]);B=enc.transform(te[cols]);sc=StandardScaler();ac=sc.fit_transform(np.log1p(tr[['mw']]));bc=sc.transform(np.log1p(te[['mw']]));A=hstack([A,csr_matrix(ac)]).tocsr();B=hstack([B,csr_matrix(bc)]).tocsr();wt=w(tr);lr=LogisticRegression(C=1,solver='lbfgs',max_iter=1000,tol=1e-8);lr.fit(A,tr.y.astype(int),sample_weight=wt/wt.mean());assert lr.n_iter_.max()<1000;out['ridge_status_group_lead_mw']=lr.predict_proba(B)[:,1]
    # matched comparator without the new status field, otherwise same fixed model.
    enc=OneHotEncoder(handle_unknown='ignore');A=enc.fit_transform(tr[['group','lead_bin']]);B=enc.transform(te[['group','lead_bin']]);lr=LogisticRegression(C=1,solver='lbfgs',max_iter=1000,tol=1e-8);lr.fit(hstack([A,csr_matrix(ac)]).tocsr(),tr.y.astype(int),sample_weight=wt/wt.mean());assert lr.n_iter_.max()<1000;out['ridge_group_lead_mw_no_status']=lr.predict_proba(hstack([B,csr_matrix(bc)]).tocsr())[:,1]
    return out,fallback

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--root',type=Path,default=ROOT)
    a=ap.parse_args();o=a.root/'outputs';o.mkdir(exist_ok=True,parents=True)
    for name,module,version in [('numpy',np,'2.3.5'),('pandas',pd,'2.2.3'),('scipy',scipy,'1.17.0'),('scikit-learn',sklearn,'1.8.0')]:
        assert module.__version__==version,(name,module.__version__,version)
    manifest=json.loads((a.root/'input_manifest.json').read_text())
    for row in manifest['files']:
        f=a.root/row['path'];assert hashlib.sha256(f.read_bytes()).hexdigest()==row['sha256'],row['path']
    p=pd.read_csv(a.root/'inputs/forecast_panel.csv.gz')
    ad=pd.read_csv(a.root/'inputs/training_admission.csv')
    b=pd.read_csv(a.root/'inputs/baseline_stage.csv')
    old=pd.read_csv(a.root/'expected/r15_prediction_ledger.csv.gz')
    p['plant']=p.key.str.split('|',regex=False).str[0]
    p['am']=p.ascertain.map(month)
    p['lead_bin']=np.where(p.lead<=3,'1-3',np.where(p.lead<=6,'4-6','7-12'))
    meta=pd.read_csv(a.root/'inputs/http_metadata_chronology.csv')
    meta['modified']=pd.to_datetime(meta.http_last_modified,utc=True)
    meta['report_month_end']=pd.to_datetime(meta.report_month_end,utc=True)
    dt=dict(zip(meta.snapshot,meta.modified));end=dict(zip(meta.snapshot,meta.report_month_end))
    p['mod']=p.ascertain.map(dt);assert p['mod'].notna().all()
    rows=[];pred=[];pair=[];train=[];oldchecks=0;chrono=[]
    for rec in ad.itertuples():
        st,h=rec.start,rec.horizon_months;te=p[p.start.eq(st)&p.h.eq(h)].sort_values('key');base=p[p.h.eq(h)&p.am.le(month(st)-2)&~p.plant.isin(te.plant)];assert set(base.plant).isdisjoint(te.plant);assert len(te)==rec.test_rows
        for emb in [None,0,30,60]:
            des='R15_original' if emb is None else f'HTTP_proxy_{emb}d';tr0=base if emb is None else base[base['mod']<=end[st]-pd.Timedelta(days=emb)];tr=tr0[tr0.y.notna()];admit=len(tr)>=50 and tr.start.nunique()>=2
            chrono.append(dict(start=st,h=h,design=des,original_train_rows=len(base),retained_train_rows=len(tr0),known_train_rows=len(tr),training_windows=tr.start.nunique(),admitted=admit,max_training_last_modified=str(tr0['mod'].max()),target_reporting_month_end=str(end[st]),excluded_rows=len(base)-len(tr0)))
            if not admit:continue
            if emb is None:assert len(tr)==rec.train_rows and tr.start.nunique()==rec.train_periods
            for wt in ['count','mw']:
                def w(v):return v.mw.to_numpy(float) if wt=='mw' else np.ones(len(v))
                W=w(te);y=te.y.to_numpy(float);known=~np.isnan(y);unknown=~known;L=wmean(np.nan_to_num(y,nan=0),W);U=wmean(np.nan_to_num(y,nan=1),W);Y=wmean(y[known],W[known]);m,fb=methods(tr,te,wt);m['training_bounds_midpoint']=(wmean(tr0.y.fillna(0),w(tr0))+wmean(tr0.y.fillna(1),w(tr0)))/2*np.ones(len(te))
                if emb is None:
                    q=old[(old.start==st)&(old.h==h)&(old.weight==wt)]
                    for name,g in q.groupby('method'):
                        orig=g.set_index('key').loc[te.key,'p'].to_numpy();assert np.allclose(orig,m[name],atol=1e-9,rtol=1e-9),(st,h,wt,name);oldchecks+=len(orig)
                P={}
                for name,v in m.items():
                    assert len(v)==len(te) and np.all(np.isfinite(v)&(v>=0)&(v<=1));pr=wmean(v,W);pk=wmean(v[known],W[known]);err=abs(pk-Y);bri=wmean((v[known]-y[known])**2,W[known]);P[name]=pr
                    rows.append(dict(start=st,h=h,design=des,weight=wt,method=name,n=len(te),known_n=int(known.sum()),total_weight=W.sum(),known_weight=W[known].sum(),predicted=pr,known_predicted=pk,known_observed=Y,lower=L,upper=U,known_aggregate_abs_error=err,known_brier=bri,known_brier_num=bri*W[known].sum(),known_aggregate_abs_error_num=err*W[known].sum(),fallback_rows=fb.get(name,0)))
                    if emb is None:pred.append(te[['start','h','key','status','mw','y']].assign(method=name,weight=wt,p=v))
                # Exact within-window paired score differences under common unresolved binary labels.
                for name,v in m.items():
                    if name not in ('status_only','status_technology','status_lead','ridge_status_group_lead_mw','ridge_group_lead_mw_no_status'):continue
                    for comp,q in m.items():
                        if name==comp:continue
                        delta0=v*v-q*q;delta1=(1-v)**2-(1-q)**2;k=np.dot(W[known],np.where(y[known]==1,delta1[known],delta0[known]));bl=(k+np.dot(W[unknown],np.minimum(delta0[unknown],delta1[unknown])))/W.sum();bu=(k+np.dot(W[unknown],np.maximum(delta0[unknown],delta1[unknown])))/W.sum();al,au=sorted([abs(P[name]-t)-abs(P[comp]-t) for t in (L,U)])
                        # Test the attained endpoint completions directly rather than just formula order.
                        low_y=np.where(known,np.nan_to_num(y),np.where(delta1<delta0,1.,0.));hi_y=np.where(known,np.nan_to_num(y),np.where(delta1>delta0,1.,0.));assert abs(wmean((v-low_y)**2-(q-low_y)**2,W)-bl)<1e-12;assert abs(wmean((v-hi_y)**2-(q-hi_y)**2,W)-bu)<1e-12
                        pair.append(dict(start=st,h=h,design=des,weight=wt,candidate=name,benchmark=comp,aggregate_delta_lower=al,aggregate_delta_upper=au,brier_delta_lower=bl,brier_delta_upper=bu))
    res=pd.DataFrame(rows);pairs=pd.DataFrame(pair);pr=pd.concat(pred,ignore_index=True);write(res,o/'window_scores.csv');write(pairs,o/'paired_bounds.csv');write(pd.DataFrame(chrono),o/'chronology_admission.csv');pr.to_csv(o/'prediction_ledger.csv.gz',index=False,compression={'method':'gzip','mtime':0},float_format='%.12g',lineterminator='\n')
    summ=res.groupby(['design','h','weight','method']).agg(windows=('start','size'),mean_known_abs_error=('known_aggregate_abs_error','mean'),mean_known_brier=('known_brier','mean'),total_known_weight=('known_weight','sum'),sum_known_brier_num=('known_brier_num','sum'),sum_known_abs_error_num=('known_aggregate_abs_error_num','sum')).reset_index();summ['pooled_known_brier']=summ.sum_known_brier_num/summ.total_known_weight;summ['weighted_mean_window_abs_error']=summ.sum_known_abs_error_num/summ.total_known_weight;write(summ,o/'benchmark_summary.csv')
    for pref in ['aggregate','brier']:
        pairs[pref+'_better']=pairs[pref+'_delta_upper']< -1e-10;pairs[pref+'_worse']=pairs[pref+'_delta_lower']>1e-10;pairs[pref+'_undecided']=~(pairs[pref+'_better']|pairs[pref+'_worse'])
    ps=pairs.groupby(['design','h','weight','candidate','benchmark']).agg(windows=('start','size'),aggregate_better=('aggregate_better','sum'),aggregate_worse=('aggregate_worse','sum'),aggregate_undecided=('aggregate_undecided','sum'),brier_better=('brier_better','sum'),brier_worse=('brier_worse','sum'),brier_undecided=('brier_undecided','sum'),mean_aggregate_lower=('aggregate_delta_lower','mean'),mean_aggregate_upper=('aggregate_delta_upper','mean'),mean_brier_lower=('brier_delta_lower','mean'),mean_brier_upper=('brier_delta_upper','mean')).reset_index();write(ps,o/'paired_summary.csv')
    # Descriptive stability under deletion of an entire test window or target-calendar-year.
    s=res[res.design.eq('R15_original')];deletions=[]
    for (h,wt),g in s.groupby(['h','weight']):
        for field in ['window','year']:
            labels=g.start if field=='window' else g.start.str[:4]
            for item in labels.unique():
                keep=g[labels!=item]
                if keep.empty:continue
                for name,v in keep.groupby('method'):
                    deletions.append(dict(h=h,weight=wt,deleted_type=field,deleted=item,remaining_windows=v.start.nunique(),method=name,mean_known_abs_error=v.known_aggregate_abs_error.mean(),mean_known_brier=v.known_brier.mean()))
    write(pd.DataFrame(deletions),o/'deletion_sensitivity.csv')
    stages=[]
    for (h,st,status),g in p.groupby(['h','start','status']):
        n=len(g);known=g.y.notna();W=g.mw.sum();Y=g.loc[g.y.eq(1),'mw'].sum();U=g.loc[~known,'mw'].sum();stages.append(dict(h=h,start=st,status=status,n=n,known_n=int(known.sum()),yes_n=int(g.y.eq(1).sum()),mw=W,known_mw=g.loc[known,'mw'].sum(),yes_mw=Y,lower_count=g.y.fillna(0).mean(),upper_count=g.y.fillna(1).mean(),lower_mw=Y/W if W else np.nan,upper_mw=(Y+U)/W if W else np.nan))
    write(pd.DataFrame(stages),o/'stage_reference_cards.csv')
    d=pd.read_csv(o/'stage_reference_cards.csv');out=[]
    for (h,s),g in d[d.n.ge(20)].groupby(['h','status']):
        for w in ['count','mw']:
            v=g[g['lower_'+w].notna()&g['upper_'+w].notna()];
            if v.empty:continue
            lo=v.loc[v['lower_'+w].idxmin()];hi=v.loc[v['upper_'+w].idxmax()];den='n' if w=='count' else 'mw';yes='yes_n' if w=='count' else 'yes_mw';known='known_n' if w=='count' else 'known_mw';low=lo[yes];high=hi[yes]+hi[den]-hi[known];assert abs(low/lo[den]-lo['lower_'+w])<1e-10;assert abs(high/hi[den]-hi['upper_'+w])<1e-10
            out.append(dict(source='EIA-860M',horizon_months=h,stage=s,weight=w,periods=len(v),min_n=v.n.min(),max_n=v.n.max(),historical_lower_min_pct=100*lo['lower_'+w],historical_upper_max_pct=100*hi['upper_'+w],min_start=lo.start,min_numerator=low,min_denominator=lo[den],max_start=hi.start,max_numerator=high,max_denominator=hi[den],min_coverage_pct=100*lo[known]/lo[den],max_coverage_pct=100*hi[known]/hi[den],ascertainment_lag_months=3,source_url='https://www.eia.gov/electricity/data/eia860m/',public_release='HOLD',scope='Observed source-record bound envelope; n>=20 editorial screen; no prediction guarantee or physical outcome.'))
    pd.DataFrame(out).to_csv(o/'stage_reference_envelopes.csv',index=False,float_format='%.12g',lineterminator='\n')
    # compare chronology designs on identical retained windows, avoiding misleading averages over different target sets
    w=pd.read_csv(o/'window_scores.csv');x=w[w.design=='R15_original'];z=[]
    for des,g in w[w.design!='R15_original'].groupby('design'):
        v=g.merge(x,on=['start','h','weight','method'],suffixes=('_proxy','_original'),validate='one_to_one')
        for (h,wt,m),q in v.groupby(['h','weight','method']):
            z.append(dict(design=des,h=h,weight=wt,method=m,common_windows=len(q),original_abs_error_pp=100*q.known_aggregate_abs_error_original.mean(),proxy_abs_error_pp=100*q.known_aggregate_abs_error_proxy.mean(),original_brier=q.known_brier_original.mean(),proxy_brier=q.known_brier_proxy.mean()))
    pd.DataFrame(z).to_csv(o/'common_window_chronology.csv',index=False,float_format='%.12g',lineterminator='\n')
    qa=dict(status='PASS',scope='offline selected-field replay; raw workbook re-extraction is a separate archived check',stage_key_vintages=len(b),inherited_prediction_checks=oldchecks,score_cells=len(res),paired_cells=len(pairs),endpoint_brier_checks=len(pairs)*2,prediction_rows=len(pr),stage_reference_cards=len(stages),r15_target_windows=len(ad),chronology_designs=4)
    (o/'qa.json').write_text(json.dumps(qa,indent=2)+'\n');print(qa);print(summ[(summ.design=='R15_original')&(summ.weight=='mw')][['h','method','windows','mean_known_abs_error','mean_known_brier']].to_string(index=False));print(pd.DataFrame(chrono).groupby('design').agg(admitted=('admitted','sum'),excluded_rows=('excluded_rows','sum')))
if __name__=='__main__':main()
