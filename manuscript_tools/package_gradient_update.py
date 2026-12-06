from pathlib import Path
import json,zipfile,hashlib,shutil
P=Path('/workspace/scratch/1814579f301b/deliverables/plos_submission_20261008');R=P.parents[1]
for folder,name in [('gradient_delivery_reading','illustrated_manuscript'),('gradient_qa_formal','manuscript'),('gradient_delivery_si','supporting_information')]:
 p=R/folder/f'{name}.pdf'
 if not p.exists():raise RuntimeError(str(p))
 shutil.copyfile(p,P/f'{name}.pdf')
f=P/'submission_checklist.md';s=f.read_text().replace('Fig5.tif','Fig6.tif');s+='\n## 9 October spatial-profile revision\n\nThe main article now includes descriptive multi-line PCA profiles (Fig 4), followed by single-split summaries (Fig 5) and held-out prediction (Fig 6). Dictionary/PCA fitting is position-free; display-axis selection and LOWESS use position. No new predictive validation or transition-form decision is claimed. The accompanying S7 Appendix and frozen descriptive tables record aggregation, coordinate selection and display scope. The original six-fold prediction and cross-source assignment numbers are unchanged.\n\nThe earlier build_submission.py and update_prediction_layout.py scripts describe preceding editorial versions and must not be run to rebuild this revision. Current manuscript files are authoritative.\n';f.write_text(s)
f=P/'tables/README.md';f.write_text(f.read_text()+'\nAdded frozen unit_scores.csv, pca_explained_variance.csv and pc_column_context.csv from position_free_units_v002_20261009T061328Z; trend_curves.csv from position_free_trend_v003_20261009T070505Z. These descriptive full-data fits are distinct from training-only predictive results.\n')
with zipfile.ZipFile(P/'S2_numerical_tables.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted((P/'tables').glob('*')):z.write(p,'tables/'+p.name)
# Include immutable input evidence for the new figure and an exact plotting script.
E=P/'descriptive_evidence';E.mkdir(exist_ok=True)
for name in ['position_free_units_v002_20261009T061328Z_review.zip','position_free_trend_v003_20261009T070505Z_review.zip']:shutil.copyfile(R/'upload'/name,E/name)
s=(R/'refocus_article.py').read_text();plot=s[s.index('d=frames['):s.index('# Existing paragraphs')];header="from pathlib import Path\nimport pandas as pd,matplotlib\nmatplotlib.use('Agg')\nimport matplotlib.pyplot as plt\nfrom matplotlib.lines import Line2D\nfrom PIL import Image\nP=Path(__file__).resolve().parent\nframes={n:pd.read_csv(P/'tables'/n) for n in ['trend_curves.csv','pc_column_context.csv']}\n";(P/'render_gradient_figure.py').write_text(header+plot)
files=[p for p in P.iterdir() if p.suffix in ['.md','.docx','.pdf','.html']]+[P/'S2_numerical_tables.zip',P/'render_gradient_figure.py']
files+=list((P/'figures').glob('*'))+list((P/'tables').glob('*'))+list(E.glob('*'))
files=[p for p in files if p.is_file()]
manifest={'revision':'spatial-profile-refocus-20261009','files':[{'path':str(p.relative_to(P)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]};(P/'package_manifest.json').write_text(json.dumps(manifest,indent=2))
with zipfile.ZipFile(P/'plos_submission_package_20261008.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in files+[P/'package_manifest.json']:z.write(p,str(p.relative_to(P)))
previous={}
for name in ['upload_result.json','update_upload_result.json']:
 for x in json.loads((P/name).read_text())['results']:
  if x['status']=='succeeded':previous[Path(x['local_path']).name]=x
names=['manuscript.docx','manuscript.pdf','manuscript.md','illustrated_manuscript.docx','illustrated_manuscript.pdf','illustrated_manuscript.html','supporting_information.docx','supporting_information.pdf','supporting_information.md','S2_numerical_tables.zip','submission_checklist.md','plos_submission_package_20261008.zip']
req=[]
for n in names:
 x=previous[n];req.append({'local_path':str(P/n),'purpose':'replace_library_file','library_file_id':x['library_file_id'],'expected_current_version':x['current_version_number'],'version_reason':'Spatial-profile refocus, descriptive PCA figure and supporting evidence'})
(P/'gradient_upload.json').write_text(json.dumps({'uploads':req},indent=2));print('Packaged',len(files),'files; upload',len(req),'replacements')
