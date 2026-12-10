"""Exploratory selective classification; no target labels used to choose scores.
Run: python run.py /path/to/CyberStableBN_v05 /path/to/CyberStableBN_v06
"""
import sys,json
from pathlib import Path
import numpy as np,pandas as pd
from scipy.special import expit
from sklearn.preprocessing import KBinsDiscretizer,StandardScaler,FunctionTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score
from threadpoolctl import threadpool_limits
P=Path(sys.argv[1]); V=Path(sys.argv[2]); sys.path.insert(0,str(V))
from v05_evaluate import F,hx
from run import fit_evidence,table,local
R=Path(__file__).parent
def scores(z,pa,tabs,ev):
    pool=np.zeros(len(z));gate=pool.copy();conf=pool.copy();obs=pool.copy()
    ds=np.zeros((len(ev[0]),len(z))); low=pool.copy(); high=pool.copy()
    for j,a in enumerate(pa):
        r=z[:,a] if a>=0 else np.zeros(len(z),int);idx=(r,z[:,j])
        t=tabs[j]; p=t['pool'][idx]; e=ev[j][:,r,z[:,j]]
        pool+=p;gate+=t['gate'][idx];conf+=t['conflict'][idx];obs+=t['observed'][idx]
        ds+=e
        # Supported local envelope; include zero to represent absent evidence.
        ok=t['observed'][idx]
        low+=np.where(ok,np.minimum(e.min(0),0),0)
        high+=np.where(ok,np.maximum(e.max(0),0),0)
    # Domain-wise lower margin; not a confidence bound.
    s=np.where(pool>=0,1,-1)
    margin=(ds*s).min(0)
    # Fixed heuristic with no fit on target. Magnitude bounded by tanh.
    reliability=np.tanh(np.abs(pool)/2)*(obs-conf)/len(pa)
    return pool,gate,conf/len(pa),obs/len(pa),margin,reliability,ds.std(0)
def measure(y,pred,accept):
    yy=y[accept]; pp=pred[accept]
    n0=(y==0).sum(); n1=(y==1).sum()
    a0=(yy==0).sum(); a1=(yy==1).sum()
    fp=((yy==0)&(pp==1)).sum();fn=((yy==1)&(pp==0)).sum();tp=a1-fn
    fpr=fp/a0 if a0 else np.nan;fnr=fn/a1 if a1 else np.nan
    return dict(n=len(y),accepted=len(yy),coverage=len(yy)/len(y),risk=(fp+fn)/len(yy) if len(yy) else np.nan,
      balanced_risk=(fpr+fnr)/2, fpr=fpr,fnr=fnr, benign_coverage=a0/n0,attack_coverage=a1/n1,
      attack_detected=tp/n1, attack_wrongly_cleared=fn/n1,attack_deferred=1-a1/n1)
def evaluate(y,pred,score,tie,cal):
    order=np.lexsort((tie,-score)); err=(y[order]!=pred[order]).astype(int)
    aurc=(np.cumsum(err)/np.arange(1,len(y)+1)).mean()
    e=(y!=pred).astype(int); error_auc=roc_auc_score(e,-score) if len(np.unique(e))==2 else np.nan
    for c in [.2,.4,.6,.8,.9,1.]:
        keep=np.zeros(len(y),bool);keep[order[:max(1,int(np.floor(c*len(y))))]]=True
        yield 'batch',c,measure(y,pred,keep),aurc,error_auc
    for c in [.6,.8,.9]:
        threshold=np.quantile(cal,1-c);keep=score>=threshold
        yield 'source_threshold',c,measure(y,pred,keep),aurc,error_auc
