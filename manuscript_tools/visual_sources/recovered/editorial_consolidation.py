"""Consolidate terminology, captions and reference numbering without new analysis."""
import re

def consolidate(s):
    # Remove draft inventory; rebuild from the actual supporting objects below.
    s=re.sub(r'## Supporting information captions\n.*?(?=## Submission declarations)', '',s,flags=re.S)
    s=re.sub(r'This strategy is motivated by an 80/20 heuristic:.*?\n\n','',s,count=1)
    s=s.replace('The contribution is a reproducible first-stage workflow','The contribution is a documented first-stage workflow')
    s=s.replace('independently fitted analysis of a second','separately fitted analysis of a second')
    s=s.replace('The Zenodo analysis was frozen before numerical comparison;','The fitted Zenodo outputs were frozen before the formal numerical comparison with Wikimedia;')
    s=s.replace('Table 1 summarizes the three runs;', 'The matched run is the principal cross-source comparison because both fits use the same available physical-column set. Table 1 summarizes the three runs;')
    s=s.replace('Wikimedia representations and both sources’ width standardizations were fitted on training components only.','For Wikimedia, feature representations were fitted using training components only. Width standardization was fitted on training components separately in each source.')
    s=s.replace('All three showed broad spatial structure.','All three trajectories displayed broad spatial variation descriptively.')
    s=s.replace('These measures summarize the agreement of scan-derived partitions; they provide no independent writer ground truth.','These measures summarize agreement between scan-derived partitions. Because the trajectory axes also use training-derived parts, score correlations and assignment agreement are related summaries rather than independent confirmations.')
    s=s.replace('Under the correlated stress setting, these increased to 25%, 99% and 97%, respectively.','Under the specified correlated stress setting, these increased to 25%, 99% and 97%, respectively. These proportions describe vulnerability in that simulated setting, not a general false-positive rate for the procedure.')
    s=s.replace('**Illustrated initial draft — updated 7 October 2026.** Main article followed by Supporting Information. Bracketed author fields remain to be completed. Graphics use existing imagery and archived outputs. This revision incorporates the subsequent exploratory validation runs described below; no new experiments were executed during manuscript editing.','**Working manuscript — updated 7 October 2026.** Main article followed by Supporting Information. Bracketed author fields remain to be completed. Figure assets are retained pending final layout. The analysis chronology and exploratory follow-ups are described in Methods and Supporting Information.')
    s=s.replace('Initial draft, 6 October 2026.','Working draft, updated 7 October 2026.')
    # Shorten captions; preserve selection details as supplementary provenance.
    oldcap=next(p for p in s.split('\n\n') if p.startswith('**Fig 2B.'))
    newcap='**Fig 2B. Examples of extracted components.** Thirty patches from Columns 1, 10, 20, 29, 40 and 50, linked to their source locations. These illustrate inputs to feature learning; they are not one representative per learned type or evidence of regional enrichment. Sampling and bounding-box provenance are described in Supporting Information.'
    s=s.replace(oldcap,newcap,1)
    oldshape=next(p for p in s.split('\n\n') if p.startswith('**Fig 4B.'))
    newshape='**Fig 4B. Illustrative component-shape averages.** Average patches from Columns 1–27 (top), Columns 28–54 (middle), and their displayed differences (bottom). These fixed-region averages illustrate measured appearance; they do not independently validate the scan boundary. Original selection-statistic labels remain unaudited; provenance is described in Supporting Information.'
    s=s.replace(oldshape,newshape,1)
    s=s.replace(' Components have no supplied alphabet identities, and the illustration does not establish segmentation accuracy against annotated ground truth.','')
    s += '\n\n### S6.5 Figure provenance and unresolved evidence checks\n\n'+re.sub(r'^\*\*Fig 2B\..*?\*\*', '**Component sampling details.**', oldcap)+'\n\n'+re.sub(r'^\*\*Fig 4B\..*?\*\*', '**Fixed-region shape examples.**', oldshape)+'''\n\nThe supplied presentation provides the raster panels used for the whole-column baseline and fixed-region shape averages. The available files did not establish a complete link from those panels to frozen numerical tables, selection rules and plotting code. Their provenance and displayed statistics must be reconciled before the panels support quantitative claims beyond the documented analyses.

The validation plan specifies 72 raw-shape dimensions, whereas `b2_nuisance_estimates.json` records 71. The supplied records establish this discrepancy but not its cause. Resolution requires the exact B2 input representation, its fitted-transform identity and the generator configuration or code. This review neither alters the recorded dimension nor assumes that a rerun is necessary. Any decision to rerun depends on whether those records reveal an actual analysis mismatch.
'''
    # Canonical main figure numbers; individual retained assets need no regeneration.
    mapping={'1':'1','1D':'2','2':'3','2B':'4','3':'5','4':'6','4B':'7','5':'8','6':'9','7':'10'}
    s=s.replace('Figs 6 and 7','Figs 9 and 10')
    s=re.sub(r'\bFig ([1-7](?:B|D)?)(?!\w)',lambda m:'Fig '+mapping[m[1]],s)
    # Resolve the old Table S1 versus S1 Table collision before canonicalization.
    s=s.replace('## S1 Table. Inventory','## __INVENTORY__. Inventory')
    s=s.replace('S3 Table','S4 Table')
    s=s.replace('__INVENTORY__','S3 Table')
    s=s.replace('Table S1','S1 Table').replace('Table S2','S2 Table')
    s=re.sub(r'\bS([345]) Fig\b',lambda m:'S'+{'3':'1','4':'2','5':'3'}[m[1]]+' Fig',s)
    # Appendices have their own consecutive sequence.
    s=s.replace('S4 and S6 Appendices','S3 and S5 Appendices').replace('S1 and S6 Appendices','S1 and S5 Appendices').replace('S4 and S5 Appendices','S3 and S4 Appendices')
    s=re.sub(r'\bS([456]) Appendix\b',lambda m:'S'+str(int(m[1])-1)+' Appendix',s)
    s=re.sub(r'(?m)^(### S)([456])(\.)',lambda m:m[1]+str(int(m[2])-1)+m[3],s)
    s=s.replace('Normalized shape','Stroke-normalized shape')
    # Give the three previously uncaptioned partition tables unique identities.
    s=s.replace('| Feature | n11 |','**S8 Table. Column-level coassignment counts and agreement.**\n\n| Feature | n11 |',1)
    s=s.replace('| Feature | Different assignments |','**S9 Table. Provisional line-level coassignment counts and agreement.**\n\n| Feature | Different assignments |',1)
    s=s.replace('| Feature | Column 29 J_c |','**S10 Table. Provisional local agreement in Column 29.**\n\n| Feature | Column 29 J_c |',1)
    tablemap={'1':'1','2':'2','8':'3','9':'4','10':'5','3':'6','4':'7','5':'8','6':'9','7':'10'}
    s=re.sub(r'\bS(10|[1-9]) Table\b',lambda m:'S'+tablemap[m[1]]+' Table',s)
    s=s.replace('## S7 Table and S2 Fig. Held-out snippet evaluation','## Held-out snippet evaluation')
    # Headers are checked against actual text during validation.
    inventory='## Supporting information inventory\n\nThis inventory identifies the supporting objects in this working manuscript. Final submission files and repository deposition remain to be completed.\n\n| Label | Content |\n|---|---|\n'
    support=s.split('# Supporting Information\n',1)[1]
    entries=[]
    for line in support.splitlines():
        m=re.match(r'(?:## |\*\*)(S\d+ (?:Appendix|Table|Fig))\. ([^*]+)',line)
        if m and m[1] not in [e[0] for e in entries]:entries.append((m[1],m[2].rstrip('.')))
    for label,title in entries:inventory+=f'| {label} | {title} |\n'
    s=s.replace('## Submission declarations to complete',inventory+'\n## Submission declarations to complete',1)
    return s
