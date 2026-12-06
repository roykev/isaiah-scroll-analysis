from pathlib import Path
import subprocess,base64
from docx import Document
from docx.shared import Pt,Inches,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
O=Path(__file__).resolve().parent
subprocess.run(['pandoc',str(O/'illustrated_article.md'),'--resource-path',str(O),'-o',str(O/'illustrated_article.docx')],check=True)
subprocess.run(['pandoc',str(O/'illustrated_article.md'),'-t','html5','--mathml','-o',str(O/'body.html')],check=True)
body=(O/'body.html').read_text()
for i in range(1,23):
 name=f'visual_{i:02}.png';data=base64.b64encode((O/name).read_bytes()).decode();body=body.replace('src="'+name+'"','src="data:image/png;base64,'+data+'"')
css='''html{scroll-behavior:smooth}*{box-sizing:border-box}body{margin:0;background:#eef2f1;color:#20363e;font:18px/1.75 Georgia,"Times New Roman",serif}article{max-width:1120px;margin:35px auto;background:white;padding:65px 95px;box-shadow:0 2px 25px #1635410a}h1{font-size:37px;line-height:1.22;font-weight:normal;color:#173743;margin:25px 0}h2{font:700 24px/1.3 system-ui;color:#173743;margin-top:52px;border-bottom:1px solid #dae3e1;padding-bottom:10px}h3{font:600 19px/1.4 system-ui;color:#137f88;margin-top:30px}p{text-align:left;margin:16px 0}figure{margin:28px -45px 8px}img{display:block;width:100%;height:auto}figcaption{font:12px/1.4 system-ui;color:#627782;margin:8px 15px}table{border-collapse:collapse;width:100%;font:13px/1.45 system-ui;margin:25px 0}th{background:#e8f0ee;color:#173743;text-align:left}td,th{padding:9px 8px;border-bottom:1px solid #dce4e2}a{color:#137f88}nav{position:sticky;top:0;background:#173743;padding:10px 20px;z-index:10;font:13px/1.6 system-ui;text-align:center}nav a{color:#fff;text-decoration:none;margin:0 12px}hr{border:0;border-top:3px solid #137f88;margin:60px 0}code{font-size:13px;overflow-wrap:anywhere}math{font-size:90%}section{scroll-margin-top:70px}@media(max-width:800px){article{margin:0;padding:28px 20px}h1{font-size:29px}figure{margin:20px -8px}table{font-size:11px}nav a{margin:0 5px}}@media print{nav{display:none}body{background:white}article{box-shadow:none;margin:0;padding:0;max-width:none}h2,h3{break-after:avoid}figure,table{break-inside:avoid}}'''
nav='<nav><a href="#abstract">Abstract</a><a href="#introduction">Introduction</a><a href="#materials-and-methods">Methods</a><a href="#results">Results</a><a href="#discussion">Discussion</a><a href="#supporting-information">Supporting Information</a></nav>'
(O/'illustrated_article.html').write_text('<!DOCTYPE html><html lang="en" dir="ltr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Revealing spatial structure in the Great Isaiah Scroll through minimalist unsupervised analysis</title><style>'+css+'</style></head><body>'+nav+'<article>'+body+'</article></body></html>')
# Format editable document as a reading copy with inline graphics.
d=Document(O/'illustrated_article.docx')
for st in ['Normal','Body Text']:
 if st in d.styles:d.styles[st].font.name='Times New Roman';d.styles[st].font.size=Pt(11);d.styles[st].paragraph_format.line_spacing=1.25
for sh in d.inline_shapes:
 ratio=sh.height/sh.width;sh.width=Inches(6.2);sh.height=int(sh.width*ratio)
# Keep compact numerical tables together; avoid an isolated repeated header.
for table in d.tables:
 if len(table.rows) <= 7:
  for row in table.rows[:-1]:
   for cell in row.cells:
    for para in cell.paragraphs: para.paragraph_format.keep_with_next=True
for para in list(d.paragraphs):
 if para.style.name == 'Image Caption':
  el=para._element; el.getparent().remove(el)
for para in d.paragraphs:
 if para.style.name.startswith('Heading') or para.style.name == 'Title':
  for run in para.runs: run.font.color.rgb=RGBColor(0,0,0)
for table in d.tables:
 for ri,row in enumerate(table.rows):
  trpr=row._tr.get_or_add_trPr(); no_split=OxmlElement('w:cantSplit');trpr.append(no_split)
  for cell in row.cells:
   for para in cell.paragraphs:
    para.paragraph_format.space_after=Pt(4)
    for run in para.runs: run.font.size=Pt(9)
   tcpr=cell._tc.get_or_add_tcPr();borders=OxmlElement('w:tcBorders')
   for edge in ['top','left','bottom','right']:
    item=OxmlElement('w:'+edge);item.set(qn('w:val'),'single');item.set(qn('w:sz'),'4');item.set(qn('w:color'),'D9D9D9');borders.append(item)
   tcpr.append(borders)
   if ri==0:
    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E8F0EE');tcpr.append(sh)
# Keep the main title semantically distinct.
if d.paragraphs: d.paragraphs[0].style=d.styles['Title']
# Caption blocks stay intact and table captions stay with their first row.
import re
for para in d.paragraphs:
 text=para.text.strip()
 if re.match(r'^(?:Fig \d+|S\d+ Fig|Table \d+|S\d+ Table)\.',text):
  para.paragraph_format.keep_together=True
  if 'Table' in text.split('.')[0]: para.paragraph_format.keep_with_next=True
 if text=='Supporting Information': para.paragraph_format.page_break_before=True
for sec in d.sections:
 foot=sec.footer.paragraphs[0];foot.alignment=2
 r=foot.add_run();field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');r._r.addnext(field)
d.core_properties.title='Revealing spatial structure in the Great Isaiah Scroll through minimalist unsupervised analysis'
d.save(O/'illustrated_article.docx')
