#!/usr/bin/env python3
"""Turn a report written as one HTML file into _reports/<slug>/body.html, with nothing left out.

Usage: python3 tools/embed_report.py report.html <slug> <year>

Use this when the report PDF was itself made from HTML. Text, tables and infographics stay as
searchable text. Every picture is saved as files/<slug>/img/NNN.webp with the copyright line under it.
The report's own CSS is kept, limited to .rpt and with every class prefixed r-, in files/<slug>/report.css.
The cover and the table of contents are dropped because the site draws its own.
"""
import re, sys
from pathlib import Path
from bs4 import BeautifulSoup
from PIL import Image
import stamp

ROOT = Path(__file__).resolve().parent.parent
RESET = '''.rpt{color:#0f172a;font-size:1.05rem;line-height:1.65}
.prose .rpt p,.prose .rpt li,.prose .rpt dt,.prose .rpt dd,.prose .rpt td,.prose .rpt h3,.prose .rpt h4,.prose .rpt h5{color:inherit}
.prose .rpt a{color:inherit}.prose .rpt th,.prose .rpt td{min-width:0}
'''
# Rules for the web page only: free heights, then narrow screens.
WEB = '''.prose .rpt.rpt>*{background:#fff;margin:0;padding:1.25rem 2rem}.prose .rpt.rpt>.r-part{padding-top:2.5rem}.prose .rpt.rpt>:last-child{padding-bottom:2.5rem}
.prose .rpt h2{margin-top:.75rem}.prose .rpt .scroll{margin:.5rem 0 1rem}.prose .rpt .scroll table{margin:0}
.prose .rpt .r-half{height:auto;margin-bottom:2rem}.prose .rpt .r-sp a{display:contents}
.prose .rpt .r-rbs>div,.prose .rpt .r-pgr .r-rbs>div{height:auto;min-height:21mm;padding-top:5mm}.prose .rpt .r-rbs i,.prose .rpt .r-pgr .r-rbs i{padding:0}
.prose .rpt .r-rbs img,.prose .rpt .r-pgr .r-rbs img{width:auto;height:auto;max-width:100%;max-height:28mm;margin:0 auto}
.prose .rpt .r-nw{white-space:normal;overflow:visible}.prose .rpt .r-l70{min-width:900px}.prose .rpt .r-xs .r-sp{height:22mm}
@media(max-width:860px){
.rpt{margin:0 -.5rem}.prose .rpt.rpt>*{padding-left:1rem;padding-right:1rem}
.prose .rpt h2{font-size:1.4rem}.prose .rpt h3{font-size:1.15rem}
.prose .rpt .scroll table{min-width:640px}.prose .rpt .scroll>svg{min-width:600px}.prose .rpt .scroll .r-l70{min-width:900px}
}
@media(max-width:640px){
.rpt{font-size:1rem}
.prose .rpt :is(.r-ar,.r-two,.r-two2,.r-pg10,.r-ics,.r-wy,.r-vs,.r-qa,.r-end,.r-dgr,.r-q3,.r-fl,.r-tree,.r-cut,.r-stk,.r-rbh,.r-w6){grid-template-columns:minmax(0,1fr)}
.prose .rpt .r-dn{grid-column:auto;padding-left:0}.prose .rpt .r-t2,.prose .rpt .r-t3{grid-template-rows:auto}.prose .rpt .r-t2>div,.prose .rpt .r-t1{padding:.6rem}
.prose .rpt .r-pair{gap:.75rem}.prose .rpt .r-rbh small{text-align:left}.prose .rpt .r-rbh{gap:.2rem}
.prose .rpt dl{grid-template-columns:6.5rem minmax(0,1fr)}.prose .rpt .r-rbl{grid-template-columns:3.5rem minmax(0,1fr)!important}
.prose .rpt .r-big{font-size:.85rem;padding:1rem .25rem}.prose .rpt .r-big b{font-size:1.35rem}.prose .rpt .r-big>div{padding:0 .3rem}
.prose .rpt .r-flow{flex-direction:column;margin:1rem 0}.prose .rpt .r-flow div{width:100%}
.prose .rpt .r-hb{grid-template-columns:minmax(0,6.5rem) minmax(0,1fr) auto;font-size:.95rem}
.prose .rpt .r-wfl{flex-direction:column;align-items:stretch;gap:1rem}.prose .rpt .r-waf{grid-template-columns:repeat(20,minmax(0,1fr))}.prose .rpt .r-waf i{height:auto;aspect-ratio:1}
.prose .rpt .r-dbx h5{white-space:normal;flex-wrap:wrap}.prose .rpt .r-seg b{font-size:1.1rem}.prose .rpt .r-seg u{white-space:normal}.prose .rpt .r-seg div{font-size:.8rem;padding:.4rem .2rem}
.prose .rpt .r-cut span,.prose .rpt .r-cut1 span{font-size:.95rem;padding:.4rem .5rem}.prose .rpt .r-cut1{flex-wrap:wrap}
.prose .rpt .r-dark>div{grid-template-columns:minmax(0,1fr)}.prose .rpt .r-qa>div,.prose .rpt .r-wy>div{min-height:0}
}
'''


