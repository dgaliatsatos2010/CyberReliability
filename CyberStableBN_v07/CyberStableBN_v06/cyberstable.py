"""Exploratory defensive intrusion-detection research; v0.1."""
import numpy as np
from scipy.special import softmax, logit
from sklearn.preprocessing import KBinsDiscretizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (roc_auc_score, average_precision_score, brier_score_loss,
    log_loss, balanced_accuracy_score, f1_score, confusion_matrix)


def cmi_matrix(x,y,k):
    p=x.shape[1]; out=np.zeros((p,p))
    for i in range(p):
        for j in range(i):
            v=0.
            for c in (0,1):
                a=x[y==c]; n=len(a)
                if not n: raise ValueError('Both classes required per source')
                t=np.bincount(a[:,i]*k+a[:,j],minlength=k*k).reshape(k,k)/n
                e=t.sum(0)[None,:]*t.sum(1)[:,None]; mask=t>0
                v+=.5*np.sum(t[mask]*np.log(t[mask]/e[mask]))
            out[i,j]=out[j,i]=v
    return out


def forest(w, cutoff=-np.inf):
    p=len(w); roots=list(range(p)); adj=[[] for _ in range(p)]
    def root(i):
        while roots[i]!=i: i=roots[i]
        return i
    for score,i,j in sorted([(-w[i,j],i,j) for i in range(p) for j in range(i)]):
        if -score<=cutoff: continue
        a,b=root(i),root(j)
        if a!=b: roots[a]=b; adj[i].append(j); adj[j].append(i)
    parents=np.full(p,-1); seen=set()
    for r in range(p):
        if r in seen: continue
        seen.add(r); stack=[r]
        while stack:
            i=stack.pop()
            for j in adj[i]:
                if j not in seen: seen.add(j); parents[j]=i; stack.append(j)
    return parents


def edges(par): return {tuple(sorted((i,int(j)))) for i,j in enumerate(par) if j>=0}

class BN:
    def __init__(self,k=5,mode='stable',B=20,seed=17,alpha=1.,support=.5):
        self.k,self.mode,self.B,self.seed,self.alpha,self.support=k,mode,B,seed,alpha,support
    def fit(self,X,y,domain):
        X=np.asarray(X); y=np.asarray(y,dtype=int); domain=np.asarray(domain)
        self.disc=KBinsDiscretizer(n_bins=self.k,encode='ordinal',strategy='quantile',subsample=None,quantile_method='averaged_inverted_cdf').fit(X)
        x=self.disc.transform(X).astype(int); p=x.shape[1]; k=self.k
        if self.mode=='nb': self.parents=np.full(p,-1)
        elif self.mode=='tan': self.parents=forest(cmi_matrix(x,y,k))
        else:
            rng=np.random.default_rng(self.seed); mats=[]; supports=[]
            for d in np.unique(domain):
                ix=[np.flatnonzero((domain==d)&(y==c)) for c in (0,1)]
                if min(map(len,ix))<2: raise ValueError('Need both classes per domain')
                ds=[]; freq=np.zeros((p,p))
                for b in range(self.B):
                    take=np.concatenate([rng.choice(i,len(i),replace=True) for i in ix]); m=cmi_matrix(x[take],y[take],k); ds.append(m)
                    for i,j in edges(forest(m)): freq[i,j]+=1; freq[j,i]+=1
                mats.append(np.mean(ds,axis=0)); supports.append(freq/self.B)
            self.domain_cmi=np.array(mats); self.domain_support=np.array(supports)
            avg=self.domain_cmi.mean(0); minimum=self.domain_support.min(0)
            if self.mode=='mean': self.parents=forest(avg)
            elif self.mode=='support': self.parents=forest(np.where(minimum>=self.support,avg*minimum,-np.inf),0.)
            elif self.mode=='stable':
                score=(avg-self.domain_cmi.std(0))*minimum
                self.parents=forest(np.where(minimum>=self.support,score,-np.inf),0.)
            else: raise ValueError(self.mode)
        self.prior=(np.bincount(y,minlength=2)+self.alpha)/(len(y)+2*self.alpha)
        self.tables=[]
        for i,j in enumerate(self.parents):
            if j<0:
                t=np.bincount(y*k+x[:,i],minlength=2*k).reshape(2,1,k)
            else:
                t=np.bincount((y*k+x[:,j])*k+x[:,i],minlength=2*k*k).reshape(2,k,k)
            t=t+self.alpha; self.tables.append(np.log(t/t.sum(-1,keepdims=True)))
        return self
    def predict_proba(self,X):
        x=self.disc.transform(X).astype(int); z=np.tile(np.log(self.prior),(len(x),1))
        for i,j in enumerate(self.parents):
            par=x[:,j] if j>=0 else np.zeros(len(x),dtype=int)
            z+=self.tables[i][:,par,x[:,i]].T
        return softmax(z,axis=1)

def platt(p,y):
    return LogisticRegression(C=1.,max_iter=1000).fit(logit(np.clip(p,1e-8,1-1e-8)).reshape(-1,1),y)
def calibrate(m,p): return m.predict_proba(logit(np.clip(p,1e-8,1-1e-8)).reshape(-1,1))[:,1]
def metrics(y,p,threshold=.5):
    pred=p>=threshold; tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
    confidence=np.maximum(p,1-p); order=np.argsort(-confidence,kind='stable'); errors=(pred!=y)[order]
    return dict(n=len(y),prevalence=float(np.mean(y)),auroc=roc_auc_score(y,p),auprc=average_precision_score(y,p),brier=brier_score_loss(y,p),logloss=log_loss(y,p,labels=[0,1]),balanced_accuracy=balanced_accuracy_score(y,pred),f1=f1_score(y,pred,zero_division=0),fpr=fp/(fp+tn),recall=tp/(tp+fn),alerts_per_1000=1000*pred.mean(),aurc=float(np.mean(np.cumsum(errors)/np.arange(1,len(y)+1))))
