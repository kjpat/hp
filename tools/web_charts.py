"""Colour charts and phone-friendly tables for the report pages. Used by build_reports.py.

_reports/<slug>/charts.json is a list of charts, each drawn as plain HTML (no pictures):
  {"at": "start of a heading" or "fig-28.webp" (the chart replaces that picture) or "svg:0" (phones get the
         chart, wide screens keep the drawing), "type": ..., "title": ..., "note": optional, "unit": optional}
  type "bars":   rows [[label, value, colour?], ...]
  type "cols":   rows [[label, value, colour?], ...] as upright bars, for years
  type "pair":   series [[name, colour], [name, colour]], rows [[label, [a, b]], ...]
  type "stack":  series [[name, colour], ...], rows [[label, [values]], ...]
  type "donut":  rows [[label, value, colour], ...], "center": text in the hole
  type "rates":  rows [[label, part, whole, colour], ...] as small donuts
  type "steps":  rows [[year, name, text, colour], ...] as a vertical timeline
  type "shots":  rows [[file, alt, width, height, full width?], ...] cut from the report PDF
  type "paper":  no chart; "at" = "0-3,7" shows those bar, stack, heat and line blocks of the body in the
                 look of the report PDF (white card, report colours), with the h4 above as the title
                 Any other chart takes "paper": true
  type "mix":    no chart; gives every row of the plain bar tables its own colour
  type "heat":   cols [names], rows [[label, [values]], ...]
Colours: t teal, r red, v violet, b blue, p pink, o orange, y yellow, n grey.
"""
import html, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
E = lambda s: html.escape(str(s))
CYCLE = 'ptvbo'
fmt = lambda v: f'{v:,}'
span = lambda s: sum(1 if ord(x) > 0x2fff else .6 for x in s)  # rough width in full-size characters
BRIGHT = {'#5DBFB3': '#3CC4B2', '#E8877E': '#FF7081', '#8FB2EC': '#62A4FF', '#E3C566': '#F778B8', '#E9A35B': '#FFA64D'}  # line drawings use the chart palette
strip = lambda s: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s)).strip()


def ring(parts, center):
    total, at, stops = sum(v for v, _ in parts), 0, []
    for v, c in parts:
        end = at + v / total * 100
        stops.append(f'var(--{c}) {at:.2f}% {end:.2f}%')
        at = end
    return f'<span class="ring" style="background:conic-gradient({",".join(stops)})"><b>{E(center)}</b></span>'


def legend(series):
    return '<p class="legend">' + ''.join(f'<span><i style="background:var(--{c})"></i>{E(n)}</span>' for n, c in series) + '</p>'


def draw(c, n):
    kind, rows, unit = c['type'], c['rows'], E(c.get('unit', ''))
    main = c.get('color') or CYCLE[n % len(CYCLE)]
    tone = lambda r, i=2: r[i] if len(r) > i else main
    if kind in ('bars', 'cols'):
        top = max(r[1] for r in rows)
        out = ''.join(f'<li><span>{E(r[0])}</span><i style="--w:{r[1] / top * 100:.1f}%;--c:var(--{tone(r)})"></i><b>{fmt(r[1])}{unit}</b></li>' for r in rows)
        wide = ' long' if kind == 'bars' and max(span(r[0]) for r in rows) > 5.2 else ''
        room = max(span(fmt(r[1]) + unit) for r in rows)  # one width for all values keeps the bars on one scale
        out = f'<ul class="g-{kind}{wide}" style="--m:{room:.1f}em">{out}</ul>'
    elif kind == 'pair':
        top = max(v for _, vs in rows for v in vs)
        out = legend(c['series']) + '<ul class="g-pair">' + ''.join(
            f'<li><span>{E(l)}</span><div>' + ''.join(f'<i style="--w:{v / top * 100:.1f}%;--c:var(--{s[1]})"></i><b>{fmt(v)}{unit}</b>' for v, s in zip(vs, c['series'])) + '</div></li>'
            for l, vs in rows) + '</ul>'
    elif kind == 'stack':
        out = legend(c['series']) + '<ul class="g-stack">' + ''.join(
            f'<li><span>{E(l)}</span><div>' + ''.join(
                f'<i style="flex:{v};background:var(--{s[1]})" title="{E(s[0])} {fmt(v)}{unit}">{fmt(v) + (unit if unit == "%" else "") if v / sum(vs) > .06 else ""}</i>' for v, s in zip(vs, c['series']) if v) + '</div></li>'
            for l, vs in rows) + '</ul>'
    elif kind == 'donut':
        total = sum(r[1] for r in rows)
        out = '<div class="g-donut">' + ring([(r[1], r[2]) for r in rows], c['center']) + '<ul>' + ''.join(
            f'<li><i style="background:var(--{r[2]})"></i>{E(r[0])} <b>{fmt(r[1])}{unit}</b> <small>{r[1] / total * 100:.1f}%</small></li>' for r in rows) + '</ul></div>'
    elif kind == 'rates':
        out = '<ul class="g-rates">' + ''.join(
            f'<li>{ring([(a, k), (b - a, "track")], f"{a / b * 100:.1f}%")}<b style="color:var(--{k})">{fmt(a)} / {fmt(b)}</b><span>{E(l)}</span></li>' for l, a, b, k in rows) + '</ul>'
    elif kind == 'steps':
        out = '<ol class="g-steps">' + ''.join(f'<li style="--c:var(--{k})"><b>{E(y)}</b><span><strong>{E(a)}</strong>{E(b)}</span></li>' for y, a, b, k in rows) + '</ol>'
    elif kind == 'shots':
        out = '<div class="shots">' + ''.join(
            f'<a class="{"full" if full else "half"}" href="{{FILES}}{f}"><img src="{{FILES}}{f}" alt="{E(alt)}" width="{w}" height="{h}" loading="lazy"></a>' for f, alt, w, h, full in rows) + '</div>'
    elif kind == 'heat':
        top = max(v for _, vs in rows for v in vs)
        cell = lambda v: f'<td class="h{0 if not v else 1 if v < top * .1 else 2 if v < top * .25 else 3 if v < top * .5 else 4}">{fmt(v) if v else "–"}</td>'
        out = '<div class="scroll"><table class="heat"><thead><tr><th scope="col"></th>' + ''.join(f'<th scope="col">{E(x)}</th>' for x in c['cols']) + '</tr></thead><tbody>' + ''.join(
            f'<tr><th scope="row">{E(l)}</th>{"".join(map(cell, vs))}</tr>' for l, vs in rows) + '</tbody></table></div>'
    else:
        raise SystemExit(f'charts.json: unknown type {kind}')
    note = f'<p class="note">{E(c["note"])}</p>' if c.get('note') else ''
    return f'<figure class="viz"><figcaption>{E(c["title"])}</figcaption>{out}{note}</figure>'


