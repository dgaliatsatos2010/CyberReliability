"""Exploratory cost-sensitive decision audit. Target labels used only in evaluation.
Run from any directory: python cost_audit.py /mnt/data
"""
import sys,json,hashlib
from pathlib import Path
import numpy as np,pandas as pd
from scipy.special import expit
from sklearn.preprocessing import KBinsDiscretizer,StandardScaler,FunctionTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from threadpoolctl import threadpool_limits
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
B=Path(sys.argv[1]); R=Path(__file__).parent
P=B/'CyberStableBN_v05'; V=B/'CyberStableBN_v06'
sys.path.insert(0,str(V))
from v05_evaluate import F,hx
from run import fit_evidence,table,local
def logit_evidence(z,parents,tables):
    out=np.zeros(len(z))
    for j,a in enumerate(parents):
        idx=(z[:,a] if a>=0 else np.zeros(len(z),int),z[:,j])
        out+=tables[j]['pool'][idx]
    return out
def weights(y,d):
    w=np.zeros(len(y))
    for s in np.unique(d):
        for c in [0,1]:
            m=(d==s)&(y==c)
            if not m.any(): raise ValueError('missing source class')
            w[m]=len(y)/(2*len(np.unique(d))*m.sum())
    return w
def calfit(x,y,d):
    model=LogisticRegression(C=1,max_iter=1000).fit(x[:,None],y,sample_weight=weights(y,d))
    return float(model.coef_[0,0]),float(model.intercept_[0])
def predcal(x,ab):
    return expit(x*ab[0]+ab[1])
def metric(y,a,k):
    n0=(y==0).sum(); n1=(y==1).sum()
    fp=((y==0)&(a==1)).sum()/n0; fn=((y==1)&(a==0)).sum()/n1
    d0=((y==0)&(a==2)).sum()/n0;d1=((y==1)&(a==2)).sum()/n1
    return dict(n=len(y),coverage=(a!=2).mean(),alert=(a==1).mean(),miss=fn,false_alert=fp,
        attack_defer=d1,benign_defer=d0,balanced_cost=(k*fn+fp)/2, balanced_defer=(d0+d1)/2,
        attack_detect=1-fn-d1,balanced_total_cost=(k*fn+fp+.25*(d0+d1))/2)
