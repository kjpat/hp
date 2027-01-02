#!/usr/bin/env python3
"""Build the report pages from _reports/<slug>/ (meta.json + body.html) and files/<slug>/.

Usage: python3 tools/build_reports.py

Generates board/index.html (bookshelf with a search box), board/<slug>/index.html (one
page per post) and the board entries in sitemap.xml. "stats" and "cards" in
meta.json are optional, so a short notice needs only a title, summary and body.
"""
import html, json, re
from pathlib import Path
import web_charts

ROOT = Path(__file__).resolve().parent.parent
SITE = 'https://www.kjpat.net/'
E = html.escape
NAV = [('index.html', '홈'), ('about.html', '변리사 소개'), ('services.html', '업무영역'),
       ('advantages.html', '일본출원 장점'), ('pricing.html', '서비스 비용'), (None, '자료실'),
       ('contact.html', '문의하기')]


def load():
    posts = []
    for meta in ROOT.glob('_reports/*/meta.json'):
        p = json.loads(meta.read_text('utf-8'))
        p['slug'] = meta.parent.name
        p['body'] = web_charts.apply(p['slug'], (meta.parent / 'body.html').read_text('utf-8'))
        for name, *_ in p['files']:
            if p.get('release'):
                continue
            if not (ROOT / 'files' / p['slug'] / name).is_file():
                raise SystemExit(f"missing file: files/{p['slug']}/{name}")
        posts.append(p)
    posts.sort(key=lambda p: (p['date'], p['slug']))
    return posts[::-1]


def text(p):
    plain = html.unescape(re.sub(r'<[^>]+>', ' ', p['body']))
    return re.sub(r'\s+', ' ', ' '.join([p['title'], p['category'], p['summary'], plain]))


def month(p):
    """Pages show only the year and month; the full date in meta.json is used for sorting."""
    return p['date'][:7]


def day(p):
    return month(p).replace('-', '.')


def link(p, up, name):
    """Files live in files/<slug>/, or in the GitHub release tagged <slug> when meta.json has "release": true."""
    if p.get('release'):
        return f"https://github.com/kjpat/hp/releases/download/{p['slug']}/{name}"
    return f"{up}files/{p['slug']}/{name}"


def size(p, name):
    n = p['release_bytes'][name] if p.get('release') else (ROOT / 'files' / p['slug'] / name).stat().st_size
    return f'{n / 1e6:.1f}MB' if n >= 1e6 else f'{n / 1e3:.0f}KB'


def page(path, up, title, desc, main, section, image=None, ld=None):
    url = SITE + re.sub(r'index\.html$', '', path)
    home = './' if section == path else up + re.sub(r'index\.html$', '', section)
    nav = ''.join(
        f'<li><a href="{up + h if h else up + section}"{"" if h else " aria-current=page"}>{t}</a></li>'
        for h, t in NAV)
    extra = f'\n  <meta property="og:image" content="{SITE}{image}">' if image else ''
    if ld:
        extra += '\n  <script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('</', '<\\/') + '</script>'
    out = ROOT / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f'''<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{E(title)} | KJ특허사무소</title>
  <meta name="description" content="{E(desc)}">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="{'article' if ld else 'website'}">
  <meta property="og:title" content="{E(title)}">
  <meta property="og:description" content="{E(desc)}">
  <meta property="og:url" content="{url}">{extra}
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;600;700&family=Playfair+Display:wght@700&display=swap">
  <link rel="stylesheet" href="{up}assets/css/en.css">
  <link rel="stylesheet" href="{up}assets/css/reports.css">
  <script src="{up}assets/js/en.js"></script>
</head>
<body>
  <a class="skip" href="#main">본문으로 바로가기</a>
  <header class="header"><div class="container bar">
    <a class="logo" href="{up}index.html"><b>KJ</b> <span>특허사무소</span></a>
    <button class="toggle" type="button" aria-expanded="false" aria-controls="menu">메뉴</button>
    <nav class="menu" id="menu" aria-label="주 메뉴"><ul>{nav}</ul></nav>
  </div></header>
  <main id="main">
{main}
  </main>
  <footer class="footer"><div class="container">
    <p>KJ특허사무소, 일본 카나가와현 요코하마 소재</p>
    <p><span data-mail>leedh [at] kjpat.net</span></p>
    <p>&copy; KJ특허사무소</p>
  </div></footer>
</body>
</html>
''', 'utf-8')