def selectors(sel):
    out = []
    for s in re.split(r',(?![^(]*\))', sel):
        s = re.sub(r'\.(?=[A-Za-z_])', '.r-', s.strip())
        s = re.sub(r'(?<![\w.#-])section(?![\w-])', '.r-part', s)
        if s in ('body', 'html'):
            out.append('.rpt')
        elif s == '*':
            out.append('.rpt *')
        else:
            out.append('.prose .rpt ' + re.sub(r'^body\s*', '', s))
    return ','.join(out)


def scope(css):
    css = re.sub(r'/\*.*?\*/|@font-face\{.*?\}|@page[^{]*\{.*?\}', '', css, flags=re.S)
    if '@' in css:
        raise SystemExit('unexpected at-rule in the report CSS: ' + css[css.index('@'):][:80])
    rules = []
    for sel, decl in re.findall(r'([^{}]+)\{([^{}]*)\}', css):
        decl = re.sub(r'(^|;)\s*(page|break-[a-z]+)\s*:[^;]*', r'\1', decl).strip('; ')
        if sel.strip() == 'body':
            decl = re.sub(r'(^|;)\s*(font|margin)\s*:[^;]*', r'\1', decl).strip('; ')
        if decl:
            rules.append(f'{selectors(sel)}{{{decl}}}')
    return '\n'.join(rules)


def picture(src, out, year):
    im = Image.open(src).convert('RGBA')
    w, h = max(im.width, 340), im.height
    base = Image.new('RGB', (w, h + 12), 'white')
    base.paste(im, ((w - im.width) // 2, 6), im)
    im = stamp.strip(base, year, .8)
    im.save(out, quality=86, method=6)
    return im.size


def main(report, slug, year):
    report = Path(report)
    doc = BeautifulSoup(report.read_text('utf-8'), 'html.parser')
    files = ROOT / 'files' / slug
    (files / 'img').mkdir(parents=True, exist_ok=True)
    css = scope('\n'.join(s.string for s in doc('style')))
    (files / 'report.css').write_text(RESET + css + '\n' + WEB, 'utf-8')
    for t in doc.select('style,script'):
        t.decompose()
    for s in doc.select('section'):
        if 'cover' in s.get('class', []) or s.select_one('.toc'):
            s.decompose()
    done = {}
    for im in doc('img'):
        src = im['src']
        if src not in done:
            name = f'{len(done) + 1:03}.webp'
            done[src] = (name, *picture(report.parent / src, files / 'img' / name, year))
        name, w, h = done[src]
        link = f'{{FILES}}img/{name}'
        alt = im.get('alt') or Path(src).stem + ' 상표 견본'
        im.attrs = {'src': link, 'width': w, 'height': h, 'loading': 'lazy', 'alt': alt}
        im.wrap(doc.new_tag('a', href=link))
    wide = [v for v in doc('svg') if float((v.get('viewbox') or v.get('viewBox') or '0 0 0 0').split()[2]) > 400]
    for t in doc('table') + wide:
        t.wrap(doc.new_tag('div', attrs={'class': 'scroll'}))
    for t in doc.body.find_all(True):
        if t.get('class'):
            t['class'] = [c if c == 'scroll' else 'r-' + c for c in t['class'] if c]
    for n, s in enumerate(doc('section')):
        s.name = 'div'
        s['class'] = [*s.get('class', []), 'r-part']
        h2 = s.find('h2')
        h2['id'] = s.attrs.pop('id', None) or f'p{n}'
        h2.string = h2.get_text(' ', strip=True)
        h2.attrs = {'id': h2['id']}
    body = ''.join(map(str, doc.body.contents)).strip()
    out = ROOT / '_reports' / slug
    out.mkdir(parents=True, exist_ok=True)
    (out / 'body.html').write_text(f'<link rel="stylesheet" href="{{FILES}}report.css">\n<div class="rpt">\n{body}\n</div>\n', 'utf-8')
    print(f'{len(done)} pictures, {len(body):,} characters')


if __name__ == '__main__':
    main(*sys.argv[1:])
