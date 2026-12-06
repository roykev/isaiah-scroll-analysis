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

CAP = ('Unsmoothed component measurements from the Wikimedia photograph, six preselected columns (5, 14, 23, 32, 41, 50). Lags count components in writing order (right to left) within one line; '
       'pairs never cross lines. Bands come from within-line permutation (999 per series) and are reference envelopes, not confirmatory tests. Darkness is uncalibrated grey-level contrast to local parchment and is also affected by illumination, blur and compression. '
       'Any ink-replenishment interpretation is a hypothesis requiring follow-up.')
FIGS = [('acf_grid', 'Figure 1. Within-line autocorrelation r(k), lags 1–15: width and darkness, raw (line-centred) and size/type-adjusted; six columns and pooled. Grey: pointwise 95 % permutation band; dashed: simultaneous 95 % band.'),
        ('pair_counts', 'Figure 2. Number of within-line pairs contributing at each lag, by column.'),
        ('representative_traces', 'Figure 3. Representative lines (component count closest to the column median), unsmoothed, in writing order.')]
figs = ''.join(f'<figure><img alt="{html.escape(t)}" src="data:image/png;base64,{base64.b64encode(open(f"figures/{n}.png", "rb").read()).decode()}"><figcaption><strong>{html.escape(t)}</strong> {html.escape(CAP)}</figcaption></figure>' for n, t in FIGS)
css = ('body{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;max-width:1180px;margin:2em auto;padding:0 1.2em;color:#1d1d1b;line-height:1.5}'
       'img{width:100%;height:auto;border:1px solid #e6e5e1}figure{margin:2em 0}figcaption{font-size:.88em;color:#52514e;margin-top:.5em}'
       'table{border-collapse:collapse;font-size:.88em;margin:1em 0}th,td{border:1px solid #d9d8d4;padding:.3em .6em;text-align:left;vertical-align:top}th{background:#f4f3ef}'
       'code{background:#f4f3ef;padding:0 .25em;border-radius:3px;font-size:.92em}h1{font-size:1.5em}h2{font-size:1.2em;margin-top:2em}')
body = md_to_html(open('report.md').read())
i = body.index('<h2>'); doc = body[:i] + '<h2>Figures</h2>' + figs + body[i:]
open('report.html', 'w').write(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Component autocorrelation v001</title><style>{css}</style></head><body>{doc}</body></html>')
print('report.html written', len(doc) // 1024, 'kB')
