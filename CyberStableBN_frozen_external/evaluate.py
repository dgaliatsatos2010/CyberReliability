"""Frozen exploratory-to-external protocol; no target-driven tuning."""
import argparse, hashlib, json, zipfile, pathlib
import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, balanced_accuracy_score
from sklearn.preprocessing import StandardScaler
FILES={'pilot.csv.gz':None,'previous_cse_additional.csv.gz':'CSE','CSE_new.csv.gz':'CSE','ToN_new.csv.gz':'ToN','UNSW_new.csv.gz':'UNSW'}
CAPTURES=['CTU-Honeypot-Capture-4-1','CTU-Honeypot-Capture-5-1','CTU-IoT-Malware-Capture-8-1','CTU-IoT-Malware-Capture-20-1','CTU-IoT-Malware-Capture-34-1','CTU-IoT-Malware-Capture-42-1']
SEED=17
def sha(f): return hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()
def load_source(folder):
    frames=[]
    for f,d in FILES.items():
        cols=['IN_PKTS','OUT_PKTS','Label']+(['domain'] if d is None else [])
        t=pd.read_csv(folder/f,usecols=cols)
        if d is not None:t['domain']=d
        frames.append(t.rename(columns={'IN_PKTS':'a','OUT_PKTS':'b','Label':'y'}))
    return pd.concat(frames,ignore_index=True)
def features(t):
    a=t[['a','b']].to_numpy(dtype=float)
    if not np.isfinite(a).all() or (a<0).any() or (a!=np.floor(a)).any():raise ValueError('invalid packet count')
    a=np.sort(a.astype(np.int64),axis=1)
    x=np.c_[np.log1p(a.sum(axis=1)),a[:,0]/np.maximum(a[:,1],1)]
    h=pd.util.hash_pandas_object(pd.DataFrame(a),index=False).to_numpy(dtype=np.uint64)
    return x,h
def bins(x):
    return np.c_[np.searchsorted(np.log1p([1,2,4,8,16,32,64,256]),x[:,0],side='right'),
                 np.searchsorted([.000000001,.1,.25,.5,.75,1.],x[:,1],side='right')]
KS=[9,7]
def fit(t):
    x,h=features(t); y=t.y.to_numpy(int); d=t.domain.to_numpy()
    train=h%100<70
    if not set(np.unique(y))=={0,1}:raise ValueError('binary labels required')
    tables=[]; local=[]; counts=[]
    z=bins(x)
    for j,k in enumerate(KS):
        tab=np.array([np.bincount(z[train&(y==c),j],minlength=k) for c in (0,1)])
        sm=tab+1; tables.append(np.log(sm[1]/sm[1].sum())-np.log(sm[0]/sm[0].sum()))
        dd=np.array([[np.bincount(z[train&(d==v)&(y==c),j],minlength=k) for c in (0,1)] for v in sorted(set(d))])
        if (dd.sum(2)==0).any():raise ValueError('source domain lacks a class')
        ds=dd+1; prob=ds/ds.sum(2,keepdims=True)
        local.append(np.log(prob[:,1,:]/prob[:,0,:])); counts.append(dd.min(axis=(0,1)))
    scaler=StandardScaler().fit(x[train])
    dc=pd.DataFrame({'d':d[train],'y':y[train]})
    w=1/dc.groupby(['d','y'])['y'].transform('size').to_numpy()
    lr=LogisticRegression(C=1,max_iter=1000,random_state=SEED).fit(scaler.transform(x[train]),y[train],sample_weight=w/w.mean())
    model=(tables,local,counts,scaler,lr)
    sc=score(model,x[~train],h[~train])
    thresholds={k:float(np.quantile(v[1],.2,method='lower')) for k,v in sc.items()}
    audit={'train':int(train.sum()),'calibration':int((~train).sum()),'group_overlap':int(len(np.intersect1d(h[train],h[~train]))),'thresholds':thresholds}
    return model,thresholds,audit
def score(model,x,h):
    tables,local,counts,scaler,lr=model
    z=bins(x); ell=np.array([tables[j][z[:,j]] for j in range(2)]).T
    l=ell.sum(1); pred=expit(l); conf=np.abs(2*pred-1)
    supported=np.array([counts[j][z[:,j]]>=5 for j in range(2)]).T
    agreement=np.array([((local[j][:,z[:,j]]>0).all(0)|(local[j][:,z[:,j]]<0).all(0)) for j in range(2)]).T
    support=supported.mean(1); agree=(supported&agreement).mean(1)
    # deterministic group-random rank (SplitMix64)
    with np.errstate(over='ignore'):
        v=h+np.uint64(SEED)+np.uint64(0x9E3779B97F4A7C15)
        v=(v^(v>>np.uint64(30)))*np.uint64(0xBF58476D1CE4E5B9)
        v=(v^(v>>np.uint64(27)))*np.uint64(0x94D049BB133111EB)
        random=(v^(v>>np.uint64(31))).astype(float)/2**64
    q=lr.predict_proba(scaler.transform(x))[:,1]
    return {'NB_confidence':(pred,conf),'NB_support':(pred,support),'NB_conflict_adjusted':(pred,conf*agree),'NB_random':(pred,random),'balanced_logistic':(q,np.abs(2*q-1))}
