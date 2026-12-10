import pandas as pd, numpy as np
from pathlib import Path
import sys
p=Path(sys.argv[1]); p7=Path(sys.argv[2]); out=Path(sys.argv[3]);out.mkdir(exist_ok=True,parents=True)

import time, hashlib
start=time.time()
F=[c for c in pd.read_csv(p/'pilot.csv.gz',nrows=1).columns if c not in ['Label','domain']]
def hx(d): return pd.util.hash_pandas_object(d[F].astype(float),index=False).to_numpy()
ds=[pd.read_csv(p/'pilot.csv.gz')]
for d in ['CSE','UNSW','ToN']:
 ds.append(pd.read_csv(p/f'{d}_new.csv.gz').assign(domain=d))
ds.append(pd.read_csv(p/'previous_cse_additional.csv.gz').assign(domain='CSE'))
df=pd.concat([d[F+['Label','domain']] for d in ds],ignore_index=True)
df['h']=hx(df)
print(df.shape,df.groupby('domain').size(),df.h.nunique(),time.time()-start)
g=df.groupby(['domain','h']).Label.agg(['size','sum']).reset_index()
print(g.shape)
print(g.groupby('domain').agg(vectors=('h','size'),rows=('size','sum')))
g['minority']=np.minimum(g['sum'],g['size']-g['sum'])
g['ambiguous']=(g['minority']>0)
globalg=df.groupby('h').agg(n=('Label','size'),attacks=('Label','sum'),domains=('domain','nunique'))
globalg['minority']=np.minimum(globalg.attacks,globalg.n-globalg.attacks)
globalg['ambiguous']=globalg.minority>0
print(globalg.agg({'n':'sum','minority':'sum','ambiguous':'sum'}))
print(globalg.groupby(globalg.domains>1).agg(vectors=('n','size'),rows=('n','sum'),ambiguous=('ambiguous','sum'),min_errors=('minority','sum')))
for d,z in g.groupby('domain'):
 print(d,len(z),z.ambiguous.sum(),z.loc[z.ambiguous,'size'].sum(),z.minority.sum(),z.minority.sum()/z['size'].sum())
print("Exact distinct vectors",len(df[F].drop_duplicates()))
print("domain exact distinct",len(df[F+['domain']].drop_duplicates()))
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler,FunctionTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix
from threadpoolctl import threadpool_limits
u=df.drop_duplicates(['domain','h']).copy()
tr=u.h.to_numpy()%10<7
print(tr.sum(),(~tr).sum(), np.intersect1d(u.h[tr],u.h[~tr]).size)
models={'LR':make_pipeline(FunctionTransformer(np.log1p),StandardScaler(),LogisticRegression(max_iter=500,class_weight='balanced')),'HGB':HistGradientBoostingClassifier(max_iter=100,random_state=17,class_weight='balanced')}
res=[]
with threadpool_limits(limits=1):
 for name,m in models.items():
  m.fit(u.loc[tr,F],u.loc[tr,'domain'])
  pred=m.predict(u.loc[~tr,F])
  res.append({'method':name,'accuracy':accuracy_score(u.loc[~tr,'domain'],pred),'balanced_accuracy':balanced_accuracy_score(u.loc[~tr,'domain'],pred)})
  print(res[-1],confusion_matrix(u.loc[~tr,'domain'],pred,labels=['BoT','CSE','ToN','UNSW']))
# check score joins and group-weighted AURC exact ties random as prior; weighted cumulative error
rows=[]
for d in ['CSE','UNSW','ToN']:
 s=pd.read_csv(p7/f'{d}_scores.csv.gz')
 a=pd.read_csv(p/f'{d}_new.csv.gz')
 assert np.array_equal(a.row_id,s.row_id) and np.array_equal(a.Label,s.label)
 s['h']=hx(a)
 for subset,z in [('all',s),('novel',s[s.novel])]:
  weights=1/z.groupby('h').h.transform('size').to_numpy()
  for model,selector in [('Stable_pool','confidence'),('Stable_pool','support'),('Stable_pool','conflict'),('Stable_pool','conflict_adjusted'),('Balanced_LR','confidence'),('Balanced_LR','random')]:
   err=(z[model+'_pred'].to_numpy()!=z.label.to_numpy()).astype(float)
   order=np.lexsort((z.tie.to_numpy(),-z[model+'_'+selector].to_numpy()))
   for weighting,w in [('row',np.ones(len(z))),('vector',weights)]:
    w=w[order]; e=err[order]; cum=np.cumsum(w); risk=np.cumsum(w*e)/cum
    rows.append(dict(domain=d,subset=subset,model=model,selector=selector,weighting=weighting,n=len(z),vectors=z.h.nunique(),aurc=np.sum(w*risk)/sum(w),full_risk=np.sum(w*e)/sum(w)))
rr=pd.DataFrame(rows)
print(rr.groupby(['subset','weighting','model','selector'])[['aurc','full_risk']].mean().round(4).to_string())
assert len(df[F].drop_duplicates())==df.h.nunique()
assert len(df[F+['domain']].drop_duplicates())==len(g)
g.groupby('domain').agg(rows=('size','sum'),vectors=('h','size'),ambiguous_vectors=('ambiguous','sum'),minimum_errors=('minority','sum')).to_csv(out/'domain_vector_audit.csv')
globalg.groupby(globalg.domains>1).agg(vectors=('n','size'),rows=('n','sum'),ambiguous=('ambiguous','sum'),min_errors=('minority','sum')).to_csv(out/'cross_domain_vector_audit.csv')
pd.DataFrame(res).to_csv(out/'provenance_metrics.csv',index=False)
rr.to_csv(out/'weighted_selective_metrics.csv',index=False)
rr.groupby(['subset','weighting','model','selector'])[['aurc','full_risk']].mean().to_csv(out/'weighted_selective_macro.csv')
