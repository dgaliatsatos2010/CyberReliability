"""Post-hoc descriptive prior-standardization analysis. No external target inspected.
Run: python prior_sensitivity.py --root /mnt/data --output ./results
"""
import argparse, hashlib, importlib.util, itertools, json
from pathlib import Path
import numpy as np
import pandas as pd
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def load(root):
    f=root/"CyberStableBN_frozen_external"; d=root/"CyberStableBN_v05"
    freeze=json.loads((f/"freeze.json").read_text())
    assert sha(f/"evaluate.py")==freeze["code_sha256"]
    assert all(sha(d/k)==v for k,v in freeze["sources"].items())
    spec=importlib.util.spec_from_file_location("frozen",f/"evaluate.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    frames=[];cols=None
    for name,domain in m.FILES.items():
        t=pd.read_csv(d/name)
        if domain is not None:t["domain"]=domain
        if cols is None:cols=[c for c in t.columns if c not in {"domain","Label","row_id"}]
        frames.append(t[cols+["domain","Label"]])
    s=pd.concat(frames,ignore_index=True)
    assert len(s)==690000 and len(cols)==13 and s[cols].notna().all().all()
    src=s.rename(columns={"IN_PKTS":"a","OUT_PKTS":"b","Label":"y"})
    x,h=m.features(src)
    keys={"13_features":s[cols],"packet_pair":pd.DataFrame(np.sort(src[["a","b"]].to_numpy(),axis=1)),"discretized":pd.DataFrame(m.bins(x))}
    grouped={}
    for rep,k in keys.items():
        v=k.groupby(list(k.columns),sort=False,dropna=False).ngroup().to_numpy()
        g=pd.DataFrame({"vector":v,"domain":s.domain,"label":s.Label}).groupby(["vector","domain","label"],sort=False).size().unstack(fill_value=0).reindex(columns=[0,1],fill_value=0).rename(columns={0:"n0",1:"n1"}).reset_index()
        grouped[rep]=g
    return grouped,freeze
def weights(g,prior=None):
    if prior is None:
        return g.n0/g[["n0","n1"]].to_numpy().sum(),g.n1/g[["n0","n1"]].to_numpy().sum()
    n=g.groupby("domain")[["n0","n1"]].sum()
    assert (n>0).all().all()
    D=len(n)
    return (1-prior)*g.n0/g.domain.map(n.n0)/D,prior*g.n1/g.domain.map(n.n1)/D
def calculate(g,prior):
    a,b=weights(g,prior)
    t=pd.DataFrame({"vector":g.vector,"domain":g.domain,"a":a,"b":b,"mass":a+b,"signed":b-a})
    s=t.groupby("vector")[["a","b","mass","signed"]].sum()
    local=t.assign(error=np.minimum(a,b),abs_signed=np.abs(b-a)).groupby("vector")[["error","abs_signed"]].sum()
    delta=np.minimum(s.a,s.b)-local.error
    identity=(local.abs_signed-np.abs(s.signed))/2
    assert np.allclose(delta,identity,atol=1e-14)
    assert delta.min()>-1e-12 and np.isclose(s.mass.sum(),1)
    z=delta.clip(lower=0).sort_values(ascending=False)
    return dict(pooled_floor=float(np.minimum(s.a,s.b).sum()),within_floor=float(local.error.sum()),domain_excess=float(z.sum()),positive_vectors=int((z>1e-12).sum()),top1_share=float(z.iloc[0]/z.sum()) if z.sum()>1e-12 else np.nan,top5_share=float(z.head(5).sum()/z.sum()) if z.sum()>1e-12 else np.nan,top10_share=float(z.head(10).sum()/z.sum()) if z.sum()>1e-12 else np.nan),t
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--root",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);a=parser.parse_args();a.output.mkdir(exist_ok=True,parents=True)
    grouped,freeze=load(a.root); sweep=[]; pairs=[];directions=[]
    for rep,g in grouped.items():
        for prior in [None]+[i/20 for i in range(1,20)]:
            v,_=calculate(g,prior)
            sweep.append(dict(representation=rep,weighting="empirical" if prior is None else "equal_domain_common_prior",prior=prior,**v))
        for d1,d2 in itertools.combinations(sorted(g.domain.unique()),2):
            sub=g[g.domain.isin([d1,d2])].copy()
            for prior in [None,.5]:
                v,t=calculate(sub,prior)
                shared=t.groupby("vector").domain.nunique()==2
                t["shared"]=t.vector.map(shared)
                pairs.append(dict(representation=rep,domain1=d1,domain2=d2,weighting="empirical" if prior is None else "balanced",shared_vectors=int(shared.sum()),shared_mass=float(t.loc[t.shared,"mass"].sum()),**v))
                for source,target in [(d1,d2),(d2,d1)]:
                    tr=t[t.domain==target].join(t[t.domain==source].set_index("vector")[["signed"]],on="vector",rsuffix="_src")
                    decisive=tr.signed_src.notna()&(np.abs(tr.signed_src)>1e-14)
                    w=tr.loc[decisive]; total=w.mass.sum()
                    error=np.where(w.signed_src>0,w.a,w.b).sum()
                    oracle=np.minimum(w.a,w.b).sum()
                    directions.append(dict(representation=rep,source=source,target=target,weighting="empirical" if prior is None else "balanced",decisive_vectors=len(w),target_coverage=float(total/tr.mass.sum()),conditional_transfer_error=float(error/total) if total else np.nan,conditional_target_floor=float(oracle/total) if total else np.nan,conditional_excess=float((error-oracle)/total) if total else np.nan))
    for name,rows in [("prior_sweep.csv",sweep),("pairwise_ambiguity.csv",pairs),("directed_transfer.csv",directions)]:
        pd.DataFrame(rows).to_csv(a.output/name,index=False)
    (a.output/"input_manifest.json").write_text(json.dumps({"frozen_code":freeze["code_sha256"],"inputs":freeze["sources"],"n":690000,"target_evaluated":False,"status":"post-hoc descriptive; not independent validation"},indent=2))
if __name__=="__main__":main()
