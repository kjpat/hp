#!/usr/bin/env python3
"""Build the report pages from _reports/<slug>/ (meta.json + body.html) and files/<slug>/.

Usage: python3 tools/build_reports.py

Two layouts are generated from the same source so that they can be compared:
  board/    list with a search box, one page per post
  reports/  one designed page per report
"""
import html, json, re
from pathlib import Path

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
        p['body'] = (meta.parent / 'body.html').read_text('utf-8')
        for name, *_ in p['files']:
            if not (ROOT / 'files' / p['slug'] / name).is_file():
                raise SystemExit(f"missing file: files/{p['slug']}/{name}")
        posts.append(p)
    posts.sort(key=lambda p: (p['date'], p['slug']))
    for n, p in enumerate(posts, 1):
        p['no'] = n
    return posts[::-1]


def text(p):
    plain = html.unescape(re.sub(r'<[^>]+>', ' ', p['body']))
    return re.sub(r'\s+', ' ', ' '.join([p['title'], p['category'], p['summary'], plain]))


def day(p):
    return p['date'].replace('-', '.')


def size(p, name):
    return f"{(ROOT / 'files' / p['slug'] / name).stat().st_size / 1e6:.1f}MB"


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
        f'<li><a href="{up}files/{p["slug"]}/{f}" download="{E(as_)}"><b>{E(label)}</b> '
        f'<span>{f.rsplit(".", 1)[1].upper()}, {size(p, f)}</span></a></li>'
        for f, label, as_ in p['files'])


def article(p, path):
    return {'@context': 'https://schema.org', '@type': 'Article', 'headline': p['title'],
            'description': p['summary'], 'datePublished': p['date'], 'inLanguage': 'ko',
            'mainEntityOfPage': SITE + path,
            'author': {'@type': 'Person', 'name': '이두환', 'jobTitle': '일본 변리사'},
            'publisher': {'@type': 'Organization', 'name': 'KJ특허사무소', 'url': SITE}}


SEARCH = '''<form class="search" role="search" hidden><label for="q">자료 검색</label>
        <input id="q" type="search" placeholder="제목과 본문에서 찾기" autocomplete="off"></form>
      <p class="result" aria-live="polite"></p>'''


def board(posts):
    rows = ''.join(f'''
          <tr data-text="{E(text(p).lower())}">
            <td class="no">{p['no']}</td><td class="cat">{E(p['category'])}</td>
            <td class="ttl"><a href="{p['slug']}.html">{E(p['title'])}</a></td>
            <td class="att">{', '.join(dict.fromkeys(f.rsplit('.', 1)[1].upper() for f, *_ in p['files']))} {len(p['files'])}개</td>
            <td class="day"><time datetime="{p['date']}">{day(p)}</time></td>
          </tr>''' for p in posts)
    page('board/index.html', '../', '자료실', '일본 상표·특허 조사 보고서와 소식을 모은 게시판입니다.', f'''    <div class="page-head"><div class="container"><h1>자료실</h1><p>일본 상표·특허 조사 보고서와 소식입니다.</p></div></div>
    <section><div class="container">
      {SEARCH}
      <table class="board"><thead><tr><th scope="col">번호</th><th scope="col">분류</th><th scope="col">제목</th><th scope="col">첨부</th><th scope="col">작성일</th></tr></thead>
        <tbody>{rows}
        </tbody></table>
    </div></section>
    <script src="../assets/js/reports.js"></script>''', 'board/index.html')
    for i, p in enumerate(posts):
        path = f"board/{p['slug']}.html"
        near = [('다음 글', posts[i - 1] if i else None), ('이전 글', posts[i + 1] if i + 1 < len(posts) else None)]
        near = ''.join(f'<li><span>{k}</span><a href="{q["slug"]}.html">{E(q["title"])}</a></li>' for k, q in near if q)
        page(path, '../', p['title'], p['summary'], f'''    <article class="post container">
      <header><p class="cat">{E(p['category'])}</p><h1>{E(p['title'])}</h1>
        <p class="meta">이두환 일본변리사, <time datetime="{p['date']}">{day(p)}</time></p></header>
      <div class="attach"><h2>첨부파일</h2><ul>{downloads(p, '../')}</ul></div>
      <div class="prose"><p class="intro">{E(p['summary'])}</p>
{p['body'].replace('{FILES}', f"../files/{p['slug']}/")}</div>
      {f'<ul class="near">{near}</ul>' if near else ''}
      <p class="btns"><a class="btn" href="./">목록으로</a><a class="btn solid" href="../contact.html">상표 문의하기</a></p>
    </article>''', 'board/index.html', f"files/{p['slug']}/card-01.jpg", article(p, path))