def run():
    pilot=pd.read_csv(P/'pilot.csv.gz');rows=[]; calib=[]; checks=[]
    for t in ['CSE','UNSW','ToN']:
        src=pilot[pilot.domain!=t];te=pd.read_csv(P/f'{t}_new.csv.gz')
        saved=pd.read_csv(B/'CyberStableBN_v07'/f'{t}_scores.csv.gz')
        assert np.array_equal(te.row_id,saved.row_id) and np.array_equal(te.Label,saved.label)
        y=src.Label.to_numpy(int); d=src.domain.to_numpy();x=src[F].to_numpy(float)
        xt=te[F].to_numpy(float); yt=te.Label.to_numpy(int); nov=saved.novel.to_numpy(bool)
        h=hx(x);fit=h%10<7; cal=~fit
        assert np.intersect1d(h[fit],h[cal]).size==0
        yy=y[fit]; dd=d[fit]; yc=y[cal];dc=d[cal]
        disc=KBinsDiscretizer(n_bins=5,encode='ordinal',strategy='quantile',subsample=None,quantile_method='averaged_inverted_cdf').fit(x[fit])
        z=disc.transform(x[fit]).astype(int);zc=disc.transform(x[cal]).astype(int);zt=disc.transform(xt).astype(int)
        logits={}
        for name,pa in [('NB',[-1]*len(F)),('Stable',next(a['parents'] for a in json.loads((P/f'{t}_structures.json').read_text()) if a['method']=='Stable' and a['seed']==17))]:
            tabs=fit_evidence(z,yy,dd,pa)
            logits[name]=(logit_evidence(zc,pa,tabs),logit_evidence(zt,pa,tabs))
        lr=make_pipeline(FunctionTransformer(np.log1p),StandardScaler(),LogisticRegression(max_iter=1000))
        lr.fit(x[fit],yy,logisticregression__sample_weight=weights(yy,dd))
        logits['BalancedLR']=(lr.decision_function(x[cal]),lr.decision_function(xt))
        hgb=HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,random_state=17)
        hgb.fit(x[fit],yy,sample_weight=weights(yy,dd))
        logits['BalancedHGB']=(hgb.decision_function(x[cal]),hgb.decision_function(xt))
        for name,(sc,st) in logits.items():
            if name in ['NB','Stable','BalancedLR']:
                key={'NB':'NB_pool','Stable':'Stable_pool','BalancedLR':'Balanced_LR'}[name]
                old=(2*saved[key+'_pred'].to_numpy()-1)*saved[key+'_confidence'].to_numpy()
                checks.append(dict(target=t,model=name,max_score_delta=float(np.max(np.abs(st-old)))))
            ab=calfit(sc,yc,dc)
            q=predcal(st,ab); qc=predcal(sc,ab)
            abds=[calfit(sc[dc==s],yc[dc==s],dc[dc==s]) for s in np.unique(dc)]
            u=np.array([predcal(st,a) for a in abds]+[q]);uc=np.array([predcal(sc,a) for a in abds]+[qc])
            lo,hi=u.min(0),u.max(0);loc,hic=uc.min(0),uc.max(0)
            calib.append(dict(target=t,model=name,slope=ab[0],intercept=ab[1],domain_parameters=json.dumps(abds),mean_envelope_width=float((hi-lo).mean()),source_cal_n=len(yc),target_auroc=roc_auc_score(yt,q)))
            # The envelope is a range of source calibration mappings, not a confidence interval.
            for k in [1,5,10,20]:
                for policy in ['point','envelope','symmetric','conflict_penalty']:
                    if policy=='symmetric':
                        a=(q>=.5).astype(int); risk=np.minimum(q,1-q);rc=np.minimum(qc,1-qc)
                    elif policy=='envelope':
                        a=(1-lo<=k*hi).astype(int);risk=np.minimum(1-lo,k*hi);rc=np.minimum(1-loc,k*hic)
                    elif policy=='point':
                        a=(1-q<=k*q).astype(int);risk=np.minimum(1-q,k*q);rc=np.minimum(1-qc,k*qc)
                    else:
                        # Conservative upper-risk blend with fixed equal weights; not a new guarantee.
                        a=(1-lo<=k*hi).astype(int)
                        risk=np.minimum(1-lo,k*hi)+.5*(hi-lo)
                        rc=np.minimum(1-loc,k*hic)+.5*(hic-loc)
                    for sub,mask in [('all',np.ones(len(yt),bool)),('novel_vectors',nov)]:
                        yy2=yt[mask];aa=a[mask];rr=risk[mask];tie=saved.tie.to_numpy()[mask]
                        order=np.lexsort((tie,rr))
                        for cov in [.6,.8,.9,1.]:
                            act=np.full(len(aa),2); ix=order[:int(len(aa)*cov)];act[ix]=aa[ix]
                            rows.append(dict(target=t,model=name,policy=policy,k=k,subset=sub,protocol='batch',nominal_coverage=cov,**metric(yy2,act,k)))
                        # Threshold fixed from source; real coverage can vary.
                        threshold=np.quantile(rc,.8)
                        act=np.where(rr<=threshold,aa,2)
                        rows.append(dict(target=t,model=name,policy=policy,k=k,subset=sub,protocol='source_threshold',nominal_coverage=.8,**metric(yy2,act,k)))
                for sub,mask in [('all',np.ones(len(yt),bool)),('novel_vectors',nov)]:
                    for cov in [.6,.8,.9,1.]:
                        yy2=yt[mask];tie=saved.tie.to_numpy()[mask]
                        a=np.full(len(yy2),2);a[np.argsort(tie)[:int(cov*len(a))]]=1
                        if name=='NB':rows.append(dict(target=t,model='AllAlert',policy='random_defer',k=k,subset=sub,protocol='batch',nominal_coverage=cov,**metric(yy2,a,k)))
        print(t,'done',flush=True)
    df=pd.DataFrame(rows);df.to_csv(R/'metrics.csv',index=False)
    m=df.groupby(['model','policy','k','subset','protocol','nominal_coverage'])[list(metric(np.array([0,1]),np.array([0,1]),1))[1:]].mean().reset_index()
    m.to_csv(R/'macro.csv',index=False)
    pd.DataFrame(calib).to_csv(R/'calibration.csv',index=False);pd.DataFrame(checks).to_csv(R/'score_replay.csv',index=False)
if __name__=='__main__':
    with threadpool_limits(limits=1):run()
