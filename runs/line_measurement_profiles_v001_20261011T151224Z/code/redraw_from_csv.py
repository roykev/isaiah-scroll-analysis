"""Redraw all six figures from the exported tables/line_measurements_*.csv only (no parent runs, caches or imagery needed).
Run from the run folder: python code/redraw_from_csv.py [output_dir]   (default figures_redrawn/). Checks the redrawn PNG pixels against figures/."""
import os, sys; sys.path.insert(0, 'code')
import numpy as np, pandas as pd, matplotlib.image as mpimg, plotting
out = sys.argv[1] if len(sys.argv) > 1 else 'figures_redrawn'; os.makedirs(out, exist_ok=True)
F = {n: pd.read_csv(f'tables/line_measurements_{n}.csv') for n in ('wikimedia_matched', 'zenodo_cleaned', 'wikimedia_full_54_optional')}
YLIM, PLOTTED = plotting.ylims(F.values()), {}
for n, D in F.items():
    for zoom in (False, True):
        stem = f'{n}_{"zoom_columns_25_30" if zoom else "full_range"}'; plotting.draw(D, zoom, f'{out}/{stem}', YLIM, PLOTTED)
        same = np.array_equal(mpimg.imread(f'{out}/{stem}.png'), mpimg.imread(f'figures/{stem}.png')) if os.path.exists(f'figures/{stem}.png') else None
        print(stem, 'PNG pixel-identical to figures/:', same)
