"""Read NPZ keys and shapes without refitting. Usage: python inspect_vector_metadata.py FILE.npz"""
import sys,json,hashlib,numpy as np
from pathlib import Path
p=Path(sys.argv[1])
with np.load(p,allow_pickle=False) as z:
 print(json.dumps(dict(file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),arrays={k:dict(shape=list(z[k].shape),dtype=str(z[k].dtype)) for k in z.files}),indent=2))
