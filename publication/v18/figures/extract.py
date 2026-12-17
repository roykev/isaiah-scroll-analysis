from pathlib import Path
import cv2,os,numpy as np,hashlib
from scipy.ndimage import uniform_filter1d
from scipy.signal import find_peaks
D=Path(__file__).resolve().parent
C=D/'code'
assert hashlib.sha256((D/'source.jpg').read_bytes()).hexdigest()=='093dee0b11bfff857edd495d7ba702ea168b81cc6d5de409dee614d01041d0a2'
s=(C/'scroll.py').read_text()
exec(s[s.index('def split_scroll'):s.index('def extract_letter_patches')])
paths=split_scroll_into_columns(str(D/'source.jpg'),str(D/'cols'))
assert len(paths)==54
s=(C/'scroll_lines.py').read_text()
exec(s[s.index('def extract_letters'):s.index('    n, cc_labels, stats')]+ '    return thresh\n')
for i in (25,29,30):
 m=extract_letters(paths[i-1]);print(i,m.shape);cv2.imwrite(str(D/f'mask{i}.png'),255-m)
