"""Exploratory source-only conflict-aware evidence, not a normalized BN posterior."""
import sys,json,time
from pathlib import Path
import numpy as np,pandas as pd
from scipy.special import expit
from sklearn.preprocessing import KBinsDiscretizer,StandardScaler,FunctionTransformer
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score,average_precision_score,brier_score_loss,balanced_accuracy_score
from threadpoolctl import threadpool_limits
from v05_evaluate import F,hx
R=Path(__file__).parent
P=Path(sys.argv[1]) if len(sys.argv)>1 else R.parent/'CyberStableBN_v05'
def table(x,y,j,pa,k):
    a=x[:,pa] if pa>=0 else np.zeros(len(x),int)
    return np.bincount((y*k+a)*k+x[:,j],minlength=2*k*k).reshape(2,k,k)
def local(t):
    t=t+1.
    z=np.log(t/t.sum(-1,keepdims=True))
    return z[1]-z[0]
def fit_evidence(x,y,d,parents,k=5):
    result=[]
    for j,pa in enumerate(parents):
        t=table(x,y,j,pa,k); pool=local(t)
        counts=np.array([table(x[d==s],y[d==s],j,pa,k) for s in np.unique(d)])
        # Same smoothing for all source domains. Source context support in both classes.
        ev=np.array([local(c) for c in counts])
        support=np.min(counts.sum(-1),axis=(0,1))>=5
        observed=(counts.sum(axis=1).min(axis=0)>=5)&support[:,None]
        consistent=(np.all(ev>0,axis=0)|np.all(ev<0,axis=0))&observed
        mean=ev.mean(0)
        consensus=np.where(consistent,np.sign(mean)*np.min(np.abs(ev),axis=0),0.)
        gate=np.where(consistent & (np.sign(pool)==np.sign(mean)),pool,0.)
        result.append(dict(pool=pool,mean=mean,consensus=consensus,gate=gate,consistent=consistent,observed=observed,conflict=(np.min(ev,axis=0)<0)&(np.max(ev,axis=0)>0)&observed))
    return result
def predict(x,pa,tables,mode):
    z=np.zeros(len(x)); active=np.zeros(len(x),int)
    for j,a in enumerate(pa):
        r=x[:,a] if a>=0 else np.zeros(len(x),int)
        v=tables[j][mode][r,x[:,j]]
        z+=v;active+=(v!=0)
    return expit(z),active
def metrics(y,q):
    return dict(n=len(y),prevalence=y.mean(),auroc=roc_auc_score(y,q),auprc=average_precision_score(y,q),brier=brier_score_loss(y,q),balanced_accuracy=balanced_accuracy_score(y,q>=.5))
def run(target):
    pilot=pd.read_csv(P/'pilot.csv.gz'); test=pd.read_csv(P/f'{target}_new.csv.gz')
    train=pilot[pilot.domain!=target]
    x=train[F].to_numpy(float); y=train.Label.to_numpy(int); d=train.domain.to_numpy()
    xt=test[F].to_numpy(float); yt=test.Label.to_numpy(int)
    ht=hx(xt); hs=hx(x); old=hx(pilot[F]); extra=hx(pd.read_csv(P/'previous_cse_additional.csv.gz')[F])
    novel=~np.isin(ht,np.unique(np.r_[old,extra]))
    tr=hs%10<7
    x=x[tr];y=y[tr];d=d[tr]
    disc=KBinsDiscretizer(n_bins=5,encode='ordinal',strategy='quantile',subsample=None,quantile_method='averaged_inverted_cdf').fit(x)
    z=disc.transform(x).astype(int); zt=disc.transform(xt).astype(int)
    rows=[]; diag=[]; pred=[]
    def add(name,q,active=None):
        for sub,mask in [('all',np.ones(len(yt),bool)),('novel_vectors',novel)]:
            rows.append(dict(target=target,method=name,subset=sub,**metrics(yt[mask],q[mask]),mean_active=np.mean(active[mask]) if active is not None else np.nan))
        pred.append(pd.DataFrame(dict(row_id=test.row_id,label=yt,novel=novel,method=name,prob=q)))
    parents=next(a['parents'] for a in json.loads((P/f'{target}_structures.json').read_text()) if a['method']=='Stable' and a['seed']==17)
    for kind,pa in [('NB',[-1]*len(F)),('Stable',parents)]:
        tables=fit_evidence(z,y,d,pa)
        for j,t in enumerate(tables):
            a=pa[j];r=zt[:,a] if a>=0 else np.zeros(len(zt),int);idx=(r,zt[:,j])
            diag.append(dict(target=target,structure=kind,feature=F[j],parent=F[a] if a>=0 else '',observed_fraction=t['observed'][idx].mean(),conflict_fraction=t['conflict'][idx].mean(),consistent_fraction=t['consistent'][idx].mean()))
        for mode in ('pool','mean','gate','consensus'):
            q,active=predict(zt,pa,tables,mode);add(kind+'_'+mode,q,active)
    for mode in ('ordinary','domain_class_balanced'):
        model=make_pipeline(FunctionTransformer(np.log1p),StandardScaler(),LogisticRegression(max_iter=1000))
        w=np.ones(len(y))
        if mode!='ordinary':
            for s in np.unique(d):
                for c in (0,1):
                    mask=(d==s)&(y==c);w[mask]=len(y)/(2*len(np.unique(d))*mask.sum())
        model.fit(x,y,logisticregression__sample_weight=w);add('Logistic_'+mode,model.predict_proba(xt)[:,1])
    add('Constant_half',np.full(len(yt),.5))
    pd.DataFrame(rows).to_csv(R/f'{target}_metrics.csv',index=False)
    pd.DataFrame(diag).to_csv(R/f'{target}_diagnostics.csv',index=False)
    pd.concat(pred).to_csv(R/f'{target}_predictions.csv.gz',index=False)
    print(target,len(test),novel.sum(),flush=True)
if __name__=='__main__':
    with threadpool_limits(limits=1):
        for t in (sys.argv[2:] or ['CSE','UNSW','ToN']):run(t)