def downloads(p, up):
    return ''.join(
        f'<li><a href="{link(p, up, f)}" download="{E(as_)}"><b>{E(label)}</b> '
        f'<span>{f.rsplit(".", 1)[1].upper()}, {size(p, f)}</span></a></li>'
        for f, label, as_ in p['files'])


def article(p, path):
    return {'@context': 'https://schema.org', '@type': 'Article', 'headline': p['title'],
            'description': p['summary'], 'datePublished': month(p), 'inLanguage': 'ko',
            'mainEntityOfPage': SITE + path,
            'author': {'@type': 'Person', 'name': '이두환', 'jobTitle': '일본 변리사'},
            'publisher': {'@type': 'Organization', 'name': 'KJ특허사무소', 'url': SITE}}


SEARCH = '''<form class="search" role="search" hidden><label for="q">자료 검색</label>
        <input id="q" type="search" placeholder="제목과 본문에서 찾기" autocomplete="off"></form>
      <p class="result" aria-live="polite"></p>'''


def jacket(p):
    if p.get('cards'):
        return f'<img src="../files/{p["slug"]}/card-01.jpg" width="792" height="990" alt="">'
    return f'<span class="jacket"><small>{E(p["category"])}</small>{E(p["title"])}</span>'


def board(posts):
    books = ''.join(f'''
        <li class="book" data-text="{E(text(p).lower())}">
          <div class="stand"><a href="{p['slug']}/" tabindex="-1" aria-hidden="true">{jacket(p)}</a></div>
          <h2><a href="{p['slug']}/">{E(p['title'])}</a></h2>
          <p class="cat">{E(p['category'])}, <time datetime="{month(p)}">{day(p)}</time></p>
          {f'<ul class="pick" aria-label="파일 받기">{downloads(p, "../")}</ul>' if p['files'] else ''}
        </li>''' for p in posts)
    page('board/index.html', '../', '자료실', '일본 상표·특허 조사 보고서와 소식을 모은 게시판입니다.', f'''    <div class="page-head"><div class="container"><h1>자료실</h1><p>일본 상표·특허 조사 보고서와 소식입니다. 표지나 제목을 누르면 웹에서 바로 읽고, 아래 버튼으로 파일을 받으실 수 있습니다.</p></div></div>
    <section><div class="container">
      {SEARCH}
      <ul class="shelf">{books}
      </ul>
    </div></section>
    <script src="../assets/js/reports.js"></script>''', 'board/index.html')
    for i, p in enumerate(posts):
        near = [('다음 글', posts[i - 1] if i else None), ('이전 글', posts[i + 1] if i + 1 < len(posts) else None)]
        post(p, ''.join(f'<li><span>{k}</span><a href="../{q["slug"]}/">{E(q["title"])}</a></li>' for k, q in near if q))


