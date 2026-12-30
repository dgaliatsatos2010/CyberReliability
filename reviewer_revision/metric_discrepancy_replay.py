"""Recompute reviewer-comment-7 values from stored per-row predictions."""
import argparse
from pathlib import Path
import numpy as np,pandas as pd
from sklearn.metrics import roc_auc_score,brier_score_loss,balanced_accuracy_score
p=argparse.ArgumentParser()
for n in ['v5','v6','out']:p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
rows=[]
for ver,base,methods in [('v05',a.v5,['Stable','Stable_uniform','NB','Logistic']),('v06',a.v6,['Stable_pool','Stable_gate','NB_pool','NB_gate','Logistic_domain_class_balanced','Logistic_ordinary'])]:
 for d in ['CSE','UNSW','ToN']:
  x=pd.read_csv(base/f'{d}_predictions.csv.gz')
  x=x[x.novel & x.method.isin(methods)].copy()
  if 'seed' not in x:x['seed']=17
  for (method,seed),z in x.groupby(['method','seed']):
   y=z.label.to_numpy();q=z.prob.to_numpy()
   rows.append(dict(version=ver,domain=d,method=method,seed=seed,n=len(z),auroc=roc_auc_score(y,q),brier=brier_score_loss(y,q),balanced_accuracy=balanced_accuracy_score(y,q>=.5)))
df=pd.DataFrame(rows);df.to_csv(a.out/'discrepancy_detail.csv',index=False)
m=df.groupby(['version','domain','method'])[['auroc','brier','balanced_accuracy']].mean().groupby(['version','method']).mean().reset_index()
for v,base in [('v05',a.v5),('v06',a.v6)]:
 orig=pd.read_csv(base/'macro.csv');o=orig[orig.subset=='novel_vectors'];j=m[m.version==v].merge(o,on='method',suffixes=('_new','_old'))
 for c in ['auroc','brier','balanced_accuracy']:assert np.allclose(j[c+'_new'],j[c+'_old'],atol=1e-10)
m.to_csv(a.out/'discrepancy_macro.csv',index=False)
print(m.to_string(index=False))
