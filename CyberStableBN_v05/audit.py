from pathlib import Path
import numpy as np,pandas as pd,json
from sklearn.metrics import roc_auc_score,average_precision_score,balanced_accuracy_score
R=Path(__file__).parent
rows=[];checks=[];structures=[]
for dom in ['CSE','UNSW','ToN']:
    m=pd.read_csv(R/f'{dom}_metrics.csv')
    p=pd.read_csv(R/f'{dom}_predictions.csv.gz')
    t=pd.read_csv(R/f'{dom}_new.csv.gz')
    assert t.row_id.is_unique
    labels=t.set_index('row_id').Label
    assert (p.label.to_numpy()==labels.loc[p.row].to_numpy()).all()
    for (seed,method),g in p.groupby(['seed','method'],sort=False):
        assert len(g)==len(t) and g.row.is_unique
        for subset,mask in [('all',np.ones(len(g),bool)),('novel_vectors',g.novel.to_numpy(bool))]:
            y=g.label.to_numpy()[mask];q=g.prob.to_numpy()[mask]
            b=(q-y)**2
            z=dict(auroc=roc_auc_score(y,q),auprc=average_precision_score(y,q),brier=b.mean(),balanced_accuracy=balanced_accuracy_score(y,q>=.5))
            ref=m[(m.seed==seed)&(m.method==method)&(m.subset==subset)].iloc[0]
            dif=max(abs(z[k]-ref[k]) for k in z)
            assert dif<1e-10
            checks.append(dict(domain=dom,seed=int(seed),method=method,subset=subset,max_diff=dif))
            rows.append(dict(target=dom,seed=seed,method=method,subset=subset,n=len(y),prevalence=y.mean(),balanced_brier=.5*(b[y==0].mean()+b[y==1].mean()),constant_half_brier=.25,**z))
    s=json.loads((R/f'{dom}_structures.json').read_text())
    for seed in [17,43,91]:
        stable=next(a['parents'] for a in s if a['seed']==seed and a['method']=='Stable')
        support=next(a['parents'] for a in s if a['seed']==seed and a['method']=='Support')
        a=p[(p.seed==seed)&(p.method=='Stable')].sort_values('row')
        b=p[(p.seed==seed)&(p.method=='Support')].sort_values('row')
        delta=np.max(np.abs(a.prob.to_numpy()-b.prob.to_numpy()))
        structures.append(dict(domain=dom,seed=seed,identical_parents=stable==support,edge_count_stable=sum(v>=0 for v in stable),max_probability_difference=delta))
    print(dom,'verified',len(p),flush=True)
d=pd.DataFrame(rows);d.to_csv(R/'verified_metrics.csv',index=False)
macro=d.groupby(['subset','target','method'])[['auroc','auprc','brier','balanced_accuracy','balanced_brier']].mean().groupby(['subset','method']).mean()
macro.to_csv(R/'macro.csv')
pd.DataFrame(structures).to_csv(R/'structure_comparison.csv',index=False)
pd.DataFrame(checks).to_csv(R/'metric_replay.csv',index=False)
print(macro.round(4))
print(pd.DataFrame(structures))
print('replayed metric rows',len(checks))