def post(p, near):
    path = f"board/{p['slug']}/index.html"
    up = '../../'
    toc = ''.join(f'<li><a href="#{i}">{t}</a></li>' for i, t in re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', p['body']))
    stats = ''.join(f'<li><strong>{E(a)}</strong>{E(b)}</li>' for a, b in p.get('stats', []))
    gallery = ''.join(
        f'<li><a href="{up}files/{p["slug"]}/card-{n:02}.jpg"><img src="{up}files/{p["slug"]}/card-{n:02}.jpg" width="792" height="990" loading="lazy" alt="카드뉴스 {n}: {E(t)}"></a></li>'
        for n, t in enumerate(p.get('cards', []), 1))
    cover = f'<img src="{up}files/{p["slug"]}/card-01.jpg" width="792" height="990" alt="">' if gallery else ''
    stats = f'<div class="creds"><div class="container"><ul>{stats}</ul></div></div>' if stats else ''
    gallery = f'''<section class="alt"><div class="container"><h2>카드뉴스로 보기</h2><p class="lead">옆으로 넘겨 보세요. 누르면 크게 열립니다.</p>
      <ul class="cardnews" tabindex="0" aria-label="카드뉴스">{gallery}</ul></div></section>''' if gallery else ''
    page(path, up, p['title'], p['summary'], f'''    <div class="cover"><div class="container">
      <div><p class="cat">{E(p['category'])}, <time datetime="{month(p)}">{day(p)}</time></p>
    <h1>{E(p['title'])}</h1><p>{E(p['summary'])}</p><p class="by">이두환 일본변리사</p>
    <ul class="dl">{downloads(p, up)}</ul></div>
      {cover}
    </div></div>
    {stats}
    <div class="container read">
      <nav class="toc" id="toc" aria-label="목차"><details open><summary>목차</summary><ol>{toc}</ol></details></nav>
      <script>if (matchMedia("(max-width:860px)").matches) document.querySelector(".toc details").open = false</script>
      <article class="prose">
{p['body'].replace('{FILES}', f"{up}files/{p['slug']}/")}<p class="rights">&copy; {p['date'][:4]} 이두환 일본변리사. 출처(KJ특허사무소, <a href="{SITE}">www.kjpat.net</a>)를 밝히고 인용하실 수 있습니다. 전체를 옮겨 싣는 것은 사전 동의가 필요합니다.</p>
</article>
    </div>
    <a class="totoc" href="#toc" onclick="document.querySelector('.toc details').open = true">목차</a>
    {gallery}
    <section><div class="container"><h2>일본 상표 출원을 준비하고 계신가요?</h2><p class="lead">지정상품 선정부터 출원까지 한국어로 상담해 드립니다.</p>
      <p class="btns"><a class="btn solid" href="{up}contact.html">문의하기</a><a class="btn" href="../">목록으로</a></p>
      {f'<ul class="near">{near}</ul>' if near else ''}</div></section>''', 'board/index.html', f"files/{p['slug']}/card-01.jpg" if cover else None, article(p, path.replace('index.html', '')))


def highlight(posts):
    """Put the three posts named in _reports/highlight.json, in that order, on the home page."""
    picks = json.loads((ROOT / '_reports/highlight.json').read_text('utf-8'))
    by = {p['slug']: p for p in posts}
    if len(picks) != 3 or len(set(picks)) != 3 or not set(picks) <= set(by):
        raise SystemExit('highlight.json must name three different posts')
    items = ''.join(f'''
            <li><a href="board/{s}/">{f'<img src="files/{s}/card-01.jpg" width="792" height="990" loading="lazy" alt="">' if by[s].get('cards') else ''}<span><small>{E(by[s]['category'])}, {day(by[s])}</small><strong>{E(by[s]['title'])}</strong></span></a></li>''' for s in picks)
    path = ROOT / 'index.html'
    old = path.read_bytes().decode('utf-8')
    block = f'''<!-- highlight:start -->
<section class="section highlight">
    <div class="container">
        <h2>주요 자료</h2>
        <ul>{items}
        </ul>
        <p><a href="board/">자료실 전체 보기</a></p>
    </div>
</section>
<!-- highlight:end -->'''
    if '\r\n' in old:
        block = block.replace('\n', '\r\n')
    new, n = re.subn(r'<!-- highlight:start -->.*?<!-- highlight:end -->', lambda m: block, old, flags=re.S)
    if n != 1:
        raise SystemExit('index.html needs one highlight:start/end pair')
    path.write_bytes(new.encode('utf-8'))


def sitemap(posts):
    path = ROOT / 'sitemap.xml'
    xml = path.read_bytes().decode('utf-8')
    xml = re.sub(r'  <url>\s*<loc>' + re.escape(SITE) + r'board/.*?</url>\s*?\n(\r?\n)?', '', xml, flags=re.S)
    urls = [('', month(posts[0]))] + [(p['slug'] + '/', month(p)) for p in posts]
    new = ''.join(f'''  <url>
    <loc>{SITE}board/{u}</loc>
    <lastmod>{d}</lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>

''' for u, d in urls)
    path.write_bytes(xml.replace('</urlset>', new + '</urlset>').encode('utf-8'))


if __name__ == '__main__':
    found = load()
    board(found)
    highlight(found)
    sitemap(found)
    print(f'{len(found)} report(s) built')
