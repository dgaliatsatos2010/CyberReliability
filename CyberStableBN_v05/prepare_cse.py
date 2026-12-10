from pathlib import Path
import numpy as np,pandas as pd,zipfile,sys,json,hashlib
from evaluate import F
R=Path(__file__).parent
with zipfile.ZipFile(sys.argv[1]) as z:
    cse=pd.read_csv(z.open('NF-CSE-CIC-IDS2018-v2_sample.csv'),usecols=F+['Label'])
    meta=json.loads(z.read('sampling_metadata.json'))
    assert hashlib.sha256(z.read('NF-CSE-CIC-IDS2018-v2_sample.csv')).hexdigest()==meta['sample_csv_sha256']
old=pd.read_csv(R/'pilot.csv.gz').query("domain=='CSE'")
add=pd.read_csv(R/'previous_cse_additional.csv.gz')
ix=cse.sample(n=30000,random_state=20).index
assert np.array_equal(cse.loc[ix,F+['Label']].to_numpy(),old[F+['Label']].to_numpy())
assert np.array_equal(cse.loc[add.original_sample_row,F+['Label']].to_numpy(),add[F+['Label']].to_numpy())
assert not set(ix)&set(add.original_sample_row)
new=cse.drop(index=np.r_[ix,add.original_sample_row]).copy()
new.insert(0,'row_id',new.index)
new.to_csv(R/'CSE_new.csv.gz',index=False)
