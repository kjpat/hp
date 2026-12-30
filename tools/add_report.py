#!/usr/bin/env python3
"""Add one report to the board: copy the four files, make the card images, write meta.json, build the pages.

Usage: python3 tools/add_report.py job.json

job.json: {"slug", "date", "title", "category", "summary", "stats": [[number, label], ...], "download_name",
           "report", "summary_pdf", "summary_pptx", "cards"  (paths; cards has at most 20 pages),
           "card_titles": [one per page], "card_mark": "none" | "card" | "pill",
           "html": path of the report's own HTML, or leave out when body.html was written by hand,
           "pictures": [words in the file names of the few pictures to keep on the web page]}
"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
from pptx import Presentation
import build_reports, embed_report, report_html, stamp

ROOT = Path(__file__).resolve().parent.parent
job = json.loads(Path(sys.argv[1]).read_text('utf-8'))
slug, year = job['slug'], job['date'][:4]
files = ROOT / 'files' / slug
files.mkdir(parents=True, exist_ok=True)
for key, name in (('report', 'report.pdf'), ('summary_pdf', 'summary.pdf'), ('summary_pptx', 'summary.pptx'), ('cards', 'cards.pdf')):
    shutil.copy(job[key], files / name)

deck = Presentation(files / 'summary.pptx')
info = deck.core_properties
info.title, info.author, info.last_modified_by, info.comments = job['title'] + ' 요약', '이두환', '이두환', ''
deck.save(files / 'summary.pptx')

with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(['pdftoppm', '-r', '90', '-png', files / 'cards.pdf', f'{tmp}/c'], check=True)
    pages = sorted(Path(tmp).glob('*.png'))
    if len(pages) > 20 or len(pages) != len(job['card_titles']):
        raise SystemExit(f"cards: {len(pages)} pages, {len(job['card_titles'])} titles (at most 20 pages)")
    for old in files.glob('card-*.jpg'):
        old.unlink()
    mark = {'none': lambda im, y: im, 'card': stamp.card, 'pill': stamp.pill}[job.get('card_mark', 'none')]
    report_html.cards(pages, slug, year, mark=mark)

out = ROOT / '_reports' / slug
out.mkdir(parents=True, exist_ok=True)
name = job['download_name']
meta = {k: job[k] for k in ('title', 'category', 'date', 'summary', 'stats')}
meta['files'] = [['report.pdf', '본문', f'{name}_본문.pdf'], ['summary.pdf', '요약', f'{name}_요약.pdf'],
                 ['summary.pptx', '요약', f'{name}_요약.pptx'], ['cards.pdf', '카드뉴스', f'{name}_카드뉴스.pdf']]
meta['cards'] = job['card_titles']
(out / 'meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2) + '\n', 'utf-8')
if job.get('html'):
    embed_report.main(job['html'], slug, year, *job.get('pictures', []))
posts = build_reports.load()
build_reports.board(posts)
build_reports.sitemap(posts)
print(f'{slug}: {len(pages)} cards, {len(posts)} posts on the board')
