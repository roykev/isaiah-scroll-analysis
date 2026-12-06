"""Self-contained HTML report: all figures embedded (PNG base64) + report.md rendered. Run from the run folder after line_profiles.py."""
import base64, html, re

def inline(t):
    t = html.escape(t)
    t = re.sub(r'`([^`]+)`', r'<code>\1</code>', t)
    t = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', t)
    return re.sub(r'(?<![\w*])\*([^*]+)\*(?![\w*])', r'<em>\1</em>', t)

def md_to_html(md):
    out, lines, i = [], md.split('\n'), 0
    while i < len(lines):
        l = lines[i]
        if l.startswith('#'):
            n = len(l) - len(l.lstrip('#')); out.append(f'<h{n}>{inline(l[n:].strip())}</h{n}>'); i += 1
        elif l.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'): rows.append(lines[i]); i += 1
            cells = lambda r: [c.strip().replace('\\|', '|') for c in re.split(r'(?<!\\)\|', r.strip())[1:-1]]
            h = ''.join(f'<th>{inline(c)}</th>' for c in cells(rows[0])); b = ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in cells(r)) + '</tr>' for r in rows[2:])
            out.append(f'<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>')
        elif re.match(r'^\s*- ', l):
            out.append('<ul>')
            while i < len(lines) and re.match(r'^\s*- ', lines[i]):
                ind = len(lines[i]) - len(lines[i].lstrip()); out.append(f'<li style="margin-left:{ind * 0.8}em">{inline(lines[i].strip()[2:])}</li>'); i += 1
            out.append('</ul>')
        elif l.strip() == '': i += 1
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(('#', '|')) and not re.match(r'^\s*- ', lines[i]): para.append(lines[i]); i += 1
            out.append(f'<p>{inline(" ".join(para))}</p>')
    return '\n'.join(out)

CAP = ('Line-level measurements, one point per retained text line, in reading order through the available physical columns of this source. '
       'Orange: centred five-line moving mean computed within each column only (blank where fewer than five lines are available; never joined across column boundaries or missing columns). '
       'Grey vertical lines: column boundaries; dashed: missing physical column (16, 46). Shaded: Columns 25–30, an inspection region, not an uncertainty interval. '
       'Shape scores are full-data descriptive projections onto one fixed between-part axis per shape family (−1 / +1 = the two part means, dotted); they are not held-out prediction targets, '
       'and because the axis is fitted to separate the two sides of this source\'s own cut, a shift near the cut is partly built in. '
       'Line observations are dependent (shared column, sheet, photograph region and segmentation); the moving mean is descriptive. '
       'Y-scales are independent per panel and not standardised; line indices and score scales are not comparable between sources.')
FIGS = [('wikimedia_matched_full_range', 'Figure 1. Wikimedia matched (52 columns, 1,548 lines), full range.'),
        ('wikimedia_matched_zoom_columns_25_30', 'Figure 2. Wikimedia matched, Columns 25–30 (same y-scales as Figure 1; tick labels are line numbers within column).'),
        ('zenodo_cleaned_full_range', 'Figure 3. Zenodo cleaned (52 columns, 1,502 lines), full range.'),
        ('zenodo_cleaned_zoom_columns_25_30', 'Figure 4. Zenodo cleaned, Columns 25–30 (same y-scales as Figure 3).'),
        ('wikimedia_full_54_optional_full_range', 'Optional Figure S1. Wikimedia full (54 columns, 1,608 lines) — separate, not column-matched to Zenodo.'),
        ('wikimedia_full_54_optional_zoom_columns_25_30', 'Optional Figure S2. Wikimedia full (54 columns), Columns 25–30 (same y-scales as S1).')]
figs = ''.join(f'<figure><img alt="{html.escape(t)}" src="data:image/png;base64,{base64.b64encode(open(f"figures/{n}.png", "rb").read()).decode()}"><figcaption><strong>{html.escape(t)}</strong> {html.escape(CAP)}</figcaption></figure>' for n, t in FIGS)
css = ('body{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;max-width:1180px;margin:2em auto;padding:0 1.2em;color:#1d1d1b;line-height:1.5}'
       'img{width:100%;height:auto;border:1px solid #e6e5e1}figure{margin:2em 0}figcaption{font-size:.88em;color:#52514e;margin-top:.5em}'
       'table{border-collapse:collapse;font-size:.88em;margin:1em 0}th,td{border:1px solid #d9d8d4;padding:.3em .6em;text-align:left;vertical-align:top}th{background:#f4f3ef}'
       'code{background:#f4f3ef;padding:0 .25em;border-radius:3px;font-size:.92em}h1{font-size:1.5em}h2{font-size:1.2em;margin-top:2em}')
body = md_to_html(open('report.md').read())
i = body.index('<h2>'); doc = body[:i] + '<h2>Figures</h2>' + figs + body[i:]
open('report.html', 'w').write(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Line measurement profiles v001</title><style>{css}</style></head><body>{doc}</body></html>')
print('report.html written', len(doc) // 1024, 'kB')