def table(m):
    """Give wide text tables a data-l label per cell so that phones can show each row as a card."""
    t = m[0]
    cls = (re.match(r'<table class="([^"]*)"', t) or [0, ''])[1]
    if 'heat' in cls:
        return t
    rows = re.findall(r'<tr>(.*?)</tr>', t, re.S)
    cells = [re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>', r, re.S) for r in rows]
    if cls == 'bars':
        body = [strip(r[0]) for r in cells if 'meter' in ''.join(r)]
        table.n += 1
        more = ' long' if body and max(map(span, body)) > 6.6 else ''
        return t.replace('class="bars"', f'class="bars c-{CYCLE[table.n % len(CYCLE)]}{more}"', 1)
    if '<thead>' not in t or len(cells[0]) < 3:
        return t.replace('<table', '<table class="plain"', 1) if not cls else t
    width = sum(min(max(len(strip(r[i])) for r in cells if i < len(r)), 12) for i in range(len(cells[0])))
    if width <= 24 or len(cells[0]) > 8:
        return t.replace('<table', '<table class="num"', 1)
    heads = [E(html.unescape(strip(h))) for h in cells[0]]

    def row(r):
        i = iter(heads)
        return re.sub(r'<t([hd])([^>]*)>(.*?)</t[hd]>', lambda x: f'<t{x[1]}{x[2]} data-l="{next(i)}"><div class="cell">{x[3]}</div></t{x[1]}>', r[0], flags=re.S)
    head, body = t.split('<tbody>', 1)
    return head.replace('<table', '<table class="cardy"', 1) + '<tbody>' + re.sub(r'<tr>.*?</tr>', row, body, flags=re.S)


BLOCK = re.compile(r'(?:<h4>([^<]*)</h4>\n)?(<div class="scroll"><table class="(?:bars|heat)[^"]*">.*?</table></div>|<ul class="stacks">.*?</ul>|<div class="scroll chart(?: wide)?">.*?</svg></div>)(\n<p class="legend">.*?</p>)?', re.S)


def paper(m):
    title = f'<figcaption>{m[1]}</figcaption>' if m[1] else ''
    wide = ' only-wide' if 'chart wide' in m[2] else ''
    return f'<figure class="viz paper{wide}">{title}{m[2]}{m[3] or ""}</figure>'


def apply(slug, body):
    table.n = -1
    for old, new in BRIGHT.items():
        body = body.replace(f'"{old}"', f'"{new}"')
    body = re.sub(r'<table.*?</table>', table, body, flags=re.S)
    src = ROOT / '_reports' / slug / 'charts.json'
    for n, c in enumerate(json.loads(src.read_text('utf-8')) if src.is_file() else []):
        if c['type'] == 'mix':
            body = body.replace('class="bars c-', 'class="bars mix c-')
            continue
        if c['type'] == 'paper':
            pick = {i for p in c['at'].split(',') for a, _, b in [p.partition('-')] for i in range(int(a), int(b or a) + 1)}
            count = iter(range(999))
            body = BLOCK.sub(lambda m: paper(m) if next(count) in pick else m[0], body)
            continue
        new, at = draw(c, n), c['at']
        if c.get('paper'):
            new = new.replace('class="viz"', 'class="viz paper"')
        if at.endswith('.webp'):
            hit = [m for m in re.finditer(r'<figure>.*?</figure>', body, re.S) if at in m[0]]
        elif at.startswith('svg:'):
            hit = list(re.finditer(r'<div class="scroll chart">', body))[int(at[4:]):][:1]
            new = new.replace('class="viz', 'class="phone viz') + '<div class="scroll chart wide">'
        else:
            hit = [m for m in re.finditer(r'<h[23][^>]*>.*?</h[23]>', body, re.S) if strip(m[0]).startswith(at)]
            new = hit[0][0] + new if hit else ''
        if len(hit) != 1:
            raise SystemExit(f'charts.json: "{at}" found {len(hit)} times in {slug}')
        body = body[:hit[0].start()] + new + body[hit[0].end():]
    # Pictures open at full size, where a phone can zoom in.
    return re.sub(r'(<figure>)(<img[^>]*src="([^"]+)"[^>]*>)', r'\1<a class="zoom" href="\3">\2</a>', body)