def measure(y,p,s,w,threshold):
    pred=p>=.5; err=(pred!=y).astype(float); order=np.argsort(-s,kind='stable')
    sw=w[order]; cs=np.cumsum(sw); ce=np.cumsum(sw*err[order]); end=np.r_[np.flatnonzero(s[order][1:]!=s[order][:-1]),len(s)-1]
    cov=cs[end]/cs[-1]; risk=ce[end]/cs[end]; aurc=np.sum(np.diff(np.r_[0,cov])*risk)
    idx=min(np.searchsorted(cov,.8),len(cov)-1); accept=s>=s[order][end[idx]]
    fixed=s>=threshold
    def rate(mask,den):return float(w[mask].sum()/w[den].sum()) if w[den].sum()>0 else np.nan
    return dict(n=len(y),prevalence=np.average(y,weights=w),aurc=aurc,full_error=np.average(err,weights=w),
        coverage80=cov[idx],risk80=risk[idx],false_clear80=rate(accept&(~pred)&(y==1),y==1),
        false_alert80=rate(accept&pred&(y==0),y==0),fixed_coverage=np.average(fixed,weights=w),
        fixed_risk=np.average(err[fixed],weights=w[fixed]) if fixed.any() else np.nan,
        fixed_false_clear=rate(fixed&(~pred)&(y==1),y==1),
        auroc=roc_auc_score(y,p,sample_weight=w) if len(np.unique(y))==2 else np.nan)
def evaluate(model,thresholds,t,group):
    x,h=features(t); y=t.y.to_numpy(int); result=[]
    _,inv,counts=np.unique(h,return_inverse=True,return_counts=True)
    for k,(q,s) in score(model,x,h).items():
        for weighting,w in [('row',np.ones(len(t))),('vector',1/counts[inv])]:
            result.append(dict(group=group,method=k,weighting=weighting,unique_vectors=len(counts),**measure(y,q,s,w,thresholds[k])))
    return result
def load_target(zpath):
    with zipfile.ZipFile(zpath) as z:
        manifest=json.loads(z.read('manifest.json'))
        if sorted(m['capture'] for m in manifest)!=sorted(CAPTURES):raise ValueError('capture manifest mismatch')
        for m in manifest:
            raw=z.read(m['file'])
            if hashlib.sha256(raw).hexdigest()!=m['sha256']:raise ValueError('target hash mismatch')
            rows=[]; fields=None; excluded=0
            for line in raw.decode('utf-8').splitlines():
                if line.startswith('#fields'):fields=line.split()[1:]
                elif line.startswith('#') or not line.strip():continue
                else:
                    if fields is None:raise ValueError('no fields')
                    vals=line.split()
                    if len(vals)!=len(fields):raise ValueError(f'field count mismatch: {m["capture"]}')
                    rec=dict(zip(fields,vals)); label=rec['label'].lower()
                    if label not in ('benign','malicious'):raise ValueError('unexpected binary label')
                    if rec['orig_pkts']=='-' or rec['resp_pkts']=='-':
                        excluded+=1; continue
                    rows.append((int(rec['orig_pkts']),int(rec['resp_pkts']),int(label=='malicious')))
            t=pd.DataFrame(rows,columns=['a','b','y'])
            if t.empty:raise ValueError('empty capture')
            yield m['capture'],t,excluded,m['sha256']
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=pathlib.Path,required=True);parser.add_argument('--output',type=pathlib.Path,required=True)
    parser.add_argument('--target',type=pathlib.Path);args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    frozen=json.loads(pathlib.Path(__file__).with_name('freeze.json').read_text())
    for f,digest in frozen['sources'].items():
        if sha(args.source/f)!=digest:raise ValueError('source hash mismatch '+f)
    if sha(__file__)!=frozen['code_sha256']:raise ValueError('code hash mismatch')
    t=load_source(args.source); result=[]; audits={}
    if args.target:
        model,thr,aud=fit(t);audits['all_sources']=aud
        for g,tt,excluded,digest in load_target(args.target):
            result+=evaluate(model,thr,tt,g);audits[g]={'n':len(tt),'excluded_missing_counts':excluded,'sha256':digest}
    else:
        for g in sorted(t.domain.unique()):
            model,thr,aud=fit(t[t.domain!=g]);audits[g]=aud
            result+=evaluate(model,thr,t[t.domain==g],g)
    r=pd.DataFrame(result);r.to_csv(args.output/'metrics.csv',index=False)
    r.groupby(['method','weighting']).mean(numeric_only=True).reset_index().to_csv(args.output/'macro.csv',index=False)
    (args.output/'audit.json').write_text(json.dumps(audits,indent=2))
if __name__=='__main__':main()
