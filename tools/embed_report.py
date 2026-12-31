#!/usr/bin/env python3
"""Turn a report written as one HTML file into plain, searchable text in _reports/<slug>/body.html.

Usage: python3 tools/embed_report.py report.html <slug> <year> [picture ...]

The web page is for reading and searching, the PDF is for the design. So the page uses the site's own
type and colors: headings, paragraphs, lists and simple tables. Bars and lines are redrawn in the site's
own colors (.bars, .stack, .chart); donuts and flow charts become short tables or lists.
Only the pictures whose file names contain one of the [picture] words are kept, each saved as
files/<slug>/img/NNN.webp with the copyright line under it. The cover and the contents are dropped.
"""
import html, re, sys
from pathlib import Path
from bs4 import BeautifulSoup, NavigableString
from PIL import Image
import stamp

ROOT = Path(__file__).resolve().parent.parent
# Sentences that point at colors or shapes the text page does not have.
FIX = [('막대는 해당 조문이 포함된 통지 중 거절로 종결된 비율입니다.', '비율은 해당 조문이 포함된 통지 중 거절로 종결된 비율입니다.'),
       ('막대 위의 숫자가 한국의 비중입니다. ', ''), ('큰 숫자가 순위, 작은 숫자가 출원 건수입니다. ', '순위 뒤의 괄호가 출원 건수입니다. '),
       ('색을 채운 부분이 특허청이 요부로 추출해 인용상표와 비교한 부분입니다.', '특허청이 요부로 추출해 인용상표와 비교한 부분을 정리했습니다.'),
       ('오른쪽 숫자는', '등록 건수는'),
       (' 일본의 막대는 다른 나라와 비교할 수 있도록 줄여 그렸습니다.', ''), ('도표는 2024년 출원이며', '위의 표는 2024년 출원이며'),
       (' 견본은 J-PlatPat 화면에서 옮긴 것입니다.', ''), ('1건 1면으로 정리했습니다', '1건씩 정리했습니다'),
       ('견본은 공보와 통지서의 이미지이며 같은 크기의 칸에 놓았습니다.', '견본은 공보와 통지서의 이미지입니다. 생김새가 판단에 영향을 준 사례에만 실었고, 나머지는 본문 PDF에 있습니다.'),
       ('사례 견본이미지: 최종 거절', '최종 거절'), (' / 오른쪽: 함께 인용된', ', 함께 인용된'),
       ('1,249건 24.7% 거절이유통지. 100건 중 약 25건꼴 3,807건 75.3% 통지 미확인', '거절이유통지 <strong>1,249건</strong>(24.7%), 통지 미확인 <strong>3,807건</strong>(75.3%)')]
# Report colors on paper -> the same meaning on the dark page: good, bad, open, unknown.
TONE = {'#0E7C7B': 'g', '#E11D48': 'r', '#2563EB': 'b', '#94A3B8': 'n', '#D97706': 'o', '#7C3AED': 'p'}
PAIRS = ({'g', 'r'}, {'g', 'o'}, {'o', 'n'})
CHART = {'#E2E8F0': '#2E3E4E', '#CBD5E1': '#2E3E4E', '#DB2777': '#E3C566', '#0E7C7B': '#5DBFB3', '#E11D48': '#E8877E',
         '#2563EB': '#8FB2EC', '#64748B': '#A9B4BF', '#94A3B8': '#A9B4BF', '#0B1026': '#FFFFFF', '#D97706': '#E9A35B'}


def esc(s):
    return html.escape(s, quote=False)


def txt(e):
    return re.sub(r'\s+', ' ', e.get_text(' ', strip=True) if hasattr(e, 'get_text') else str(e)).strip()


def inline(e):
    """Inner text with bold and line breaks kept."""
    out = ''
    for c in e.children:
        if isinstance(c, NavigableString):
            out += esc(re.sub(r'\s+', ' ', str(c)))
        elif c.name == 'br':
            out += '<br>'
        elif c.name in ('svg', 'img', 'i') and not txt(c):
            continue
        elif c.name == 'a' and c.get('href', '').startswith('#'):
            out += f'<a href="{c["href"]}">{inline(c)}</a>'
        elif c.name in ('b', 'strong'):
            out += f'<strong>{inline(c)}</strong>'
        elif c.name in ('small', 'div', 'p'):
            out += ('<br>' if out and not out.endswith('<br>') else '') + inline(c)
        else:
            out += inline(c)
    return out.strip()


