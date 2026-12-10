from pathlib import Path
import pandas as pd,numpy as np
out=Path(__file__).parent
raw=pd.read_csv(out/'metrics.csv')
import hashlib, json, zipfile, shutil
from sklearn.metrics import roc_auc_score
audit=[]
metrics_cols=['coverage','risk','balanced_risk','fpr','fnr','benign_coverage','attack_coverage','attack_detected','attack_wrongly_cleared','attack_deferred','aurc','error_auroc']
for target, g in raw.groupby('target'):
    s=pd.read_csv(out/f'{target}_scores.csv.gz',float_precision='round_trip')
    for (model,selector,subset), gg in g.groupby(['model','selector','subset']):
        mask=s.novel.to_numpy(bool) if subset=='novel_vectors' else np.ones(len(s),bool)
        y=s.label.to_numpy()[mask]; pred=s[model+'_pred'].to_numpy()[mask]; score=s[model+'_'+selector].to_numpy()[mask]; tie=s.tie.to_numpy()[mask]
        o=np.lexsort((tie,-score)); yy=y[o]; pp=pred[o]
        fp=np.cumsum((yy==0)&(pp==1));fn=np.cumsum((yy==1)&(pp==0)); a0=np.cumsum(yy==0);a1=np.cumsum(yy==1)
        n=len(y); n0=a0[-1];n1=a1[-1]
        aurc=np.mean((fp+fn)/np.arange(1,n+1)); ea=roc_auc_score(y!=pred,-score) if len(np.unique(y!=pred))==2 else np.nan
        for row in gg.itertuples():
            k=int(row.accepted)
            boundary_ok=(k==n or k==0 or score[o[k-1]]>score[o[k]]) if row.protocol=='source_threshold' else k==max(1,int(np.floor(row.nominal_coverage*n)))
            if k:
                i=k-1; fpr=fp[i]/a0[i] if a0[i] else np.nan;fnr=fn[i]/a1[i] if a1[i] else np.nan
                vals=[k/n,(fp[i]+fn[i])/k,(fpr+fnr)/2,fpr,fnr,a0[i]/n0,a1[i]/n1,(a1[i]-fn[i])/n1,fn[i]/n1,1-a1[i]/n1,aurc,ea]
            else: vals=[0,np.nan,np.nan,np.nan,np.nan,0,0,0,0,1,aurc,ea]
            prev=[getattr(row,c) for c in metrics_cols]
            arr=np.array(vals); pr=np.array(prev)
            same_na=np.array_equal(np.isnan(arr),np.isnan(pr)); diff=np.nanmax(np.abs(arr-pr))
            audit.append(dict(target=target,model=model,selector=selector,subset=subset,protocol=row.protocol,nominal_coverage=row.nominal_coverage,accepted=k,max_abs_diff=diff,boundary_ok=boundary_ok,passed=bool(same_na and diff<1e-10 and boundary_ok)))
a=pd.DataFrame(audit);a.to_csv(out/'metric_replay.csv',index=False)
print(a.groupby('protocol').passed.agg(['sum','count'])); print(a.max_abs_diff.max())