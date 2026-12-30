"""HTML pieces for _reports/<slug>/body.html, matching assets/css/reports.css."""
from pathlib import Path
from PIL import Image
import stamp

ROOT = Path(__file__).resolve().parent.parent


def h2(id, title):
    """A report part. Every h2 becomes an entry in the table of contents."""
    return f'<h2 id="{id}">{title}</h2>\n'


def h3(title):
    return f'<h3>{title}</h3>\n'


def p(*paragraphs):
    return ''.join(f'<p>{x}</p>\n' for x in paragraphs)


def _head(cols):
    return '<thead><tr>' + ''.join(f'<th scope="col">{c}</th>' for c in cols) + '</tr></thead>'


def table(cols, rows):
    body = ''.join('\n<tr><th scope="row">' + r[0] + '</th>' + ''.join(f'<td>{c}</td>' for c in r[1:]) + '</tr>' for r in rows)
    return f'<div class="scroll"><table>{_head(cols)}<tbody>{body}</tbody></table></div>\n'


def bars(cols, rows, unit):
    """Bar chart as a table. Rows are (name, number) or (name, number, note)."""
    top = max(r[1] for r in rows)
    body = ''.join(
        f'\n<tr><th scope="row">{r[0]}</th><td><span class="meter" style="--w:{r[1] / top * 100:.1f}%"></span><b>{r[1]:,}{unit}</b></td>'
        + ''.join(f'<td>{x}</td>' for x in r[2:]) + '</tr>' for r in rows)
    return f'<div class="scroll"><table class="bars">{_head(cols)}<tbody>{body}</tbody></table></div>\n'


def duo(*pairs):
    """Short side-by-side boxes: (title, text) pairs."""
    return '<dl class="duo">\n' + ''.join(f'<div><dt>{a}</dt><dd>{b}</dd></div>\n' for a, b in pairs) + '</dl>\n'


def figure(src, slug, name, caption, year, alt=None):
    """Stamp the copyright line on a chart, save it as files/<slug>/<name>.webp and return its HTML."""
    im = stamp.strip(Image.open(src), year)
    out = ROOT / 'files' / slug / f'{name}.webp'
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=82, method=6)
    return (f'<figure><a href="{{FILES}}{name}.webp"><img src="{{FILES}}{name}.webp" width="{im.width}" height="{im.height}" '
            f'loading="lazy" alt="{alt or caption}"></a><figcaption>{caption}</figcaption></figure>\n')


def figures(*items):
    """A grid of small figures."""
    return '<div class="figs">\n' + ''.join(items) + '</div>\n'


def cards(pdf_pages, slug, year, mark=stamp.card):
    """Stamp card-news page images (in page order) and save them as files/<slug>/card-01.jpg and so on.

    The stamp is a copyright notice without a name, office or web address.
    """
    out = ROOT / 'files' / slug
    out.mkdir(parents=True, exist_ok=True)
    for n, src in enumerate(pdf_pages, 1):
        mark(Image.open(src).convert('RGB').resize((792, 990), Image.LANCZOS), year).save(out / f'card-{n:02}.jpg', quality=84)
