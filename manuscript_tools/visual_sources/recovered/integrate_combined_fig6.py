from pathlib import Path
import re,shutil,subprocess,ast,base64
O=Path(__file__).resolve().parent
def revise(s):
 s=re.sub(r'!\[Regional specimens illustrating.*?\*\*Fig 6B\..*?(?=\n\n)', '''![Feature examples followed immediately by their spatial profiles](visual_21.png)

**Fig 6. Visible feature measurements and whole-scroll profiles.** (A) Relative stroke width, (B) raw shape and (C) stroke-normalized shape. Each section places three Wikimedia component examples from each of Columns 1, 29 and 50 directly above its corresponding graph. The same nine specimens recur across sections. Orange overlays in A show skeletons; displayed widths are patch-relative ink area per skeleton length. B shows input patches used for raw HOG, and C shows skeleton-redrawn patches used for normalized HOG. These are exploratory similarity-selected illustrations, not verified same-type matches or representative regional samples (selection details: S4.1 Appendix). Curves retain archived matched-Wikimedia and cleaned-Zenodo column summaries across the full Column 1–54 axis; they summarize the analysis units, rather than the selected examples. Dotted lines locate the example columns. Shading marks Columns 25–30 for inspection, not a confidence interval. Relative width is dimensionless and patch-relative; shape scores use source-specific fitted axes, and feature rows have different numerical scales.''',s,flags=re.S)
 return s.replace('regional specimens in Fig 6A','regional specimens in Fig 6')
if __name__=='__main__':
 p=O/'illustrated_article.md';p.write_text(revise(p.read_text()))
 shutil.copyfile(O.parent/'fig6_integrated_preview/fig6_integrated_preview.png',O/'visual_21.png')
 p=O/'build_article.py';s=p.read_text();s=s.replace('combined=revise(combined)','combined=revise(combined)\nfrom integrate_combined_fig6 import revise as combine_fig6\ncombined=combine_fig6(combined)');p.write_text(s)
 p=O/'render_current_article.py';p.write_text(p.read_text().replace('range(1,21)','range(1,22)'))
 subprocess.run(['pandoc',str(O/'illustrated_article.md'),'-t','html5','--mathml','-o',str(O/'body.html')],check=True)
 body=(O/'body.html').read_text()
 for name in set(re.findall(r'src="(visual_\d+\.png)"',body)):
  body=body.replace('src="'+name+'"','src="data:image/png;base64,'+base64.b64encode((O/name).read_bytes()).decode()+'"')
 old=(O/'illustrated_article.html').read_text();start=old.index('<article>')+len('<article>');end=old.index('</article>');(O/'illustrated_article.html').write_text(old[:start]+body+old[end:])
 assert 'Fig 6B.' not in body and 'src="visual_' not in body and 'Visible feature measurements' in body
