"""Copyright line for report images. Neither function covers any of the picture's content.

strip(image, year) adds a thin band under a chart
card(image, year)   writes into the empty part of a card-news footer bar
pill(image, year)   same text on a small dark label, for cards with a busy or colourful footer
"""
from pathlib import Path
from urllib.request import urlretrieve
from PIL import Image, ImageDraw, ImageFont

TEXT = '© {year} 이두환 일본변리사 | www.kjpat.net'
CARD_TEXT = '© {year} 무단 전재 및 재배포 금지'  # card news carries no name, office or web address
FONT = Path.home() / '.cache/kj/NotoSansKR.ttf'
FONT_URL = 'https://raw.githubusercontent.com/google/fonts/main/ofl/notosanskr/NotoSansKR%5Bwght%5D.ttf'


def font(size):
    if not FONT.is_file():
        FONT.parent.mkdir(parents=True, exist_ok=True)
        urlretrieve(FONT_URL, FONT)
    f = ImageFont.truetype(str(FONT), size)
    f.set_variation_by_axes([500])
    return f


def strip(im, year, scale=1):
    im = im.convert('RGB')
    size = round(max(14, im.width * .02) * scale)
    band = round(size * 2.2)
    out = Image.new('RGB', (im.width, im.height + band), 'white')
    out.paste(im, (0, 0))
    ImageDraw.Draw(out).text((im.width - size, im.height + band / 2), TEXT.format(year=year), font=font(size), fill='#4A5563', anchor='rm')
    return out


def card(im, year):
    im = im.convert('RGB')
    w, h = im.size
    ImageDraw.Draw(im).text((w * .908, h * .98), CARD_TEXT.format(year=year), font=font(round(w * .0195)), fill='#C6CDD4', anchor='rm')
    return im


def pill(im, year, x=.4, y=.968):
    im = im.convert('RGB')
    w, h = im.size
    f = font(round(w * .0195))
    text = CARD_TEXT.format(year=year)
    half = f.getlength(text) / 2 + w * .016
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle((w * x - half, h * y - w * .02, w * x + half, h * y + w * .02), w * .02, fill='#0F1E2D')
    draw.text((w * x, h * y), text, font=f, fill='white', anchor='mm')
    return im
