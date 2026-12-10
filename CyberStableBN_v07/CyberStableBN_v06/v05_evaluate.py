from pathlib import Path
import numpy as np,pandas as pd,zipfile,hashlib,json,warnings,time
from scipy.special import gammaln,softmax,expit,logit
from sklearn.preprocessing import KBinsDiscretizer,StandardScaler,FunctionTransformer
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from threadpoolctl import threadpool_limits
from cyberstable import BN,metrics
warnings.filterwarnings("ignore",category=UserWarning)
R=Path(__file__).parent
F=['IN_BYTES','IN_PKTS','OUT_BYTES','OUT_PKTS','FLOW_DURATION_MILLISECONDS','MIN_IP_PKT_LEN','MAX_IP_PKT_LEN','SRC_TO_DST_AVG_THROUGHPUT','DST_TO_SRC_AVG_THROUGHPUT','RETRANSMITTED_IN_BYTES','RETRANSMITTED_OUT_BYTES','RETRANSMITTED_IN_PKTS','RETRANSMITTED_OUT_PKTS']
SEEDS=[17,43,91]
def hx(x): return pd.util.hash_pandas_object(pd.DataFrame(np.asarray(x,dtype=float)),index=False).to_numpy()
class K2:
    """Fixed feature order, class always a parent, up to 2 additional feature parents."""
    def fit(self,X,y):
        self.k=5; k=self.k
        self.disc=KBinsDiscretizer(n_bins=k,encode='ordinal',strategy='quantile',subsample=None,quantile_method='averaged_inverted_cdf').fit(X)
        x=self.disc.transform(X).astype(int); y=np.asarray(y,dtype=int)
        self.parents=[];self.tables=[]
        self.prior=(np.bincount(y,minlength=2)+1)/(len(y)+2)
        def counts(j,pa):
            code=y.copy()
            for a in pa: code=code*k+x[:,a]
            return np.bincount(code*k+x[:,j],minlength=2*k**(len(pa)+1)).reshape(-1,k)
        def score(t): return (gammaln(k)-gammaln(t.sum(axis=1)+k)+gammaln(t+1).sum(axis=1)).sum()
        for j in range(x.shape[1]):
            pa=[]; s=score(counts(j,pa))
            for _ in range(2):
                cand=[(score(counts(j,pa+[a])),a) for a in range(j) if a not in pa]
                if not cand:break
                best,a=max(cand)
                if best<=s:break
                pa.append(a);s=best
            t=counts(j,pa)+1;self.parents.append(pa);self.tables.append(np.log(t/t.sum(axis=1,keepdims=True)))
        return self
    def predict_proba(self,X):
        x=self.disc.transform(X).astype(int); z=np.tile(np.log(self.prior),(len(x),1))
        for j,pa in enumerate(self.parents):
            for c in (0,1):
                code=np.full(len(x),c,dtype=int)
                for a in pa:code=code*self.k+x[:,a]
                z[:,c]+=self.tables[j][code,x[:,j]]
        return softmax(z,axis=1)
def evaluate(train,test,target,seeds=SEEDS):
    x=train[F].to_numpy(float);y=train.Label.to_numpy(int);d=train.domain.to_numpy()
    xt=test[F].to_numpy(float);yt=test.Label.to_numpy(int)
    ht=hx(xt); hs=hx(x); old=hx(pd.read_csv(R/'pilot.csv.gz')[F])
    novel=~np.isin(ht,np.unique(np.r_[hs,old]))
    extra_path=R/'previous_cse_additional.csv.gz'
    if extra_path.exists(): novel&=~np.isin(ht,hx(pd.read_csv(extra_path)[F]))
    rows=[]; predictions=[]; structure=[]
    # Shared source-only hash split, as in v0.1. No target fitting/calibration.
    tr=hs%10<7
    for seed in seeds:
        for name,model in [('NB',BN(mode='nb',seed=seed)),('TAN',BN(mode='tan',seed=seed)),
          ('Support',BN(mode='support',B=20,seed=seed)),('Stable',BN(mode='stable',B=20,seed=seed)),
          ('K2',K2()),('Logistic',make_pipeline(FunctionTransformer(np.log1p),StandardScaler(),LogisticRegression(max_iter=1000))),
          ('HGB',HistGradientBoostingClassifier(max_iter=100,random_state=seed))]:
            if seed!=seeds[0] and name in ('NB','TAN','K2','Logistic','HGB'): continue
            t=time.perf_counter()
            if isinstance(model,BN):model.fit(x[tr],y[tr],d[tr])
            else:model.fit(x[tr],y[tr])
            prob=model.predict_proba(xt)[:,1]
            variants={name:prob}
            if name in ('Stable','Support'):
                variants[name+'_uniform']=expit(logit(np.clip(prob,1e-12,1-1e-12))-logit(model.prior[1]))
                structure.append(dict(target=target,seed=seed,method=name,parents=model.parents.tolist()))
            if name=='K2':structure.append(dict(target=target,seed=seed,method=name,parents=model.parents))
            for method,p in variants.items():
                for sub,mask in [('all',np.ones(len(yt),bool)),('novel_vectors',novel)]:
                    if len(np.unique(yt[mask]))==2:
                        rows.append(dict(target=target,seed=seed,method=method,subset=sub,seconds=time.perf_counter()-t,**metrics(yt[mask],p[mask])))
                predictions.append(pd.DataFrame(dict(row=test.row_id.to_numpy(),label=yt,novel=novel,seed=seed,method=method,prob=p)))
            print(target,seed,name,'done',flush=True)
    pd.DataFrame(rows).to_csv(R/f'{target}_metrics.csv',index=False)
    pd.concat(predictions).to_csv(R/f'{target}_predictions.csv.gz',index=False,compression='gzip')
    (R/f'{target}_structures.json').write_text(json.dumps(structure,indent=2))
    print(target,'eval',len(test),novel.sum(),flush=True)
if __name__=='__main__':
    import sys
    pilot=pd.read_csv(R/'pilot.csv.gz')
    target=sys.argv[1]
    test=pd.read_csv(R/f'{target}_new.csv.gz')
    with threadpool_limits(limits=1):
        evaluate(pilot[pilot.domain!=target],test,target)
