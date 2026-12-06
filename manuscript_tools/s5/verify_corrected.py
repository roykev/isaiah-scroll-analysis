from pathlib import Path
import runpy,json
import numpy as np,pandas as pd
from matplotlib.axes import Axes
O=Path(__file__).resolve().parent;captured=[];orig=Axes.bar

def record(self,x,height,*args,**kw):
 
 if len(np.atleast_1d(x))==54:captured.append((np.array(x),np.array(height)))
 return orig(self,x,height,*args,**kw)
Axes.bar=record
try:runpy.run_path(str(O/'render_s5_corrected.py'),run_name='__main__')
finally:Axes.bar=orig
B=pd.read_csv(O/'data/bootstrap_cuts.csv');assert len(captured)==3
checks=[]
for feat,(x,y) in zip(['stroke_width','shape_raw','shape_stroke_normalized'],captured):
 b=B[(B.feature==feat)&(B.scheme=='components_within_lines')];expected=b.column.value_counts().reindex(range(1,55),fill_value=0).to_numpy()/len(b)*100
 assert np.array_equal(x,np.arange(1,55)) and np.allclose(y,expected,rtol=0,atol=1e-12) and abs(y.sum()-100)<1e-12
 checks.append(dict(feature=feat,all_54_columns_plotted=True,percentage_total=float(y.sum()),resamples=len(b),col8_percent=float(y[7]),col9_percent=float(y[8])))
(O/'corrected_verification.json').write_text(json.dumps(checks,indent=2));print('Corrected figure: all 3 bootstrap panels include all 1000 resamples and sum to 100%.')
