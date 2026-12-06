from pathlib import Path
import re,copy,base64,subprocess
from docx import Document
from PIL import Image
from lxml import html, etree
P=Path('/workspace/scratch/1814579f301b/deliverables/plos_submission_20261008')
# Regenerate only prediction figure from frozen numerical tables.
script=(P.parent/'visuals_20261008/build_visuals.py').read_text()
header=script[:script.index('# 1 explicit workflow')]
header=header.replace("OUT=ROOT/'deliverables/visuals_20261008'","OUT=ROOT/'deliverables/plos_submission_20261008/figures'")
start=script.index('# predictive rows');end=script.index('# supplement calibration')
plot=script[start:end].replace("fold=table('v003','cut_interval/cut_interval_sensitivity_by_fold.csv');summ=table('v003','cut_interval/cut_interval_sensitivity_summary.csv')","fold=pd.read_csv(OUT.parent/'tables/cut_interval_sensitivity_by_fold.csv');summ=pd.read_csv(OUT.parent/'tables/cut_interval_sensitivity_summary.csv')")
plot=plot.replace("ax.text(2.0,y,f'{ss.pooled_ratio_midpoint:.3f}\\n{int(ss.folds_improvement_persists)}/6 folds',ha='right',va='center',fontsize=10,color=col,weight='bold')","ax.text(1.03,y,f'Pooled ratio: {ss.pooled_ratio_midpoint:.3f}\\nImproved: {int(ss.folds_improvement_persists)}/6 folds',transform=ax.get_yaxis_transform(),ha='left',va='center',fontsize=10,color=col)")
plot=plot.replace('figsize=(14,6.7)','figsize=(16,6.7)').replace('right=.97','right=.85').replace('wspace=.22','wspace=.95').replace("'fig05_held_out_prediction'","'Fig5'")
exec(header+plot)
im=Image.open(P/'figures/Fig5.png').convert('RGB');im.thumbnail((2250,2625));im.save(P/'figures/Fig5.tif',compression='tiff_lzw',dpi=(300,300))
main=(P/'manuscript.md').read_text();table=re.search(r'\*\*Table 3\..*?(?=\n\nFull-vector)',main,re.S).group(0)
ref='Numerical results are provided in S1 Table in the Supporting Information.'
extra=' Row labels give the pooled ratio and the number of folds with improvement. Numerical results are also provided in S1 Table.'
for name in ['manuscript','illustrated_manuscript']:
 p=P/(name+'.md');s=p.read_text().replace(table,ref).replace('Step-model losses are unchanged over the evaluated positions in their selected cut intervals.','Step-model losses are unchanged over the evaluated positions in their selected cut intervals.'+extra);p.write_text(s)
p=P/'supporting_information.md';s=p.read_text();anchor='## S2 Appendix. Prediction targets and complete evaluation';s=s.replace(anchor,anchor+'\n\n'+table.replace('Table 3.','S1 Table.'));p.write_text(s)
# Preserve native equations, styles, footer and table widths in Word.
main_doc=Document(P/'manuscript.docx');saved_table=copy.deepcopy(main_doc.tables[2]._tbl)
caption=next(p.text for p in main_doc.paragraphs if p.text.startswith('Table 3.')).replace('Table 3.','S1 Table.')
for name in ['manuscript','illustrated_manuscript']:
 d=Document(P/(name+'.docx'));t=d.tables[2]._tbl;t.getparent().remove(t)
 for p in d.paragraphs:
  if p.text.startswith('Table 3.'):
   p.clear();p.add_run(ref);p.paragraph_format.keep_with_next=False
  if p.text.startswith('Fig 5.'):
   p.add_run(extra)
 if name=='illustrated_manuscript':
  sh=d.inline_shapes[-1];rid=sh._inline.xpath('.//a:blip')[0].get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed');d.part.related_parts[rid]._blob=(P/'figures/Fig5.png').read_bytes()
  w,h=Image.open(P/'figures/Fig5.png').size;sh.height=int(sh.width*h/w)
 d.save(P/(name+'.docx'))
d=Document(P/'supporting_information.docx');anchor=next(p for p in d.paragraphs if p.text.startswith('S2 Appendix.'))
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph
pe=OxmlElement('w:p');anchor._p.addnext(pe);p=Paragraph(pe,anchor._parent);p.add_run(caption);p.paragraph_format.keep_with_next=True;pe.addnext(saved_table);d.save(P/'supporting_information.docx')
# Self-contained reading HTML.
from lxml import html
soup=html.fromstring((P/'illustrated_manuscript.html').read_text());t=soup.xpath('//table')[2];t.getparent().remove(t)
for p in soup.xpath('//p'):
 if p.text_content().startswith('Table 3.'):
  p.clear();p.text=ref
 if p.text_content().startswith('Fig 5.'):
  span=etree.SubElement(p,'span');span.text=extra
soup.xpath('//img')[-1].set('src','data:image/png;base64,'+base64.b64encode((P/'figures/Fig5.png').read_bytes()).decode());(P/'illustrated_manuscript.html').write_text(html.tostring(soup,encoding='unicode',doctype='<!doctype html>'))
assert len(Document(P/'manuscript.docx').tables)==2
assert 'Table 3.' not in (P/'manuscript.md').read_text()
print('Updated main/illustrated Word, Markdown, HTML, SI and Fig5; numbers unchanged.')
