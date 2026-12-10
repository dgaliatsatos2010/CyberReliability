from pathlib import Path
import numpy as np,pandas as pd,zipfile,glob,sys,json,hashlib
from evaluate import F
R=Path(__file__).parent
dom=sys.argv[1]
suffix,total,seed={'UNSW':('fe6cb615d161452c',2390275,17),'ToN':('9bafce9d380588c2',16940496,18)}[dom]
p=next(Path('/mnt/data').glob(suffix+'*.zip')) if len(sys.argv)<3 else Path(sys.argv[2])
rng=np.random.default_rng(seed)
keys=rng.random(total)
old=np.argpartition(keys,30000-1)[:30000]
old=old[np.argsort(keys[old])]
del keys
eligible=np.ones(total,bool);eligible[old]=False
new=np.random.default_rng(20261209).choice(np.flatnonzero(eligible),150000,replace=False)
wanted=np.zeros(total,bool);wanted[np.r_[old,new]]=True
parts=[]; offset=0
with zipfile.ZipFile(p) as z:
    name=next(n for n in z.namelist() if n.endswith('.csv') and 'Features' not in n)
    with z.open(name) as f:
        for c in pd.read_csv(f,usecols=F+['Label'],chunksize=250000):
            ix=np.flatnonzero(wanted[offset:offset+len(c)])
            sub=c.iloc[ix].copy();sub.insert(0,'row_id',offset+ix);parts.append(sub)
            offset+=len(c)
assert offset==total
result=pd.concat(parts).set_index('row_id')
prior=pd.read_csv(R/'pilot.csv.gz').query('domain==@dom').reset_index(drop=True)
assert np.array_equal(result.loc[old,F+['Label']].to_numpy(),prior[F+['Label']].to_numpy())
out=result.loc[new].reset_index()
out.to_csv(R/f'{dom}_new.csv.gz',index=False)
(R/f'{dom}_sample.json').write_text(json.dumps(dict(domain=dom,source=p.name,source_rows=total,old_sample_seed=seed,new_sample_seed=20261209,old_row_identity_verified=True,new_rows=len(out),new_attack_count=int(out.Label.sum()),source_member=name),indent=2))
print(dom,'sample ready',out.shape,flush=True)
