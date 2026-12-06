from pathlib import Path
from docx import Document
import re,base64
P=Path('deliverables/plos_submission_20261008')
d=Document(P/'supporting_information.docx');a=next(p._p for p in d.paragraphs if p.text.startswith('S7 Appendix.'));ref=next(p._p for p in d.paragraphs if p.text=='References');nodes=[];e=a
while e is not None and not e.xpath('.//*[local-name()="drawing"]'):
 nodes.append(e);e=e.getnext()
for e in nodes:ref.addprevious(e)
d.save(P/'supporting_information.docx');print([p.text for p in d.paragraphs if p.text in ['References','Supplementary figures'] or p.text.startswith('S7 Appendix.')])
# Regenerate prediction artwork with its new number from its existing reproducible plotting code.
s=(P/'update_prediction_layout.py').read_text();s=s[:s.index('main=(P/')];s=s.replace("'Fig5'","'Fig6'").replace("figures/Fig5","figures/Fig6");s=s.replace("exec(header+plot)","plot=plot.replace('5  |  Predictive structure','6  |  Predictive structure')\nexec(header+plot)");exec(compile(s,'prediction_art','exec'))
d=Document(P/'illustrated_manuscript.docx');sh=d.inline_shapes[-1];rid=sh._inline.xpath('.//a:blip')[0].get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed');d.part.related_parts[rid]._blob=(P/'figures/Fig6.png').read_bytes();d.save(P/'illustrated_manuscript.docx')
from lxml import html
f=P/'illustrated_manuscript.html';tree=html.fromstring(f.read_text());tree.xpath('//img')[-1].set('src','data:image/png;base64,'+base64.b64encode((P/'figures/Fig6.png').read_bytes()).decode());f.write_text(html.tostring(tree,encoding='unicode',doctype='<!doctype html>'))
