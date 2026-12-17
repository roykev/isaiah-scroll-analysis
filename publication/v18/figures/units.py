from pathlib import Path
import numpy as np,pandas as pd,cv2
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
D=Path(__file__).resolve().parent
C=D/'code'
s=(C/'scroll_lines.py').read_text()
from skimage.morphology import skeletonize
exec(s[s.index('LETTER_SIZE ='):s.index('def load_scroll_letters')])
prov=pd.read_csv(D/'component_example_provenance.csv')
ref=pd.read_csv(D/'lines.csv')
units=[];counts=[]
for c in [1,10,20,29,40,50]:
 p=str(D/f'cols/col_{c:02d}.png');patch,meta,(h,w)=extract_letters(p);g=prov[prov.column==c];idx=g.component_index.values
 assert (meta.iloc[idx][['x','y','w','h']].values==g[['x','y','w','h']].values).all()
 units.append(patch[idx]);line,centres,pitch,slant=segment_lines(meta,h,w)
 saved=ref[ref.physical_column==c].n_components.to_numpy();valid=(line>=0)&~meta.touches_border.values
 actual=np.bincount(line[valid]);print(c,len(saved),len(actual),np.array_equal(saved,actual),actual.sum(),saved.sum());counts.append([c,len(saved),len(actual),int(actual.sum()),int(saved.sum()),bool(np.array_equal(saved,actual))])
 assert np.array_equal(saved,actual)
 if c==29:
  meta['line']=line;save_line_overlay(p,meta,centres,slant,str(D/'overlay.png'))
np.save(D/'units.npy',np.array(units))
pd.DataFrame(counts,columns=['column','saved_lines','replayed_lines','replayed_components','saved_components','all_line_counts_match']).to_csv(D/'checks.csv',index=False)
