"""Reviewer-requested post-hoc source-only HGB sensitivity; no target-driven tuning.
Usage: python hgb_source_tuning.py --v5 PATH --out PATH
"""
import argparse,itertools,json
from pathlib import Path
import numpy as np,pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score,average_precision_score,brier_score_loss,balanced_accuracy_score
from threadpoolctl import threadpool_limits
parser=argparse.ArgumentParser();parser.add_argument('--v5',type=Path,required=True);parser.add_argument('--out',type=Path,required=True);a=parser.parse_args();a.out.mkdir(exist_ok=True,parents=True)
F=['IN_BYTES','IN_PKTS','OUT_BYTES','OUT_PKTS','FLOW_DURATION_MILLISECONDS','MIN_IP_PKT_LEN','MAX_IP_PKT_LEN','SRC_TO_DST_AVG_THROUGHPUT','DST_TO_SRC_AVG_THROUGHPUT','RETRANSMITTED_IN_BYTES','RETRANSMITTED_OUT_BYTES','RETRANSMITTED_IN_PKTS','RETRANSMITTED_OUT_PKTS']
def hx(x):return pd.util.hash_pandas_object(pd.DataFrame(np.asarray(x,dtype=float)),index=False).to_numpy()
def metrics(y,p):return dict(auroc=roc_auc_score(y,p),auprc=average_precision_score(y,p),brier=brier_score_loss(y,p),balanced_accuracy=balanced_accuracy_score(y,p>=.5))
pilot=pd.read_csv(a.v5/'pilot.csv.gz'); old=hx(pilot[F]); extra=hx(pd.read_csv(a.v5/'previous_cse_additional.csv.gz')[F])
grid=[dict(max_iter=i,learning_rate=r,max_leaf_nodes=l,l2_regularization=z,early_stopping=False) for (i,r),l,z in itertools.product([(100,.1),(200,.05),(200,.1)],[15,31],[0.,1.])]
res=[];sel=[];validation=[]
with threadpool_limits(limits=1):
 for target in ['CSE','UNSW','ToN']:
  train=pilot[pilot.domain!=target]; x=train[F].to_numpy(float);y=train.Label.to_numpy();d=train.domain.to_numpy();h=hx(x);tr=h%10<7
  assert not np.intersect1d(h[tr],h[~tr]).size
  test=pd.read_csv(a.v5/f'{target}_new.csv.gz'); xt=test[F].to_numpy(float)
  novel=~np.isin(hx(xt),np.unique(np.r_[old,extra])); yt=test.Label.to_numpy()
  ds=sorted(set(d)); best=None
  for k,params in enumerate(grid):
   model=HistGradientBoostingClassifier(**params,random_state=17).fit(x[tr],y[tr]); p=model.predict_proba(x[~tr])[:,1]; yd=y[~tr]; dd=d[~tr]
   aucs=[roc_auc_score(yd[dd==dom],p[dd==dom]) for dom in ds]; score=np.mean(aucs)
   validation.append(dict(target=target,candidate=k,parameters=json.dumps(params),mean_validation_auroc=score,**{f'val_{dom}':v for dom,v in zip(ds,aucs)}))
   if best is None or score>best[0]: best=(score,k,model)
  sc,k,model=best
  sel.append(dict(target=target,candidate=k,parameters=json.dumps(grid[k]),source_fit_rows=int(tr.sum()),source_validation_rows=int((~tr).sum()),source_hash_overlap=0,source_macro_auroc=sc))
  base=HistGradientBoostingClassifier(max_iter=100,random_state=17).fit(x[tr],y[tr])
  for method,m in [('HGB_original_replay',base),('HGB_source_tuned',model)]:
   p=m.predict_proba(xt)[:,1]
   for sub,mask in [('all',np.ones(len(yt),bool)),('novel_vectors',novel)]:res.append(dict(target=target,method=method,subset=sub,n=int(mask.sum()),**metrics(yt[mask],p[mask])))
  print(target,sel[-1],res[-4:],flush=True)
  pd.DataFrame(res).to_csv(a.out/'hgb_target_metrics.csv',index=False)
  pd.DataFrame(sel).to_csv(a.out/'hgb_selected.csv',index=False)
  pd.DataFrame(validation).to_csv(a.out/'hgb_source_grid.csv',index=False)
pd.DataFrame(res).groupby(['method','subset'])[['auroc','auprc','brier','balanced_accuracy']].mean().reset_index().to_csv(a.out/'hgb_macro.csv',index=False)
