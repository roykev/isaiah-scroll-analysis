import sys,os,glob,hashlib
sys.path.insert(0,'code')
import scroll_lines as base,scroll
import numpy as np,pandas as pd
source=sys.argv[1]
assert hashlib.sha256(open(source,'rb').read()).hexdigest()=='093dee0b11bfff857edd495d7ba702ea168b81cc6d5de409dee614d01041d0a2'
paths=scroll.split_scroll_into_columns(source,'cols')
assert len(paths)==54
base.load_scroll_letters(sorted(paths),cache_path='cache.npz')
