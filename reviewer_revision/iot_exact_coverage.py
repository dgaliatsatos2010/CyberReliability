"""Audit the nominal 80% threshold in the frozen evaluator; preserve its scores,
AURC and source-fixed threshold. Use integer counts for 4/5 batch coverage."""
import argparse,importlib.util,json
from pathlib import Path
import numpy as np,pandas as pd
from threadpoolctl import threadpool_limits
parser=argparse.ArgumentParser()
for n in ['v5','iot','out']:parser.add_argument('--'+n,type=Path,required=True)
a=parser.parse_args();a.out.mkdir(exist_ok=True,parents=True)
spec=importlib.util.spec_from_file_location('frozen',a.iot/'evaluate.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
f=json.loads((a.iot/'freeze.json').read_text());assert m.sha(a.iot/'evaluate.py')==f['code_sha256'];assert all(m.sha(a.v5/k)==v for k,v in f['sources'].items())
r=[]
with threadpool_limits(limits=1):
 model,thr,aud=m.fit(m.load_source(a.v5))
 for cap,t,excluded,digest in m.load_target(a.iot/'IoT23_six_labeled_captures.zip'):
  x,h=m.features(t);y=t.y.to_numpy();u,idx,inv,cnt=np.unique(h,return_index=True,return_inverse=True,return_counts=True)
  for name,(p,s) in m.score(model,x,h).items():
   assert np.array_equal(s[idx][inv],s)
   pred=p>=.5
   for weighting in ['row','vector']:
    rank=s if weighting=='row' else s[idx];n=len(rank);order=np.argsort(-rank,kind='stable')
    end=np.r_[np.flatnonzero(rank[order][1:]!=rank[order][:-1]),n-1]
    endpoint=end[np.flatnonzero(5*(end+1)>=4*n)[0]]
    accept=s>=rank[order][endpoint];w=np.ones(len(t)) if weighting=='row' else 1/cnt[inv]
    old=m.measure(y,p,s,w,thr[name]);actual=accept.sum()/len(t) if weighting=='row' else len(np.unique(h[accept]))/len(u)
    fc=w[accept&~pred&(y==1)].sum()/w[y==1].sum() if (y==1).any() else np.nan
    fa=w[accept&pred&(y==0)].sum()/w[y==0].sum() if (y==0).any() else np.nan
    r.append(dict(capture=cap,method=name,weighting=weighting,old_coverage=old['coverage80'],exact_coverage=actual,old_false_clear=old['false_clear80'],exact_false_clear=fc,old_false_alert=old['false_alert80'],exact_false_alert=fa,old_risk=old['risk80'],exact_risk=np.average(pred[accept]!=y[accept],weights=w[accept])))
df=pd.DataFrame(r);df.to_csv(a.out/'iot_exact_coverage.csv',index=False)
df.groupby(['method','weighting']).mean(numeric_only=True).reset_index().to_csv(a.out/'iot_exact_coverage_macro.csv',index=False)
print(df.loc[abs(df.old_coverage-df.exact_coverage)>1e-10].to_string(index=False))
print(df.groupby(['method','weighting']).mean(numeric_only=True).loc[(slice(None),'vector'),:].to_string())
