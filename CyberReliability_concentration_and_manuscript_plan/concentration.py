"""Post-hoc sensitivity analysis, not a feature-removal rule or external validation.
Dependencies: earlier CyberStableBN_prior_sensitivity, frozen_external and v05 directories.
Run: python concentration.py --root /mnt/data --output ./results
"""
from pathlib import Path
import argparse, importlib.util
import pandas as pd
import numpy as np
def load_module(root):
    spec=importlib.util.spec_from_file_location("ps",root/"CyberStableBN_prior_sensitivity/prior_sensitivity.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def concentration(grouped):
    rows=[]
    for rep,g in grouped.items():
        for prior in [None,.5]:
            _,t=ps.calculate(g,prior)
            t=t.assign(local=np.minimum(t.a,t.b))
            s=t.groupby('vector')[['a','b','mass','local']].sum()
            s['delta']=(np.minimum(s.a,s.b)-s.local).clip(lower=0)
            s['row_count']=g.assign(n=g.n0+g.n1).groupby('vector').n.sum()
            s=s.sort_values(['delta','row_count'],ascending=False,kind='stable')
            total=s.delta.sum()
            for k in [0,1,5,10,25,100]:
                r=s.iloc[k:]
                removed=s.iloc[:k]
                mass=r.mass.sum()
                rows.append(dict(representation=rep,weighting='empirical' if prior is None else 'equal_domain_class',k=min(k,len(s)),remaining_vectors=len(r),removed_rows=int(removed.row_count.sum()),removed_mass=float(removed.mass.sum()),removed_conflict_share=float(removed.delta.sum()/total),remaining_pooled_floor=float(np.minimum(r.a,r.b).sum()/mass) if mass else np.nan,remaining_within_floor=float(r.local.sum()/mass) if mass else np.nan,remaining_domain_excess=float(r.delta.sum()/mass) if mass else np.nan))
    return pd.DataFrame(rows).drop_duplicates(['representation','weighting','k'])

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    ps=load_module(args.root)
    groups,freeze=ps.load(args.root)
    concentration(groups).to_csv(args.output/"concentration.csv",index=False)
