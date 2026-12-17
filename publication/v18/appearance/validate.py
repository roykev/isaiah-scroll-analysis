import cv2,numpy as np,pandas as pd,sys
from pathlib import Path
r=Path('results')
a=pd.read_csv('data/p3_column_appearance_and_profiles.csv').set_index('physical_column')
orig=cv2.imread(sys.argv[1])
strips=pd.read_csv('data/p3_composite_strips.csv')
checks=[]
for rec in strips.itertuples():
 c=rec.physical_column
 im=cv2.imread('cols/col_%02d.png'%c)
 h,w=im.shape[:2];y,end=map(int,rec.strip_rows.split('-'))
 assert end-y==h
 row=orig[y+h//2].tobytes();search=im[h//2].tobytes();x=row.index(search)//3
 assert np.array_equal(orig[y:end,x:x+w],im)
 g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
 p=cv2.erode((cv2.GaussianBlur(g,(0,0),15)>90).astype(np.uint8),np.ones((41,41),np.uint8))>0
 ink=(cv2.adaptiveThreshold(cv2.GaussianBlur(g,(3,3),0),255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY_INV,25,12)>0)&p
 bg=p & (cv2.dilate(ink.astype(np.uint8),np.ones((7,7),np.uint8))==0)
 v=[g[bg].mean(),g[bg].mean()-g[ink].mean(),cv2.Laplacian(g,cv2.CV_64F)[p].var()]
 err=abs(v-a.loc[c,['background_mean','contrast','sharpness_proxy']].values).max() if c in a.index else np.nan
 checks.append([c,rec.composite_strip,x,y,x+w,end,err])
t=pd.DataFrame(checks,columns=['physical_column','strip','left','top','right_exclusive','bottom_exclusive','max_covariate_error'])
print(t.groupby('strip').physical_column.agg(['min','max']),t.max_covariate_error.max())
assert t.max_covariate_error.max()<1e-8
t.to_csv(r/'pixel_checks.csv',index=False)
