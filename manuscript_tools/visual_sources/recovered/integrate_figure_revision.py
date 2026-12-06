from pathlib import Path
import re,shutil
O=Path(__file__).resolve().parent
def revise(s):
 s=s.replace('Whole-column correlation, co-clustering stability and scores','Whole-column correlation and principal-component scores')
 s=re.sub(r'\*\*Fig 5\..*?(?=\n\n)', '**Fig 5. Whole-column analysis from the presentation.** (A) Correlation of column profiles. (B) Principal-component scores colored by the original cluster assignments. The matrix columns, PCA bar centers and scroll strip share the same Column 1–54 horizontal coordinates, increasing from left to right. Original raster plot areas are aligned for display; numerical values have not been reconstructed from their colors. Pairwise co-clustering stability is shown separately in S4 Fig. The baseline grouping does not establish writer identities.',s)
 old='![Three features and their whole-scroll profiles](visual_12.png)'
 new='''![Regional specimens illustrating the three feature representations](visual_19.png)

**Fig 6A. Component examples from the beginning, middle and end of the scroll.** Three specimens from each of Columns 1, 29 and 50 are repeated across the relative-width, raw-shape and stroke-normalized rows. Arrows locate their source columns. The width row overlays skeletons and reports patch-relative ink area per skeleton length; the remaining rows show the raw input forms and skeleton-redrawn forms. These are exploratory similarity-selected examples, not verified same-type matches or representative regional samples. Selection details are given in S4.1 Appendix.

![Three features and their whole-scroll profiles](visual_12.png)'''
 if 'visual_19.png' not in s:s=s.replace(old,new)
 s=re.sub(r'\*\*Fig 6\. Relative width.*?(?=\n\n)', '**Fig 6B. Aggregate feature profiles across the scroll.** Archived matched-Wikimedia and cleaned-Zenodo summaries are aligned to the full Column 1–54 axis. These profiles summarize the analysis units across each column, rather than the selected specimens in Panel A. Relative width is dimensionless and patch-relative; shape scores use source-specific fitted axes. Feature rows have different numerical scales. Shading marks Columns 25–30 for inspection, not a confidence interval. Panels A and B connect visible measurements to their spatial summaries without treating the examples as evidence of regional prevalence.',s)
 s=s.replace('Linked local panels repeat Columns 25–30.','Framed insets enlarge Columns 25–30 using exactly the same plotted values and the same vertical limits as their respective overview charts. Connector lines identify the enlarged region; the insets are not separate analyses.')
 s=s.replace('| S3 Fig | Source trajectories, scan curves and conditional resampling |','| S3 Fig | Source trajectories, scan curves and conditional resampling |\n| S4 Fig | Whole-column co-clustering stability |') if '| S4 Fig |' not in s else s
 s=s.replace('Fig 5 reproduces the column-profile correlation matrix, the co-clustering stability panels and the principal-component score plot from the supplied presentation.','Fig 5 reproduces the column-profile correlation matrix and principal-component score plot from the supplied presentation; S4 Fig retains the co-clustering stability panels.')
 marker='### S4.2 Source comparisons and column availability'
 extra='''![Baseline co-clustering stability under type omission and subsampling](visual_20.png)

**S4 Fig. Whole-column co-clustering stability.** Original presentation panels show assignment agreement under component-type omission and subsampling. These are conditional stability summaries, not held-out correlations or independent evidence of writer identity.

The regional specimens in Fig 6A were selected in a separate illustration-only retrieval. For each of Columns 1, 29 and 50, the three extracted components nearest to a fixed reference (Column 29, component index 451) were selected by Euclidean distance between 128-dimensional stroke-normalized HOG descriptors; the reference itself was included. This selection does not use the frozen model’s learned component-type assignments and does not establish that the specimens are the same character or type. The extraction pool was not checked against final retained-component membership. Component identifiers, bounding boxes, distances and displayed measurements are recorded in `regional_example_selection.csv`, with the selection procedure in `regional_example_selection_method.json`. The same nine specimens are reused across feature rows. Their widths should not be interpreted as regional averages, and similarity-based selection does not test a regional difference. This illustration introduces no changes to the fitted models, aggregate profiles, statistical tests or reported conclusions.

'''
 if 'visual_20.png' not in s:s=s.replace(marker,extra+marker)
 return s
if __name__=='__main__':
 p=O/'illustrated_article.md';p.write_text(revise(p.read_text()))
 for a,b in [('selection_provenance.csv','regional_example_selection.csv'),('selection_method.json','regional_example_selection_method.json')]:shutil.copyfile(O.parent/'fig6_regional_preview'/a,O/b)
 p=O/'render_current_article.py';p.write_text(p.read_text().replace('range(1,19)','range(1,21)'))
 p=O/'build_article.py';s=p.read_text();needle='from editorial_consolidation import';print('Builder integration location:',[l for l in s.splitlines() if 'consolidat' in l])