def reports(posts):
    cards = ''.join(f'''
        <article class="rep" data-text="{E(text(p).lower())}">
          <a href="{p['slug']}/"><img src="../files/{p['slug']}/card-01.jpg" width="792" height="990" alt=""></a>
          <div><p class="cat">{E(p['category'])}, <time datetime="{p['date']}">{day(p)}</time></p>
            <h2><a href="{p['slug']}/">{E(p['title'])}</a></h2><p>{E(p['summary'])}</p>
            <ul class="dl">{downloads(p, '../')}</ul></div>
        </article>''' for p in posts)
    page('reports/index.html', '../', '자료실', '일본 상표·특허 조사 보고서를 모았습니다.', f'''    <div class="page-head"><div class="container"><h1>자료실</h1><p>일본 상표·특허 조사 보고서입니다. 웹에서 바로 읽거나 파일로 내려받으실 수 있습니다.</p></div></div>
    <section><div class="container">
      {SEARCH}
      <div class="reps">{cards}
      </div>
    </div></section>
    <script src="../assets/js/reports.js"></script>''', 'reports/index.html')
    for p in posts:
        path = f"reports/{p['slug']}/index.html"
        up = '../../'
        toc = ''.join(f'<li><a href="#{i}">{t}</a></li>' for i, t in re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', p['body']))
        stats = ''.join(f'<li><strong>{E(a)}</strong>{E(b)}</li>' for a, b in p['stats'])
        gallery = ''.join(
            f'<li><a href="{up}files/{p["slug"]}/card-{n:02}.jpg"><img src="{up}files/{p["slug"]}/card-{n:02}.jpg" width="792" height="990" loading="lazy" alt="카드뉴스 {n}: {E(t)}"></a></li>'
            for n, t in enumerate(p['cards'], 1))
        page(path, up, p['title'], p['summary'], f'''    <div class="cover"><div class="container">
      <div><p class="cat">{E(p['category'])}, <time datetime="{p['date']}">{day(p)}</time></p>
        <h1>{E(p['title'])}</h1><p>{E(p['summary'])}</p><p class="by">이두환 일본변리사</p>
        <ul class="dl">{downloads(p, up)}</ul></div>
      <img src="{up}files/{p['slug']}/card-01.jpg" width="792" height="990" alt="">
    </div></div>
    <div class="creds"><div class="container"><ul>{stats}</ul></div></div>
    <div class="container read">
      <nav class="toc" aria-label="목차"><h2>목차</h2><ol>{toc}</ol></nav>
      <article class="prose">
{p['body'].replace('{FILES}', f"{up}files/{p['slug']}/")}</article>
    </div>
    <section class="alt"><div class="container"><h2>카드뉴스로 보기</h2><p class="lead">옆으로 넘겨 보세요. 누르면 크게 열립니다.</p>
      <ul class="cardnews" tabindex="0" aria-label="카드뉴스">{gallery}</ul></div></section>
    <section><div class="container"><h2>일본 상표 출원을 준비하고 계신가요?</h2><p class="lead">지정상품 선정부터 출원까지 한국어로 상담해 드립니다.</p>
      <p class="btns"><a class="btn solid" href="{up}contact.html">문의하기</a><a class="btn" href="../">자료실 목록</a></p></div></section>''', 'reports/index.html', f"files/{p['slug']}/card-01.jpg", article(p, path.replace('index.html', '')))


if __name__ == '__main__':
    found = load()
    board(found)
    reports(found)
    print(f'{len(found)} report(s) built')
