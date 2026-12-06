from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import fitz
O=Path('/workspace/scratch/1814579f301b/deliverables/illustrated_article')
T='#137f88';INK='#173743';M='#627782';OR='#cc7037'
plt.rcParams.update({'font.family':'DejaVu Sans','text.color':INK,'pdf.fonttype':42,'svg.fonttype':'none'})
f=plt.figure(figsize=(16,12),facecolor='white');a=f.add_axes([.025,.045,.95,.91]);a.set(xlim=(0,1),ylim=(0,1));a.axis('off')
def phase(y,letter,title,sub):
 a.text(.014,y,letter,size=23,weight='bold',color=T,va='top');a.text(.065,y,title,size=20,weight='bold',va='top');a.text(.065,y-.036,sub,size=10.5,color=M,va='top')
def box(x,y,w,h,title,body,ref='',color=T):
 a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.009,rounding_size=0.007',fc='#eef5f3',ec='#b9ceca',lw=1))
 a.text(x+.012,y+h-.020,title,size=12,weight='bold',color=color,va='top');a.text(x+.012,y+h-.052,body,size=10.3,va='top',linespacing=1.48)
 if ref:a.text(x+.012,y+.014,ref,size=9,color=OR,va='bottom')
def arrow(x1,y1,x2,y2):a.annotate('',xy=(x2,y2),xytext=(x1,y1),arrowprops=dict(arrowstyle='->',lw=1.3,color=M,shrinkA=5,shrinkB=5))
phase(.995,'A','DATA PREPARATION','From public image to localized measurement units · visual hierarchy linked to the manuscript illustrations')
xs=[.018,.27,.522,.774]
for x,title,body,ref in zip(xs,['Source image','Columns','Lines','Component patches'],['Public photograph /\ncleaned binary images','Extract and order\nphysical column crops','Assign components\nto local text lines','Normalize patches;\nretain source locations'],['Fig 1 · input images','Fig 3 · column enlargement','Fig 3 · line overlay','Fig 4 · component examples']):box(x,.775,.205,.135,title,body,ref)
for x in xs[:-1]:arrow(x+.21,.839,x+.25,.839)
a.text(.02,.735,'Spatial hierarchy is shown left to right. The implementation detects components before assigning them to lines.',size=9.5,color=M)
arrow(.50,.72,.50,.668)
phase(.67,'B','STATISTICAL ANALYSIS','Unsupervised representations → structure estimation → assessment without external writer or boundary labels')
box(.018,.427,.293,.155,'Represent and aggregate','Width · raw HOG · normalized HOG\nShape types → residuals → PCA\nColumn profiles and line vectors','Fig 6 · three feature families')
box(.353,.427,.293,.155,'Estimate structure','Column correlation and PC1\nBaseline clustering and coassignment\nComplete eligible single-cut scans','Figs 5–6 · pattern and partitions')
box(.688,.427,.293,.155,'Assess stability and support','Block permutations · cut resampling\nHeld-out snippets and fold inspection\nCross-source correlation and agreement','Figs 6, 8 + Supporting Information')
arrow(.315,.50,.35,.50);arrow(.65,.50,.685,.50)
a.text(.02,.38,'Sources are fitted separately. Held-out fitting and the supplementary Zenodo shape exception are specified in Methods.',size=9.5,color=M)
arrow(.835,.365,.835,.318)
phase(.322,'C','INFERENCE','What is recovered · what is associated with it · where further evidence is needed')
box(.018,.085,.293,.145,'Broad spatial pattern','Describe broad spatial variation\nand agreement across sources.','Fig 6 · assignment strips')
box(.353,.085,.293,.145,'Feature-level interpretation','Inspect width and shape associations\nand paired component examples.','Figs 6–7 · visible measurements')
box(.688,.085,.293,.145,'Stability and open questions','Distinguish consistent structure\nfrom source-sensitive localization.','Fig 6 · trajectories and local insets')
a.text(.02,.028,'Inference concerns visual structure and comparative stability; writer identity and historical causes are not established.',size=10,color=M)
f.savefig(O/'workflow_phases.pdf');f.savefig(O/'workflow_phases.svg');plt.close(f)
d=fitz.open(O/'workflow_phases.pdf');b=d[0].get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).tobytes('png');tmp=O/'workflow.tmp';tmp.write_bytes(b);tmp.replace(O/'visual_15.png')
