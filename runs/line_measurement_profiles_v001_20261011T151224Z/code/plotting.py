"""Plotting for line measurement profiles (shared by line_profiles.py and redraw_from_csv.py)."""
import numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
BLUE, ORANGE, GRID, SHADE, MISS = '#2a78d6', '#eb6834', '#d9d8d4', '#eda100', '#52514e'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'svg.fonttype': 'none', 'axes.spines.top': False, 'axes.spines.right': False})
YL = [('relative_width', 'relative_width_moving_mean_5', 'Relative stroke width\n(ink area / skeleton length,\nsize-normalised 32-px patch)'),
      ('raw_shape_score', 'raw_shape_moving_mean_5', 'Raw-shape score\n(full-data between-part axis;\n−1 / +1 = part means)'),
      ('normalized_shape_score', 'normalized_shape_moving_mean_5', 'Stroke-normalised-shape score\n(full-data between-part axis;\n−1 / +1 = part means)')]
TITLE = dict(wikimedia_matched='Wikimedia matched — 52 columns, 1,548 lines (shape representation: verified deterministic re-execution)',
             zenodo_cleaned='Zenodo cleaned (BiNet) — 52 columns, 1,502 lines (shape representation: frozen full-data vectors)',
             wikimedia_full_54='OPTIONAL — Wikimedia full — 54 columns, 1,608 lines (frozen full-data vectors; not column-matched to Zenodo)')
def draw(D, zoom, path, YLIM, PLOTTED):
    s = D.source.iloc[0]; x = D.global_line_index.values; colv = D.physical_column.values
    first = D.groupby('physical_column').global_line_index.min(); last = D.groupby('physical_column').global_line_index.max()
    fig, axs = plt.subplots(3, 1, figsize=(15, 9.6) if not zoom else (12, 9.6), sharex=True)
    for i, (v, mm, lab) in enumerate(YL):
        ax = axs[i]; y = D[v].values; PLOTTED[(s, zoom, v)] = (x.copy(), y.copy(), D[mm].values.copy())
        ax.axvspan(first[25] - 0.5, last[30] + 0.5, color=SHADE, alpha=0.13, lw=0, zorder=0)
        for c in first.index[1:]: ax.axvline(first[c] - 0.5, color=GRID, lw=0.6, zorder=1)
        for gap in (16, 46):
            if gap not in first.index and (gap - 1) in first.index: ax.axvline(first[gap + 1] - 0.5, color=MISS, lw=1.1, ls=(0, (2, 2)), zorder=2)
        ax.scatter(x, y, s=5 if not zoom else 14, color=BLUE, alpha=0.35 if not zoom else 0.55, lw=0, zorder=3)
        for c in first.index:                                         # moving mean drawn column by column: never joined across boundaries or gaps
            m = colv == c; ax.plot(x[m], D[mm].values[m], color=ORANGE, lw=1.5 if not zoom else 2, zorder=4)
        if v != 'relative_width':
            for ref in (-1, 1): ax.axhline(ref, color='#9a9994', lw=0.6, ls=':', zorder=1)
        ax.set_ylabel(lab, fontsize=8.5); ax.set_ylim(YLIM[(s, v)]); ax.grid(False)
    if zoom:
        xl = (first[25] - 0.5, last[30] + 0.5); axs[-1].set_xlim(xl)
        nlc = D.groupby('physical_column').line_in_column.transform('max')
        tick = D[(D.physical_column.between(25, 30)) & ((D.line_in_column == 1) | ((D.line_in_column % 10 == 0) & (D.line_in_column <= nlc - 3)))]
        axs[-1].set_xticks(tick.global_line_index); axs[-1].set_xticklabels(tick.line_in_column.astype(str), fontsize=7.5)
        axs[-1].set_xlabel('Line number within column (ticks at line 1, 10, 20, 30); horizontal position = sequential line index of this source')
    else:
        axs[-1].set_xlim(-10, x.max() + 10); axs[-1].set_xlabel('Sequential line index (0-based, reading order through the available physical columns of this source)')
    top = axs[0].secondary_xaxis('top'); centres = (first + last) / 2
    show = [c for c in centres.index if (zoom and 25 <= c <= 30) or (not zoom and (c % 3 == 1 or c in (25, 30)) and not (c in (28, 31)))]
    top.set_xticks([centres[c] for c in show]); top.set_xticklabels([str(c) for c in show], fontsize=8); top.set_xlabel('Physical column', fontsize=8.5)
    txt = 'Columns 25–30: inspection region (shaded; not an uncertainty interval)'
    if not zoom: axs[0].text((first[25] + last[30]) / 2, 0.985, 'Columns 25–30\ninspection region\n(not an uncertainty interval)', transform=axs[0].get_xaxis_transform(), ha='center', va='top', fontsize=7, color='#7a5a00')
    if s != 'wikimedia_full_54' and not zoom:
        for gap in (16, 46): axs[0].text(first[gap + 1] - 0.5, 0.985, f'col {gap} not available ', rotation=90, va='top', ha='right', fontsize=7, color=MISS, transform=axs[0].get_xaxis_transform())
    axs[2].legend(handles=[Line2D([], [], marker='o', ls='', color=BLUE, alpha=0.5, ms=4, label='one retained text line'), Line2D([], [], color=ORANGE, lw=2, label='centred 5-line moving mean within column (needs 5 lines)')]
                  + ([Line2D([], [], color=MISS, ls=(0, (2, 2)), label='missing physical column')] if (s != 'wikimedia_full_54' and not zoom) else []), loc='lower center', fontsize=8, frameon=False, ncol=4, bbox_to_anchor=(0.5, -0.42 if not zoom else -0.30))
    fig.suptitle(TITLE[s] + ('\nZoom on Columns 25–30 — same y-scales as the full figure; the whole view lies in the inspection region (not an uncertainty interval)' if zoom else ''), fontsize=10 if zoom else 10.5, x=0.01, ha='left')
    fig.tight_layout(rect=(0, 0.03, 1, 0.97 if not zoom else 0.955), h_pad=0.6)
    for ext in ('png', 'svg'): fig.savefig(f'{path}.{ext}', dpi=200 if ext == 'png' else None, metadata={'Date': None} if ext == 'svg' else None)
    plt.close(fig)
def ylims(frames):
    YLIM = {}
    for D in frames:
        for v, _, _ in YL:
            y = D[v].values[np.isfinite(D[v].values)]; lo, hi = np.percentile(y, [0, 100]); pad = 0.04 * (hi - lo); YLIM[(D.source.iloc[0], v)] = (lo - pad, hi + pad)
    return YLIM