def main():
    pilot=pd.read_csv(P/'pilot.csv.gz'); extra=pd.read_csv(P/'previous_cse_additional.csv.gz')
    old=np.unique(np.r_[hx(pilot[F]),hx(extra[F])]);rows=[];audits=[]
    for target in ['CSE','UNSW','ToN']:
        train=pilot[pilot.domain!=target]; test=pd.read_csv(P/f'{target}_new.csv.gz')
        x=train[F].to_numpy(float);y=train.Label.to_numpy(int);d=train.domain.to_numpy()
        xt=test[F].to_numpy(float);yt=test.Label.to_numpy(int);hs=hx(x);ht=hx(xt)
        fit=hs%10<7; cal=~fit; novel=~np.isin(ht,old)
        assert not np.intersect1d(hs[fit],hs[cal]).size
        disc=KBinsDiscretizer(n_bins=5,encode='ordinal',strategy='quantile',subsample=None,quantile_method='averaged_inverted_cdf').fit(x[fit])
        z=disc.transform(x[fit]).astype(int);zc=disc.transform(x[cal]).astype(int);zt=disc.transform(xt).astype(int)
        yy=y[fit];dd=d[fit]
        rng=np.random.default_rng(20261209);tie=rng.random(len(yt))
        store={'row_id':test.row_id,'label':yt,'novel':novel,'tie':tie}
        def add(model,logit,sc,cc):
            pred=(logit>=0).astype(int);store[model+'_pred']=pred
            for name,ss in sc.items():
                store[model+'_'+name]=ss
                for subset,mask in [('all',np.ones(len(yt),bool)),('novel_vectors',novel)]:
                    for protocol,c,m,a,e in evaluate(yt[mask],pred[mask],ss[mask],tie[mask],cc[name]):
                        rows.append(dict(target=target,model=model,selector=name,subset=subset,protocol=protocol,nominal_coverage=c,aurc=a,error_auroc=e,**m))
        for kind,pa in [('NB',[-1]*len(F)),('Stable',next(a['parents'] for a in json.loads((P/f'{target}_structures.json').read_text()) if a['method']=='Stable' and a['seed']==17))]:
            tabs=fit_evidence(z,yy,dd,pa)
            ev=[np.array([local(table(z[dd==s],yy[dd==s],j,a,5)) for s in np.unique(dd)]) for j,a in enumerate(pa)]
            u=scores(zt,pa,tabs,ev);v=scores(zc,pa,tabs,ev)
            def sel(t,g):
                pool,gate,conf,obs,margin,rel,sd=t
                return dict(confidence=np.abs(gate if g else pool),conflict=-conf,support=obs,domain_disagreement=-sd,domain_margin=margin,conflict_adjusted=rel)
            add(kind+'_pool',u[0],sel(u,False),sel(v,False))
            # Domain margin and adjusted score refer to pooled decision, so only gate confidence / conflict/support.
            names=['confidence','conflict','support','domain_disagreement']
            add(kind+'_gate',u[1],{k:sel(u,True)[k] for k in names},{k:sel(v,True)[k] for k in names})
        lr=make_pipeline(FunctionTransformer(np.log1p),StandardScaler(),LogisticRegression(max_iter=1000))
        w=np.ones(len(yy))
        for s in np.unique(dd):
            for c in (0,1):
                m=(dd==s)&(yy==c);w[m]=len(yy)/(2*len(np.unique(dd))*m.sum())
        lr.fit(x[fit],yy,logisticregression__sample_weight=w)
        a=lr.decision_function(xt);b=lr.decision_function(x[cal])
        add('Balanced_LR',a,{'confidence':np.abs(a),'random':tie},{'confidence':np.abs(b),'random':rng.random(len(b))})
        pd.DataFrame(store).to_csv(R/f'{target}_scores.csv.gz',index=False,float_format='%.17g')
        audits.append(dict(target=target,source_fit=int(fit.sum()),source_cal=int(cal.sum()),source_hash_overlap=0,test=len(yt),novel=int(novel.sum())))
        print(target,len(yt),novel.sum(),flush=True)
    df=pd.DataFrame(rows);df.to_csv(R/'metrics.csv',index=False)
    cols=['coverage','risk','balanced_risk','aurc','error_auroc','fpr','fnr','benign_coverage','attack_coverage','attack_detected','attack_wrongly_cleared','attack_deferred']
    macro=df.groupby(['model','selector','subset','protocol','nominal_coverage'])[cols].mean().reset_index()
    macro.to_csv(R/'macro.csv',index=False);pd.DataFrame(audits).to_csv(R/'split_audit.csv',index=False)
if __name__=='__main__':
    with threadpool_limits(limits=1):main()
