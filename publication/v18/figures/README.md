# Main figures

Use Python 3.12. Install requirements.txt and put the Wikimedia photograph in this directory as source.jpg. From this directory run the following commands.

```sh
python extract.py
python units.py
python figures.py
```

The first command verifies the input hash, splits 54 columns, and derives the three ink masks. The second checks 30 selected components and retained counts for 178 lines and generates a line overlay. The final command renders Times core-font PDFs and RGB TIFFs at 300 dpi. No Zenodo image crops are required. Frozen data are from the project repository at commit 0c5320d03f525216a6e3af4d1107c041bedd26e1 and the supplied numerical tables. The numerical Zenodo comparison uses binet_cleaned. The direct variant is excluded.

Fig 1 summarizes the same measurements as Figs 2–6. Fig 3 reads the 54 columns of similarity_matrix.csv and uses the recorded PC1 and frequency group from columns.csv. Fig 4 uses ten-line observations and the 0.30 LOWESS fit from trend_curves.csv. Fig 5 uses per_column_side_by_side.csv and the regional selection file. Strip colors encode the matched cuts from Table 2. Wikimedia strips are newly rendered from the JPEG. Fig 6 reads individual fold ratios and the archived pooled ratios in fig6_data.csv. It checks individual fold values against figure_fold_data.csv. The pooled ratio divides pooled losses, rather than averaging ratios. Original figure construction is described in the project repository. Visual appearance can vary by platform.
