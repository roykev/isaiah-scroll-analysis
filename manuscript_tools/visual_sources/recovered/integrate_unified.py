from pathlib import Path
import re,shutil,subprocess,base64
O=Path(__file__).resolve().parent
def revise(s):
 if 'visual_22.png' in s:return s
 s=s.replace('![Feature examples followed immediately by their spatial profiles](visual_21.png)','![Unified feature examples, spatial trajectories and estimated positional parts](visual_22.png)')
 s=re.sub(r'\*\*Fig 6\..*?(?=\n\n)', '''**Fig 6. Visual features, spatial patterns and estimated positional parts.** (A) Relative stroke width, (B) raw shape and (C) stroke-normalized shape. Each section combines component examples, a whole-scroll trajectory and estimated-part strips, with linked enlargements of Columns 25–30. Three Wikimedia specimens from each of Columns 1, 29 and 50 recur across sections. A overlays skeletons and reports patch-relative ink area per skeleton length; B shows raw-HOG input patches; C shows skeleton-redrawn patches. These similarity-selected illustrations are not regional averages or verified same-type matches (S4.1 Appendix).

Curves retain archived matched-Wikimedia and cleaned-Zenodo column summaries. A plots relative width; B and C plot held-out shape scores on source-specific fitted axes. Insets repeat the same values and vertical limits. Shading marks an inspection region, not a confidence interval; dotted lines locate the example columns. W/Z strips show the positional parts estimated by each source and feature’s strongest single-cut scan. They are not score-sign thresholds or writer classifications. Purple marks a column containing the cut; white gaps mark excluded Columns 16 and 46. This column-level display does not show the exact within-column cut: those locations are reported in Table 2. The held-out width-score trajectory is retained in S3 Fig.''',s)
 for n,num in [('13',8),('17',9)]:
  s=re.sub(r'!\[[^\n]*\]\(visual_'+n+r'\.png\)\n\n\*\*Fig '+str(num)+r'\..*?\n\n','',s,flags=re.S)
 s=s.replace('(Fig 8)','(Fig 6)').replace('(Fig 9)','(Fig 6; S3 Fig for width scores)').replace('Fig 10','Fig 8').replace('Figs 9 and 10','Figs 6 and 8')
 return s
if __name__=='__main__':
 p=O/'illustrated_article.md';p.write_text(revise(p.read_text()))
 shutil.copyfile(O.parent/'unified_central_figure/unified_central_figure.png',O/'visual_22.png')
 p=O/'build_article.py';s=p.read_text();needle='combined=combine_fig6(combined)';s=s.replace(needle,needle+'\nfrom integrate_unified import revise as unify_figures\ncombined=unify_figures(combined)');p.write_text(s)
 p=O/'render_current_article.py';p.write_text(p.read_text().replace('range(1,22)','range(1,23)'))
 p=O/'draw_phased_workflow.py';s=p.read_text().replace('Figs 5, 8–9','Figs 5–6').replace('Figs 9–10','Figs 6, 8').replace('Fig 8 · assignment','Fig 6 · assignment').replace('Fig 9 · trajectories','Fig 6 · trajectories');p.write_text(s)
 subprocess.run(['python3',str(p)],check=True)
 subprocess.run(['pandoc',str(O/'illustrated_article.md'),'-t','html5','--mathml','-o',str(O/'body.html')],check=True)
 body=(O/'body.html').read_text()
 for name in set(re.findall(r'src="(visual_\d+\.png)"',body)):
  body=body.replace('src="'+name+'"','src="data:image/png;base64,'+base64.b64encode((O/name).read_bytes()).decode()+'"')
 p=O/'illustrated_article.html';s=p.read_text();p.write_text(s[:s.index('<article>')+9]+body+s[s.index('</article>'):])
 assert 'Fig 9.' not in body and 'Fig 10.' not in body and 'src="visual_' not in body
 print('Main figure captions:',re.findall(r'\*\*Fig (\d+)\.',(O/'illustrated_article.md').read_text()))
