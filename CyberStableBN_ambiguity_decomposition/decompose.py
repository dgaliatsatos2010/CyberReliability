"""Post-freeze descriptive audit, not a model or independent validation.
Run: python decompose.py --root /mnt/data --output ./results
"""
import argparse, hashlib, importlib.util, json
from pathlib import Path
import numpy as np
import pandas as pd

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def analyze(g, rep):
    # g has vector ID, domain, n0, n1.
    g=g.copy()
    g["n"]=g.n0+g.n1
    N=int(g.n.sum())
    counts=g.groupby("domain")[["n0","n1"]].sum()
    assert (counts>0).all().all()
    base=g.groupby("vector")[["n0","n1"]].sum()
    assert base.to_numpy().sum()==N
    g["m"]=g.vector.map(base.sum(axis=1))
    result=[]
    detail=[]
    for mode in ["row","equal_vector","equal_domain_class"]:
        if mode=="row":
            a=g.n0.astype(float); b=g.n1.astype(float)
        elif mode=="equal_vector":
            a=g.n0/g.m; b=g.n1/g.m
        else:
            a=g.n0/g.domain.map(counts.n0)
            b=g.n1/g.domain.map(counts.n1)
        w=pd.DataFrame({"vector":g.vector,"domain":g.domain,"a":a,"b":b})
        pooled=w.groupby("vector")[["a","b"]].sum()
        aware=np.minimum(a,b)
        unaware=np.minimum(pooled.a,pooled.b)
        total=float((a+b).sum())
        byvector=pd.DataFrame({"vector":g.vector,"aware":aware}).groupby("vector").aware.sum()
        delta=unaware-byvector
        assert (delta>=-1e-10).all()
        assert np.isclose(delta.sum(),unaware.sum()-aware.sum())
        result.append(dict(representation=rep,weighting=mode,n=N,unique_vectors=len(base),
            pooled_floor=unaware.sum()/total,domain_aware_floor=aware.sum()/total,
            cross_domain_excess=delta.sum()/total,positive_excess_vectors=int((delta>1e-10).sum()),
            total_weight=total,pooled_error_mass=unaware.sum(),domain_aware_error_mass=aware.sum()))
    # Exact-match source majority lookup; ties excluded, no fitting on target.
    for domain,t in g.groupby("domain"):
        src=g[g.domain!=domain].groupby("vector")[["n0","n1"]].sum()
        x=t.join(src,on="vector",rsuffix="_src")
        seen=x.n0_src.notna()
        decisive=seen & (x.n0_src!=x.n1_src)
        pred=(x.n1_src>x.n0_src)
        errors=np.where(pred,x.n0,x.n1)
        target_majority=(x.n1>x.n0)
        strict=decisive & (x.n0!=x.n1)
        rev=strict & (pred!=target_majority)
        dn=int(x.n.sum()); dec=int(x.loc[decisive,"n"].sum())
        detail.append(dict(representation=rep,domain=domain,n=dn,
            overlap_rows=int(x.loc[seen,"n"].sum()),decisive_rows=dec,
            strict_target_majority_vectors=int(strict.sum()),reversal_vectors=int(rev.sum()),
            reversal_rows=int(x.loc[rev,"n"].sum()),
            conditional_error=float(errors[decisive].sum()/dec) if dec else np.nan,
            target_oracle_error_same_rows=float(np.minimum(x.n0,x.n1)[decisive].sum()/dec) if dec else np.nan))
    return result,detail

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",type=Path,required=True);parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args(); root=args.root; out=args.output;out.mkdir(parents=True,exist_ok=True)
    f=root/"CyberStableBN_frozen_external"; d=root/"CyberStableBN_v05"
    freeze=json.loads((f/"freeze.json").read_text())
    assert sha(f/"evaluate.py")==freeze["code_sha256"]
    assert all(sha(d/k)==v for k,v in freeze["sources"].items())
    spec=importlib.util.spec_from_file_location("frozen",f/"evaluate.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    frames=[]; cols=None
    for name,domain in m.FILES.items():
        t=pd.read_csv(d/name)
        if domain is not None:t["domain"]=domain
        if cols is None:cols=[c for c in t.columns if c not in {"domain","Label","row_id"}]
        frames.append(t[cols+["domain","Label"]])
    s=pd.concat(frames,ignore_index=True);assert len(s)==690000 and len(cols)==13
    assert s[cols].notna().all().all() and set(s.Label.unique())=={0,1}
    src=s.rename(columns={"IN_PKTS":"a","OUT_PKTS":"b","Label":"y"})
    x,h=m.features(src); z=m.bins(x)
    keys={"13_features":s[cols],"packet_pair":pd.DataFrame(np.sort(src[["a","b"]].to_numpy(),axis=1)),"discretized":pd.DataFrame(z)}
    result=[];detail=[]
    for rep,k in keys.items():
        # Exact group IDs, not lossy hash keys.
        v=k.groupby(list(k.columns),sort=False,dropna=False).ngroup().to_numpy()
        g=pd.DataFrame({"vector":v,"domain":s.domain,"label":s.Label}).groupby(["vector","domain","label"],sort=False).size().unstack(fill_value=0).reindex(columns=[0,1],fill_value=0).rename(columns={0:"n0",1:"n1"}).reset_index()
        a,b=analyze(g,rep); result.extend(a);detail.extend(b)
    pd.DataFrame(result).to_csv(out/"decomposition.csv",index=False)
    pd.DataFrame(detail).to_csv(out/"source_majority_transfer.csv",index=False)
    (out/"input_manifest.json").write_text(json.dumps({"frozen_code":freeze["code_sha256"],"inputs":freeze["sources"],"n":len(s),"features":cols,"target_evaluated":False},indent=2))
if __name__=="__main__":main()