def table(head, rows, cls=''):
    h = ''.join(f'<th scope="col">{x}</th>' for x in head)
    r = '\n'.join('<tr>' + ''.join(f'<th scope="row">{x}</th>' if i == 0 else f'<td>{x}</td>' for i, x in enumerate(row)) + '</tr>' for row in rows)
    top = f'<thead><tr>{h}</tr></thead>' if any(head) else ''
    return f'<div class="scroll"><table{cls}>{top}<tbody>\n{r}\n</tbody></table></div>'


def tone(style):
    return next((t for c, t in TONE.items() if c in style.upper()), 'n')


def legend(key):
    return '<p class="legend">' + ' '.join(f'<span><i class="{tone(i["style"])}"></i>{esc(str(i.next_sibling).strip())}</span>' for i in key('i')) + '</p>'


def meters(rows):
    """[name, value text, width in percent, extra class]"""
    return table(['', ''], [[n, f'<span class="meter{" " + c if c else ""}" style="--w:{w:.1f}%"></span><b>{v}</b>'] for n, v, w, c in rows], ' class="bars"')


def chart(svg, label):
    t = str(svg)
    t = re.sub(r'^<svg[^>]*?(viewbox="[^"]+")[^>]*>', lambda m: f'<svg {m[1].replace("viewbox", "viewBox")} role="img" aria-label="{html.escape(label)}">', t, flags=re.I)
    t = re.sub(r'(\d+\.\d)\d+', r'\1', re.sub(r'style="fill:#fff"', 'fill="#0A1520"', t))
    for a, b in CHART.items():
        t = re.sub(a, b, t, flags=re.I)
    return f'<div class="scroll chart">{t}</div>'


def bare(s):
    return re.sub(r'^<strong>(.*)</strong>$', r'\1', s) if s.count('<strong>') == 1 else s


