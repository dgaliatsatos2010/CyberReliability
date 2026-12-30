"""Reviewer-requested post-hoc diagnostics. Requires retained v05/v07/IOT/prior artifacts.
Usage: python revision_checks.py --v5 PATH --v7 PATH --iot PATH --release PATH --out PATH
"""
import argparse,hashlib,importlib.util,itertools,json,sys
from pathlib import Path
import numpy as np,pandas as pd
from threadpoolctl import threadpool_limits
parser=argparse.ArgumentParser()
for name in ['v5','v7','iot','release','out']:parser.add_argument('--'+name,type=Path,required=True)
a=parser.parse_args();a.out.mkdir(exist_ok=True,parents=True)
def loadmod(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
f=json.loads((a.iot/'freeze.json').read_text())
assert sha(a.iot/'evaluate.py')==f['code_sha256']
assert all(sha(a.v5/k)==v for k,v in f['sources'].items())
# Verify archived score hashes using the original v07 manifest.
hashrows=[]
for line in (a.v7/'SHA256SUMS.txt').read_text().splitlines():
 if not line.strip():continue
 digest,fn=line.split(maxsplit=1);fn=fn.strip().lstrip('*')
 p=a.v7/Path(fn).name
 if p.name.endswith('_scores.csv.gz'):
  actual=sha(p);assert actual==digest,(p.name,actual,digest);hashrows.append(dict(file=p.name,sha256=actual))
assert len(hashrows)==3,hashrows
for k,v in f['sources'].items():hashrows.append(dict(file=k,sha256=v))
hashrows.append(dict(file='frozen evaluate.py',sha256=f['code_sha256']))
pd.DataFrame(hashrows).to_csv(a.out/'verified_input_hashes.csv',index=False)
# Exact-vector bootstrap within each fixed target domain; paired rank-weighted
# empirical AURC at the original score and tie order. Cluster draw multiplicity
# multiplies each row weight, original group-normalized weights fixed.
rng=np.random.default_rng(20261230);B=1000
F=[c for c in pd.read_csv(a.v5/'pilot.csv.gz',nrows=1).columns if c not in ['domain','Label']]
contrasts=[('adjusted_minus_confidence','conflict_adjusted','confidence'),('support_minus_confidence','support','confidence'),('support_minus_adjusted','support','conflict_adjusted')]
selectors=['confidence','conflict_adjusted','support','conflict','lr_confidence']
points=[];draws={};details=[]
def aurc(w,e):
 c=np.cumsum(w);risk=np.divide(np.cumsum(w*e),c,out=np.zeros_like(c,dtype=float),where=c>0)
 return np.dot(w,risk)/c[-1]
with threadpool_limits(limits=1):
 for domain in ['CSE','UNSW','ToN']:
  d=pd.read_csv(a.v5/f'{domain}_new.csv.gz')
  s=pd.read_csv(a.v7/f'{domain}_scores.csv.gz')
  assert np.array_equal(d.row_id,s.row_id) and np.array_equal(d.Label,s.label)
  h=pd.util.hash_pandas_object(d[F].astype(float),index=False).to_numpy()
  assert pd.DataFrame(d[F]).drop_duplicates().shape[0]==len(np.unique(h))
  for subset,mask in [('all',np.ones(len(s),bool)),('novel',s.novel.to_numpy(bool))]:
   z=s[mask];_,inv,cnt=np.unique(h[mask],return_inverse=True,return_counts=True)
   G=len(cnt);base={'row':np.ones(len(z)),'vector':1/cnt[inv]}
   o={};err={};gp={};baseorder={}
   for sel in selectors:
    model='Balanced_LR' if sel=='lr_confidence' else 'Stable_pool'
    score='confidence' if sel=='lr_confidence' else sel
    order=np.lexsort((z.tie.to_numpy(),-z[model+'_'+score].to_numpy()))
    o[sel]=order;err[sel]=(z[model+'_pred'].to_numpy()!=z.label.to_numpy()).astype(float)[order]
    gp[sel]=inv[order];baseorder[sel]={w:weight[order] for w,weight in base.items()}
    for w in base:points.append(dict(domain=domain,subset=subset,weighting=w,selector=sel,n=len(z),vectors=G,aurc=aurc(baseorder[sel][w],err[sel])))
   boot=np.empty((B,2,3))
   for b in range(B):
    multiplicity=np.bincount(rng.integers(G,size=G),minlength=G)
    for wi,w in enumerate(base):
     for j,sel in enumerate(selectors[:3]):
      boot[b,wi,j]=aurc(baseorder[sel][w]*multiplicity[gp[sel]],err[sel])
   for wi,w in enumerate(base):
    for name,l,r in contrasts:
     v=boot[:,wi,selectors.index(l)]-boot[:,wi,selectors.index(r)]
     draws[(domain,subset,w,name)]=v
   print(domain,subset,len(z),G,flush=True)
  pd.DataFrame(points).to_csv(a.out/'aurc_domain.csv',index=False)
 p=pd.DataFrame(points)
 original=pd.read_csv(a.release/'CyberStableBN_reliability_audit/weighted_selective_metrics.csv')
 for _,r in p.iterrows():
  model='Balanced_LR' if r.selector=='lr_confidence' else 'Stable_pool';sel='confidence' if r.selector=='lr_confidence' else r.selector
  orig=original[(original.domain==r.domain)&(original.subset==r.subset)&(original.weighting==r.weighting)&(original.model==model)&(original.selector==sel)].aurc
  assert len(orig)==1 and abs(orig.iloc[0]-r.aurc)<1e-10,(r,orig)
 for subset in ['all','novel']:
  for w in ['row','vector']:
   for name,l,r in contrasts:
    zz=p[(p.subset==subset)&(p.weighting==w)].pivot(index='domain',columns='selector',values='aurc')
    obs=zz[l]-zz[r]
    for domain,v in obs.items():
     lo,hi=np.quantile(draws[(domain,subset,w,name)],[.025,.975])
     details.append(dict(domain=domain,subset=subset,weighting=w,contrast=name,estimate=v,lower=lo,upper=hi,domain_min=np.nan,domain_max=np.nan))
    dr=np.mean([draws[(d,subset,w,name)] for d in obs.index],axis=0);lo,hi=np.quantile(dr,[.025,.975])
    details.append(dict(domain='macro',subset=subset,weighting=w,contrast=name,estimate=obs.mean(),lower=lo,upper=hi,domain_min=obs.min(),domain_max=obs.max()))
 pd.DataFrame(details).to_csv(a.out/'aurc_cluster_bootstrap.csv',index=False)
 # Concentration: exact 13-feature grouping, archived weights retained and
 # remaining mass renormalized after removal, separate ranking for each weighting.
 ps=loadmod('prior',a.release/'CyberStableBN_prior_sensitivity/prior_sensitivity.py')
 # load expects v05 under same root as frozen source code; use same verified
 # source inputs without modifying the archive; reconstruct grouping explicitly.
 frames=[]
 for k,dom in [('pilot.csv.gz',None),('previous_cse_additional.csv.gz','CSE'),('CSE_new.csv.gz','CSE'),('ToN_new.csv.gz','ToN'),('UNSW_new.csv.gz','UNSW')]:
  t=pd.read_csv(a.v5/k)
  if dom is not None:t['domain']=dom
  frames.append(t[F+['domain','Label']])
 s=pd.concat(frames,ignore_index=True);v=s[F].groupby(F,sort=False,dropna=False).ngroup().to_numpy()
 g=pd.DataFrame(dict(vector=v,domain=s.domain,label=s.Label)).groupby(['vector','domain','label'],sort=False).size().unstack(fill_value=0).reindex(columns=[0,1],fill_value=0).rename(columns={0:'n0',1:'n1'}).reset_index()
 cr=[]
 for prior in [None,.5]:
  _,t=ps.calculate(g,prior);t=t.assign(local=np.minimum(t.a,t.b))
  z=t.groupby('vector')[['a','b','mass','local']].sum();z['delta']=(np.minimum(z.a,z.b)-z.local).clip(lower=0);z['row_count']=g.assign(n=g.n0+g.n1).groupby('vector').n.sum()
  z=z.sort_values(['delta','row_count'],ascending=False,kind='stable')
  total=z.delta.sum()
  for k in [0,1,2,5,10,25,100]:
   combos=[tuple(range(k))]
   for combo in combos:
    rem=z.iloc[list(combo)];rr=z.drop(rem.index)
    cr.append(dict(weighting='empirical' if prior is None else 'equal_domain_class',analysis='cumulative',removed_ranks=';'.join(str(i+1) for i in combo) or 'none',k=k,removed_rows=int(rem.row_count.sum()),removed_excess_share=rem.delta.sum()/total,remaining_excess=rr.delta.sum()/rr.mass.sum()))
  for k in [1,2]:
   for combo in itertools.combinations(range(5),k):
    rem=z.iloc[list(combo)];rr=z.drop(rem.index)
    cr.append(dict(weighting='empirical' if prior is None else 'equal_domain_class',analysis='top5_leave_out',removed_ranks=';'.join(str(i+1) for i in combo),k=k,removed_rows=int(rem.row_count.sum()),removed_excess_share=rem.delta.sum()/total,remaining_excess=rr.delta.sum()/rr.mass.sum()))
 pd.DataFrame(cr).to_csv(a.out/'concentration_sensitivity.csv',index=False)
 print('concentration done',flush=True)
 # Frozen external replay and exact six-capture cluster bootstrap from paired
 # capture estimates. This is post hoc and conditional on six convenience captures.
 m=loadmod('frozen',a.iot/'evaluate.py');ss=m.load_source(a.v5);model,thr,aud=m.fit(ss)
 er=[];coverage=[];capturehash=[]
 for cap,t,excluded,digest in m.load_target(a.iot/'IoT23_six_labeled_captures.zip'):
  x,h=m.features(t); unique,inv,cnt=np.unique(h,return_inverse=True,return_counts=True)
  methods=m.score(model,x,h);y=t.y.to_numpy()
  er+=m.evaluate(model,thr,t,cap)
  capturehash.append(dict(capture=cap,sha256=digest,rows=len(t),excluded=excluded))
  row=dict(capture=cap,unique_vectors=len(unique))
  for name in ['NB_random','balanced_logistic']:
   prob,score=methods[name];w=1/cnt[inv];o=np.argsort(-score,kind='stable');end=np.r_[np.flatnonzero(score[o][1:]!=score[o][:-1]),len(o)-1]
   cv=np.cumsum(w[o])[end]/np.sum(w);idx=min(np.searchsorted(cv,.8),len(cv)-1);accept=score>=score[o][end[idx]];row[name+'_accepted_vectors']=len(np.unique(h[accept]));row[name+'_coverage']=row[name+'_accepted_vectors']/len(unique)
   if name=='NB_random':ar=set(h[accept])
   else:row['same_accepted_vectors']=ar==set(h[accept])
  coverage.append(row)
 ext=pd.DataFrame(er);old=pd.read_csv(a.iot/'metrics.csv');join=old.merge(ext,on=['group','method','weighting'],suffixes=('_old','_new'));assert len(join)==60
 for c in ['aurc','coverage80','fixed_coverage','full_error','auroc']:assert np.allclose(join[c+'_old'],join[c+'_new'],atol=1e-10,equal_nan=True),c
 pd.DataFrame(capturehash).to_csv(a.out/'verified_capture_hashes.csv',index=False);pd.DataFrame(coverage).to_csv(a.out/'iot_tie_coverage.csv',index=False)
 ext.to_csv(a.out/'iot_replayed_metrics.csv',index=False)
 c=ext[ext.weighting=='vector'].pivot(index='group',columns='method',values='aurc')
 v=(c.NB_support-c.NB_confidence).to_numpy();b=v[np.array(list(itertools.product(range(6),repeat=6)))].mean(axis=1)
 lo,hi=np.quantile(b,[.025,.975])
 ic=pd.DataFrame({'capture':c.index,'support_minus_confidence':v,'leave_one_capture_out_mean':(sum(v)-v)/5});ic.to_csv(a.out/'iot_capture_sensitivity.csv',index=False)
 pd.DataFrame([dict(contrast='support_minus_confidence',estimate=v.mean(),lower=lo,upper=hi,min_capture=v.min(),max_capture=v.max(),n_captures=6,n_ordered_bootstrap_samples=len(b),loo_min=ic.leave_one_capture_out_mean.min(),loo_max=ic.leave_one_capture_out_mean.max())]).to_csv(a.out/'iot_capture_bootstrap.csv',index=False)
 print('IoT replay and bootstrap done',flush=True)