class Writer:
    def __init__(self, report, files, year, keep):
        self.report, self.files, self.year, self.keep, self.n = report, files, year, keep, 0

    def picture(self, im):
        src = im['src']
        if not any(k in src for k in self.keep):
            return ''
        self.n += 1
        pic = Image.open(self.report.parent / src).convert('RGBA')
        w = max(pic.width, 340)
        base = Image.new('RGB', (w, pic.height + 12), 'white')
        base.paste(pic, ((w - pic.width) // 2, 6), pic)
        base = stamp.strip(base, self.year, .8)
        name = f'{self.n:03}.webp'
        base.save(self.files / 'img' / name, quality=86, method=6)
        return f'<a href="{{FILES}}img/{name}"><img src="{{FILES}}img/{name}" width="{base.width}" height="{base.height}" loading="lazy" alt="{{alt}}"></a>'

    def walk(self, e):
        out = []
        kids = [c for c in e.children if not (isinstance(c, NavigableString) and not c.strip())]
        i = 0
        while i < len(kids):
            c = kids[i]
            i += 1
            if isinstance(c, NavigableString):
                out.append(f'<p>{esc(str(c).strip())}</p>')
                continue
            cls = (c.get('class') or [''])[0]
            nxt = kids[i] if i < len(kids) and not isinstance(kids[i], NavigableString) else None
            if cls == 'stk':
                key = nxt if nxt is not None and 'key' in nxt.get('class', []) else None
                out.append(self.stacked(c, key))
                i += key is not None
            elif cls == 'key':
                if out and ('<svg' in out[-1] or '"meter o"' in out[-1]):
                    out.append(legend(c))
            elif cls == 'two' and len(c.select('table')) == 2 and not c.find('div', class_='bt'):
                a, b = c('table')
                for tr in b.tbody('tr'):
                    a.tbody.append(tr)
                out.append(self.tab(a))
            else:
                out.append(self.block(c, cls))
        return '\n'.join(x for x in out if x)

    def stacked(self, c, key):
        labels = {}
        for k in key('i'):
            labels[k['style'].split('#')[1][:6].upper()] = str(k.next_sibling).strip()
        out = ''
        for s in c.find_all('span', recursive=False):
            seg = s.find_next_sibling('div')('i')
            m = re.search(r'(\d+)(건|개 류|개)$', txt(s))
            total, unit = (int(m[1]), m[2]) if m else (0, '건')
            known = sum(int(txt(x) or 0) for x in seg)
            part, words = '', []
            for x in seg:
                n = int(txt(x) or total - known)
                w = float(re.search(r'width:([\d.]+)', x['style'])[1])
                part += f'<i class="{tone(x["style"])}" style="width:{w}%">{n if w >= 6 else ""}</i>'
                words.append(f"{labels.get(x['style'].split('#')[1][:6].upper(), '')} {n}{unit}")
            out += f'<li><strong>{esc(txt(s))}</strong> <span>{esc(", ".join(words))}</span><div class="stack" aria-hidden="true">{part}</div></li>'
        return f'<ul class="stacks">{out}</ul>'

    def tab(self, t):
        cls = t.get('class') or ['']
        rows = [[*tr.find_all(['th', 'td'], recursive=False)] for tr in t('tr')]
        head, body = ([inline(x) for x in rows[0]], rows[1:]) if t.find('thead') or rows[0][0].name == 'th' else ([''], rows)
        head = [re.sub('<br>', ' ', h) for h in head]
        if 'mx' in cls:
            data = [[bare(inline(r[0])), ', '.join(head[j] for j in range(1, len(r) - 1) if r[j].find('i')), inline(r[-1])] for r in body]
            return table(['상표', '의견서에서 주장한 내용', '결과'], data)
        if 'hm' in cls:
            data = ''.join(f'<tr><th scope="row">{txt(r[0])}</th><td>{txt(r[1])}</td>' + ''.join(f'<td class="{(x.get("class") or [""])[0]}">{txt(x)}</td>' for x in r[2:]) + '</tr>\n' for r in body)
            return '<div class="scroll"><table class="heat"><thead><tr>' + ''.join(f'<th scope="col">{h}</th>' for h in head) + f'</tr></thead><tbody>\n{data}</tbody></table></div>'
        if 'ck' in cls:
            return '<ol>' + ''.join(f"<li>{' '.join(filter(None, (inline(x) for x in r)))}</li>" for r in body) + '</ol>'
        if 'yr' in cls:
            data = list(zip(head[1:], *[[inline(x) for x in r[1:]] for r in body]))
            return table(['연도', *(txt(r[0]) for r in body)], data)
        if 'rk' in cls:
            data = [[esc(txt(r[0]))] + [f'{txt(x.b)}위<br>({txt(x.small)})' for x in r[1:]] for r in body]
            return table(head, data)
        data = [[bare(inline(x)) if j == 0 else inline(x) for j, x in enumerate(r)] for r in body]
        drop = [j for j in range(len(body[0])) if all(x[j] in ('', '→', '=') for x in data)]
        data = [[x for j, x in enumerate(r) if j not in drop] for r in data]
        head = [x for j, x in enumerate(head) if j not in drop]
        out = table(head, data)
        if len(data) > 30:
            return f'<details><summary>표 펼치기 ({len(data)}건)</summary>{out}</details>'
        return out

    def case(self, c):
        sides = c.select_one('.pair').find_all('div', recursive=False)
        rows, figs = [], ''
        for s in sides:
            label = txt(s.h4) if s.h4 else ''
            name = txt(s.b) if s.b else txt(s)
            small = s.find('small')
            rows.append([label, f'<strong>{esc(name)}</strong>' + (f'<br>{inline(small)}' if small else '')])
            if s.img and (p := self.picture(s.img)):
                figs += f'<figure>{p.replace("{alt}", html.escape(name) + " 상표 견본")}<figcaption>{label}</figcaption></figure>'
        dl = c.find('dl', recursive=False)
        for dt in dl('dt') if dl else []:
            rows.append([esc(txt(dt)), inline(dt.find_next_sibling('dd'))])
        rest = [x for x in c.find_all(True, recursive=False) if x.name != 'dl' and 'pair' not in x.get('class', [])]
        return (f'<div class="duo">{figs}</div>' if figs else '') + table(['', ''], rows) + '\n' + '\n'.join(self.block(x, (x.get('class') or [''])[0]) for x in rest)

    def block(self, c, cls):
        n = c.name
        kids = c.find_all(True, recursive=False)
        if n in ('br', 'col', 'colgroup', 'svg', 'img') and cls != 'share':
            if n == 'svg' and '일본 중국 한국 그 밖' in txt(c):
                return meters([(y, v + '%', float(v) / 6.8 * 100, '') for y, v in re.findall(r'(\d{4}\*?) ([\d.]+)%', txt(c))])
            if n == 'svg' and cls != 'dn_':
                got = re.findall(r'([\d.]+)% (\d{4})(?= |$)', txt(c))
                if len(got) > 5:
                    top = max(float(v) for v, _ in got)
                    return meters([(y, v + '%', float(v) / top * 100, '') for v, y in got])
                h = c.find_previous('h3')
                return chart(c, c.get('aria-label') or (txt(h) if h else '그래프'))
            return ''
        if cls == 'pill':
            return ''
        if n in ('h3', 'h4', 'h5'):
            return f"<{'h3' if n == 'h3' else 'h4'}>{esc(txt(c))}</{'h3' if n == 'h3' else 'h4'}>"
        if n == 'b':
            return f'<h4>{esc(txt(c))}</h4>'
        if n in ('p', 'small'):
            return f'<p{" class=note" if cls == "n" or n == "small" else ""}>{inline(c)}</p>'
        if n in ('ul', 'ol'):
            return f'<{n}>' + '\n'.join(f'<li>{inline(x)}</li>' for x in kids) + f'</{n}>'
        if n == 'dl':
            return table(['', ''], [[esc(txt(d)), inline(d.find_next_sibling('dd'))] for d in c('dt')])
        if n == 'table':
            return self.tab(c)
        if cls in ('lead', 'warn'):
            return f'<p class="intro">{inline(c)}</p>'
        if cls == 'bt':
            return f'<h4>{esc(txt(c))}</h4>'
        if cls == 'ct':
            return ''
        if cls == 'big':
            return '<ul>' + ''.join(f'<li><strong>{esc(txt(d.b))}</strong> {esc(" ".join(txt(x) for x in d.contents if x is not d.b and txt(x)))}</li>' for d in kids) + '</ul>'
        if cls == 'flow':
            return '<p>' + ' → '.join(f"{esc(' '.join(txt(x) for x in d.contents if x is not d.b and txt(x)))} <strong>{esc(txt(d.b))}</strong>" for d in kids if d.name == 'div') + '</p>'
        if cls == 'dark':
            return f'<p>{esc(txt(c.p))}: ' + ', '.join(f"{esc(txt(d).replace(txt(d.b), '', 1).strip())} <strong>{esc(txt(d.b))}</strong>" for d in c.div.find_all('div', recursive=False)) + '</p>'
        if cls == 'hb':
            if 'nat' not in c['class']:
                colors = {tone(i['style']) for i in c('i')}
                two = colors in PAIRS
                return meters([(esc(txt(x)), esc(txt(x.find_next_sibling('em'))), float(re.search(r'width:([\d.]+)', x.find_next_sibling('div').i['style'])[1]),
                                tone(x.find_next_sibling('div').i['style']) if two else '') for x in c.find_all('span', recursive=False)])
            rows = []
            for s in c.find_all('span', recursive=False):
                em = s.find_next_sibling('em')
                sm = em.small.extract() if em.small else None
                rows.append([esc(txt(s)), esc(txt(em))] + ([esc(txt(sm))] if sm else []))
            return table([''] * len(rows[0]), rows)
        if cls == 'qa':
            return table(['질문', '건수', '비율', '기간'], [[esc(txt(d.h5)), esc(f"{txt(d.b)} {txt(d.span)}"), esc(txt(d.svg)), esc(txt(d.small))] for d in kids])
        if cls == 'mac':
            out = ''
            for d in c.select('.dbx'):
                h = d.h5
                h.i and h.i.extract()
                out += '<h4>' + re.sub(r' (\d{4}~\d{4}년)$', r' (\1)', esc(txt(h))) + '</h4><ul>'
                for x in d.select('.dll>div,.seg>div'):
                    u = txt(x.u)
                    out += f"<li>{esc(' '.join(txt(y) for y in x.contents if y is not x.b and y is not x.u and txt(y)))} <strong>{esc(txt(x.b))}</strong> ({esc(u)})</li>"
                w = d.select_one('.wfr')
                if w:
                    out += f"<li>{esc(txt(w))}</li>"
                out += '</ul>' + ''.join(f'<p>{inline(p)}</p>' for p in d.find_all('p'))
            ends = [f"<li><strong>{esc(txt(d.div.b))}</strong> {esc('. '.join(txt(x) for x in d.div.contents if x is not d.div.b and txt(x)))} ({esc(txt(d.svg))})</li>" for d in c.select('.end>div')]
            return out + '<ul>' + ''.join(ends) + '</ul>'
        if cls == 'ics':
            out = ''
            for d in kids:
                s = d.find_all('small', recursive=False)
                out += f"<h4>{esc(txt(d.h5))}: {esc(txt(s[0]))} ({esc(txt(d.u))})</h4>"
                pct = txt(d.select_one('.gg em')) if d.select_one('.gg em') else ''
                out += f"<p>{' '.join(filter(None, ['거절 비율 ' + pct + '.' if '%' in pct else esc(pct), *(inline(x) for x in s[1:])]))}</p>"
                out += ''.join(f'<p>{inline(p)}</p>' for p in d.find_all('p', recursive=False))
            return out
        if cls == 'q3':
            return table(['질문', '조문', '방향', '근거'], [[esc(txt(d.b)), esc(txt(d.p)), esc(txt(d.em)), esc(txt(d.small))] for d in kids])
        if cls == 'fl':
            rows = []
            for q in c.select('.fq'):
                q.i.extract()
                a = q.find_next_sibling('div', class_='fa')
                b = txt(a.b.extract())
                rows.append([f'{len(rows) + 1}. {esc(txt(q))}', esc(txt(a)), b])
            return table(['차례로 확인할 질문', '예라면', '등록 / 종결'], rows)
        if cls == 'tree':
            f = lambda d: f"{esc(txt(d).replace(txt(d.b), '', 1).strip())} <strong>{esc(txt(d.b))}</strong>"
            sub = ', '.join(f(d) for d in c.select('.t3 .tt>div'))
            t2 = c.select('.t2>div')
            return f"<p>{f(c.select_one('.t1'))}</p><ul>" + ''.join(f'<li>{f(d)}' + (f' ({sub})' if k == 1 else '') + '</li>' for k, d in enumerate(t2)) + '</ul>'
        if cls == 'tl':
            return table(['출원상표', '인용상표', '결과'], [[esc(txt(d.b)), esc(txt(d.small)), '심사 단계 등록' if 'o' in d['class'] else '배척'] for d in kids])
        if cls == 'cut':
            return table(['출원상표', '비교한 요부', '특허청의 판단'], [[esc(' '.join(txt(s) for s in d('span'))), esc(txt(d.select_one('.on'))), inline(d.find_next_sibling('p'))] for d in kids if d.name == 'div'])
        if cls == 'cut1':
            on = c.select_one('.on')
            return f"<p>표장 {esc(txt(c))}" + (f', 요부로 본 부분 <strong>{esc(txt(on))}</strong>' if on else ', 전체를 일체로 관찰') + '</p>'
        if cls in ('wy', 'tr5'):
            out = []
            for d in kids:
                w = d.div or d
                out.append(f"<li><strong>{esc(txt(d.h5))}</strong><br>{'<br>'.join(inline(x) for x in w.find_all(['p', 'small'], recursive=True))}</li>")
            return '<ol>' + ''.join(out) + '</ol>'
        if cls == 'rb':
            h = c.select_one('.rbh')
            q = c.select_one('.rbq')
            ko = q.span.extract()
            jp = txt(q)
            return (f"<h4>{esc(txt(h.b))} ({esc(txt(h.i))})</h4><p class=note>{esc(txt(h.small))}</p><p><strong>{esc(txt(c.select_one('.rbk')))}</strong></p>"
                    + self.block(c.dl, '') + f'<p lang="ja">{esc(jp)}</p><p>{inline(ko)}</p>')
        if cls == 'full':
            # Full text of the goods: the report's own subject stays open, the others are folded.
            title = re.sub(r'\s*(?:<br>|, )\s*(?=\d+개 항목)', ', ', inline(c.h4))
            jp, ko = c.select_one('.jp'), c.select_one('.ko')
            text = f'<p class="note">일본어 전문</p><p lang="ja">{inline(jp)}</p><p class="note">한국어 번역 전문</p><p>{inline(ko)}</p>'
            return f'<h4>{title}</h4>{text}' if 'own' in c['class'] else f'<details><summary>{title}</summary>{text}</details>'
        if cls in ('cp', 'half'):
            if cls == 'half':
                h = c.h5.extract()
                c.select_one('.pair').extract()
                sm = h.small.extract() if h.small else None
                return f"<h4>{esc(txt(h))}{' (' + esc(txt(sm)) + ')' if sm else ''}</h4>" + ''.join(
                    f"<p><strong>{esc(txt(d.b))}</strong><br>{'<br>'.join(inline(p) for p in d('p'))}</p>" if d.name == 'div' else self.block(d, (d.get('class') or [''])[0])
                    for x in c.find_all(True, recursive=False) for d in (x.find_all('div', recursive=False) if 'ar' in x.get('class', []) else [x]))
            return self.case(c)
        if n in ('div', 'section', 'span'):
            return self.walk(c)
        raise SystemExit(f'no rule for <{n} class="{cls}">: {txt(c)[:60]}')


def main(report, slug, year, *keep):
    report = Path(report)
    doc = BeautifulSoup(report.read_text('utf-8'), 'html.parser')
    files = ROOT / 'files' / slug
    (files / 'img').mkdir(parents=True, exist_ok=True)
    for old in (files / 'img').glob('*.webp'):
        old.unlink()
    w = Writer(report, files, year, keep)
    for t in doc.select('style,script'):
        t.decompose()
    out = []
    for c in doc.body.find_all(True, recursive=False):
        if c.name == 'section':
            if 'cover' in c.get('class', []) or c.select_one('.toc'):
                continue
            h2 = c.find('h2').extract()
            out.append(f'<h2 id="{c.get("id") or f"p{len(out)}"}">{esc(txt(h2))}</h2>')
        out.append(w.block(c, (c.get('class') or [''])[0]))
    body = '\n'.join(x for x in out if x)
    body = re.sub(r'<h3>[^<]*\(계속\)</h3>\n?', '', body)
    # Dates, application numbers and year ranges stay on one line inside tables.
    body = re.sub(r'(<t[dh][^>]*>)(.*?)(</t[dh]>)', lambda m: m[1] + re.sub(r'(?<![\d-])((?:(?:통지|의견서|거절) )?\d{2}-\d{2}-\d{2}|\d{4}-\d{6}|(?:\d{4}|\d{2})-\d{2}-\d{2}|\d{2}-\d{6}|\d{4}~\d{4}년)(?!\d)', r'<span class="nw">\1</span>', m[2]) + m[3], body, flags=re.S)
    # Japanese cells may break between any characters; Korean ones only between words.
    body = re.sub(r'<td>(?=[^가-힣]*?[ぁ-ヶ])([^가-힣]*?)</td>', r'<td lang="ja">\1</td>', body)
    body = body.replace('등록례· 심결례', '등록례·심결례')
    for a, b in FIX:
        body = body.replace(a, b)
    body = re.sub(r'<p class=note>© [^<]*</p>\s*$', '', body.replace('<p class=note>', '<p class="note">').strip().replace('<p class="note">©', '<p class=note>©'))
    (ROOT / '_reports' / slug).mkdir(parents=True, exist_ok=True)
    (ROOT / '_reports' / slug / 'body.html').write_text(body.strip() + '\n', 'utf-8')
    print(f'{w.n} pictures, {len(body):,} characters')


if __name__ == '__main__':
    main(*sys.argv[1:])
